"""Comentarios contextuais: leitura para todos, escrita so para gestor/admin.

O contexto (visual + recorte de filtros) e SEMPRE derivado no servidor a partir
dos mesmos query params das rotas de dados — o cliente nunca envia hash pronto.
"""
import json
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from app import config
from app.core.api.deps import get_filtro, get_store
from app.core.auth.deps import exigir_admin, exigir_comentarista, obter_usuario_atual
from app.core.auth.models import Papel, UsuarioPublico
from app.core.comments import contexto
from app.core.comments import db as com_db
from app.core.comments.models import (
    ComentarioCriar,
    ComentarioEditar,
    StatusComentario,
    para_api,
)
from app.core.data.filters import Filtro
from app.core.data.loader import DataStore

router = APIRouter(prefix="/api/comentarios", tags=["comentarios"])


# --------------------------------------------------------------------- helpers
def _nomes(store: DataStore) -> tuple[dict[int, str], dict[int, str]]:
    """Mapas id -> nome para montar o rotulo legivel do contexto."""
    unidades = {int(r.IdUnidade): r.NomeUnidade
                for r in store.tabela("dUnidade").itertuples()}
    equipes = {int(r.IdEquipe): r.NomeEquipe
               for r in store.tabela("dEquipe").itertuples()}
    return unidades, equipes


def _descrever_ou_422(visual_id: str) -> tuple[str, tuple[str, ...], str]:
    try:
        return contexto.descrever(visual_id)
    except contexto.VisualDesconhecido as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e))


def _serializar(row, usuario: UsuarioPublico, store: DataStore) -> dict:
    unidades, equipes = _nomes(store)
    rotulo = contexto.rotular(
        row["visual_id"], json.loads(row["contexto_json"]), unidades, equipes
    )
    return para_api(row, usuario, rotulo)


def _origem(req: Request) -> tuple[str | None, str | None]:
    return (req.client.host if req.client else None,
            req.headers.get("user-agent"))


# Trava simples de escrita: protege de duplo clique e loop acidental.
# Em memoria de proposito — um processo uvicorn, volume de reuniao.
_ESCRITAS: dict[int, deque] = defaultdict(deque)


def _checar_ritmo(uid: int) -> None:
    agora = time.monotonic()
    janela = _ESCRITAS[uid]
    while janela and agora - janela[0] > 60:
        janela.popleft()
    if len(janela) >= config.COMENTARIO_MAX_POR_MINUTO:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitos comentarios em sequencia. Aguarde um instante.",
        )
    janela.append(agora)


def _carregar_ou_404(cid: int):
    row = com_db.obter(cid)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comentario nao encontrado.")
    return row


def _exigir_posse(row, usuario: UsuarioPublico) -> None:
    """Gestor mexe no proprio comentario; admin mexe em qualquer um."""
    if row["autor_id"] != usuario.id and usuario.papel != Papel.admin:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Voce so pode alterar os proprios comentarios.",
        )


def _checar_janela_edicao(row) -> None:
    horas = config.COMENTARIO_JANELA_EDICAO_HORAS
    if not horas:
        return
    criado = datetime.strptime(row["criado_em"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    if datetime.now(timezone.utc) - criado > timedelta(hours=horas):
        raise HTTPException(
            status.HTTP_410_GONE,
            f"A janela de edicao de {horas}h expirou. Arquive e crie um novo.",
        )


# ---------------------------------------------------------------------- leitura
@router.get("/resumo", response_model=None)  # devolve dict OU 304 sem corpo
def resumo(
    resposta: Response,
    req: Request,
    pagina: str = Query(..., description="visao-executiva | equipes | dre | custos"),
    filtro: Filtro = Depends(get_filtro),
    _usuario: UsuarioPublico = Depends(obter_usuario_atual),
) -> dict | Response:
    """Contagem por visual da pagina, no contexto atual — alimenta os badges.

    Uma requisicao por pagina (nao uma por visual) e ETag para o vai-e-volta de
    filtros tipico de reuniao.
    """
    if pagina not in contexto.PAGINAS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            f"Pagina desconhecida: '{pagina}'.")

    hashes = {
        vid: contexto.hash_contexto(vid, contexto.reduzir(vid, filtro))
        for vid in contexto.visuais_da_pagina(pagina)
    }
    itens = com_db.resumo(hashes)

    marca = f'W/"{pagina}-{len(itens)}-{max((i["ultimoEm"] for i in itens), default="0")}"'
    if req.headers.get("if-none-match") == marca:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED,
                        headers={"ETag": marca})
    resposta.headers["ETag"] = marca
    return {"pagina": pagina, "itens": itens, "contextoHash": hashes}


@router.get("")
def listar(
    visualId: str = Query(...),
    cursor: str | None = Query(None),
    limite: int = Query(config.COMENTARIO_PAGINA_PADRAO, ge=1,
                        le=config.COMENTARIO_PAGINA_MAX),
    incluirArquivados: bool = Query(False),
    filtro: Filtro = Depends(get_filtro),
    usuario: UsuarioPublico = Depends(obter_usuario_atual),
    store: DataStore = Depends(get_store),
) -> dict:
    """Timeline de um visual no contexto atual (paginada por cursor)."""
    _descrever_ou_422(visualId)
    ctx = contexto.reduzir(visualId, filtro)
    chave = contexto.hash_contexto(visualId, ctx)
    try:
        rows, proximo, total = com_db.listar(chave, incluirArquivados, limite, cursor)
    except (ValueError, TypeError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Cursor invalido.")

    unidades, equipes = _nomes(store)
    rotulo = contexto.rotular(visualId, ctx, unidades, equipes)
    return {
        "visualId": visualId,
        "titulo": contexto.descrever(visualId)[2],
        "contextoHash": chave,
        "contexto": ctx,
        "contextoRotulo": rotulo,
        "itens": [para_api(r, usuario, rotulo) for r in rows],
        "proximoCursor": proximo,
        "total": total,
        "podeComentar": usuario.podeComentar,
    }


@router.get("/periodo")
def periodo(
    ano: int = Query(..., ge=2000, le=2100),
    mes: int | None = Query(None, ge=1, le=12),
    usuario: UsuarioPublico = Depends(obter_usuario_atual),
    store: DataStore = Depends(get_store),
) -> dict:
    """Todos os comentarios ativos do periodo — ata da reuniao e anexo do PDF."""
    rows = com_db.por_periodo(ano, mes)
    unidades, equipes = _nomes(store)
    itens = [
        para_api(r, usuario,
                 contexto.rotular(r["visual_id"], json.loads(r["contexto_json"]),
                                  unidades, equipes))
        for r in rows
    ]
    return {"ano": ano, "mes": mes, "total": len(itens), "itens": itens}


@router.get("/{cid}/auditoria")
def trilha(cid: int, _admin: UsuarioPublico = Depends(exigir_admin)) -> dict:
    _carregar_ou_404(cid)
    return {"comentarioId": cid, "eventos": com_db.auditoria(cid)}


# ---------------------------------------------------------------------- escrita
@router.post("", status_code=status.HTTP_201_CREATED)
def criar(
    dados: ComentarioCriar,
    req: Request,
    filtro: Filtro = Depends(get_filtro),
    usuario: UsuarioPublico = Depends(exigir_comentarista),
    store: DataStore = Depends(get_store),
) -> dict:
    pagina, _escopo, _titulo = _descrever_ou_422(dados.visualId)
    _checar_ritmo(usuario.id)

    ctx = contexto.reduzir(dados.visualId, filtro)
    ip, ua = _origem(req)
    row = com_db.criar(
        visual_id=dados.visualId,
        pagina=pagina,
        contexto_hash=contexto.hash_contexto(dados.visualId, ctx),
        ctx=ctx,
        texto=dados.texto,
        autor=usuario,
        thread_pai_id=dados.threadPaiId,
        ip=ip,
        user_agent=ua,
    )
    return _serializar(row, usuario, store)


@router.put("/{cid}")
def editar(
    cid: int,
    dados: ComentarioEditar,
    req: Request,
    usuario: UsuarioPublico = Depends(exigir_comentarista),
    store: DataStore = Depends(get_store),
) -> dict:
    row = _carregar_ou_404(cid)
    _exigir_posse(row, usuario)
    _checar_janela_edicao(row)
    ip, ua = _origem(req)
    try:
        atualizado = com_db.atualizar_texto(cid, dados.texto, dados.versao,
                                            usuario, ip, ua)
    except com_db.ConflitoDeVersao:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Este comentario foi alterado por outra pessoa. Recarregue a timeline.",
        )
    return _serializar(atualizado, usuario, store)


@router.post("/{cid}/arquivar")
def arquivar(
    cid: int,
    req: Request,
    usuario: UsuarioPublico = Depends(exigir_comentarista),
    store: DataStore = Depends(get_store),
) -> dict:
    row = _carregar_ou_404(cid)
    _exigir_posse(row, usuario)
    ip, ua = _origem(req)
    return _serializar(
        com_db.definir_status(cid, StatusComentario.arquivado, usuario, ip, ua),
        usuario, store,
    )


@router.post("/{cid}/reativar")
def reativar(
    cid: int,
    req: Request,
    usuario: UsuarioPublico = Depends(exigir_comentarista),
    store: DataStore = Depends(get_store),
) -> dict:
    row = _carregar_ou_404(cid)
    _exigir_posse(row, usuario)
    ip, ua = _origem(req)
    return _serializar(
        com_db.definir_status(cid, StatusComentario.ativo, usuario, ip, ua),
        usuario, store,
    )


@router.delete("/{cid}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(cid: int, admin: UsuarioPublico = Depends(exigir_admin)) -> None:
    """Exclusao definitiva (fora da UI padrao) — a auditoria permanece."""
    _carregar_ou_404(cid)
    com_db.excluir(cid, admin)
