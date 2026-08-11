"""Login, dados do usuario logado e CRUD de usuarios (admin)."""
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import db, security
from app.core.auth.deps import exigir_admin, obter_usuario_atual
from app.core.auth.models import (
    LoginRequest,
    Papel,
    TokenResponse,
    UsuarioAtualizar,
    UsuarioCriar,
    UsuarioPublico,
)
from app.core.comments import db as com_db

router = APIRouter(prefix="/api", tags=["auth"])


# --------------------------------------------------------------------- sessao
@router.post("/auth/login", response_model=TokenResponse)
def login(dados: LoginRequest) -> TokenResponse:
    usuario = db.autenticar(dados.usuario, dados.senha)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario ou senha invalidos.",
        )
    token, expira = security.criar_token(sub=str(usuario.id), papel=usuario.papel.value)
    return TokenResponse(token=token, expiraEm=expira, usuario=usuario.com_permissoes())


@router.get("/auth/me")
def eu(usuario: UsuarioPublico = Depends(obter_usuario_atual)) -> dict:
    return usuario.com_permissoes()


# ---------------------------------------------------------- gestao de usuarios
def _admins_ativos_alem_de(uid: int | None) -> int:
    return sum(
        1 for u in db.listar() if u.papel == Papel.admin and u.ativo and u.id != uid
    )


@router.get("/usuarios")
def listar_usuarios(_: UsuarioPublico = Depends(exigir_admin)) -> list[dict]:
    return [u.com_permissoes() for u in db.listar()]


@router.post("/usuarios", status_code=status.HTTP_201_CREATED)
def criar_usuario(
    dados: UsuarioCriar, _: UsuarioPublico = Depends(exigir_admin)
) -> dict:
    try:
        novo = db.criar(dados)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return novo.com_permissoes()


@router.put("/usuarios/{uid}")
def atualizar_usuario(
    uid: int,
    dados: UsuarioAtualizar,
    admin: UsuarioPublico = Depends(exigir_admin),
) -> dict:
    alvo = db.obter_por_id(uid)
    if alvo is None:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado.")

    # trava anti-lockout: nao rebaixar/desativar o ultimo admin ativo
    perde_admin = (dados.papel is not None and dados.papel != Papel.admin) or (
        dados.ativo is False
    )
    if alvo.papel == Papel.admin and perde_admin and _admins_ativos_alem_de(uid) == 0:
        raise HTTPException(
            status_code=400,
            detail="Este e o unico administrador ativo — mantenha ao menos um.",
        )

    # vinculo de cliente: a regra depende do papel FINAL (payload ou o que
    # ja esta no banco), so da pra checar depois do merge — por isso fica
    # aqui e nao em UsuarioAtualizar (que so ve o payload parcial).
    papel_final = dados.papel if dados.papel is not None else alvo.papel
    cliente_final = dados.clienteSlug if dados.clienteSlug is not None else alvo.clienteSlug
    if papel_final == Papel.cliente and not cliente_final:
        raise HTTPException(
            status_code=400,
            detail="Usuarios com papel 'cliente' precisam de um cliente vinculado.",
        )
    if papel_final != Papel.cliente and cliente_final:
        raise HTTPException(
            status_code=400,
            detail="Apenas usuarios com papel 'cliente' podem ter um cliente vinculado.",
        )

    atualizado = db.atualizar(uid, dados)
    if atualizado is None:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado.")
    return atualizado.com_permissoes()


@router.delete("/usuarios/{uid}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_usuario(uid: int, admin: UsuarioPublico = Depends(exigir_admin)) -> None:
    alvo = db.obter_por_id(uid)
    if alvo is None:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado.")
    if uid == admin.id:
        raise HTTPException(
            status_code=400, detail="Voce nao pode excluir a propria conta."
        )
    if alvo.papel == Papel.admin and _admins_ativos_alem_de(uid) == 0:
        raise HTTPException(
            status_code=400,
            detail="Este e o unico administrador ativo — mantenha ao menos um.",
        )
    # comentario e ata de reuniao: nao pode perder o autor (FK ON DELETE RESTRICT)
    if com_db.contar_do_autor(uid) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este usuario possui comentarios — desative-o em vez de excluir.",
        )
    db.excluir(uid)
