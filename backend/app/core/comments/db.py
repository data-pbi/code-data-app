"""Persistencia dos comentarios contextuais e da trilha de auditoria.

Mesmo arquivo SQLite dos usuarios (ver app/db.py) e mesmo estilo sem ORM.

Duas decisoes que sustentam a ata da reuniao:
- comentario nao se apaga, se arquiva (`status`), e toda mutacao vira linha em
  `comentarios_auditoria`;
- o autor entra por FK (id vivo) E por snapshot de nome/papel/cargo — renomear o
  usuario nao reescreve o historico, e ON DELETE RESTRICT impede que a exclusao
  de um usuario deixe comentario orfao.
"""
import base64
import json
import sqlite3
from datetime import datetime, timezone

from app.core.auth.models import UsuarioPublico
from app.core.comments.models import AcaoAuditoria, StatusComentario
from app.db import conectar

_SCHEMA = """
CREATE TABLE IF NOT EXISTS comentarios (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    visual_id      TEXT    NOT NULL,
    pagina         TEXT    NOT NULL,
    contexto_hash  TEXT    NOT NULL,
    contexto_json  TEXT    NOT NULL,
    ano            INTEGER,
    mes            INTEGER,
    unidade        INTEGER,
    texto          TEXT    NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'ativo',
    thread_pai_id  INTEGER REFERENCES comentarios(id) ON DELETE CASCADE,
    autor_id       INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    autor_nome     TEXT    NOT NULL,
    autor_papel    TEXT    NOT NULL,
    autor_cargo    TEXT,
    autor_avatar_url TEXT,
    criado_em      TEXT    NOT NULL,
    editado_em     TEXT,
    editado_por_id INTEGER REFERENCES usuarios(id),
    versao         INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS ix_com_ctx
    ON comentarios (contexto_hash, status, criado_em DESC);
CREATE INDEX IF NOT EXISTS ix_com_visual
    ON comentarios (pagina, visual_id, status);
CREATE INDEX IF NOT EXISTS ix_com_periodo
    ON comentarios (ano, mes, status);
CREATE INDEX IF NOT EXISTS ix_com_autor
    ON comentarios (autor_id);

CREATE TABLE IF NOT EXISTS comentarios_auditoria (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    comentario_id  INTEGER NOT NULL,
    acao           TEXT    NOT NULL,
    texto_anterior TEXT,
    texto_novo     TEXT,
    ator_id        INTEGER NOT NULL,
    ator_nome      TEXT    NOT NULL,
    ator_papel     TEXT    NOT NULL,
    em             TEXT    NOT NULL,
    ip             TEXT,
    user_agent     TEXT
);

CREATE INDEX IF NOT EXISTS ix_aud_com
    ON comentarios_auditoria (comentario_id, em DESC);
"""


def init_db() -> None:
    with conectar() as con:
        con.executescript(_SCHEMA)


def _agora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------- cursor
def _codificar_cursor(row: sqlite3.Row) -> str:
    return base64.urlsafe_b64encode(
        f"{row['criado_em']}|{row['id']}".encode("utf-8")
    ).decode("ascii")


def _decodificar_cursor(cursor: str) -> tuple[str, int]:
    """Levanta ValueError se o cursor for invalido."""
    bruto = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
    criado_em, _, cid = bruto.rpartition("|")
    return criado_em, int(cid)


# ------------------------------------------------------------------ auditoria
def _registrar(
    con: sqlite3.Connection,
    comentario_id: int,
    acao: AcaoAuditoria,
    ator: UsuarioPublico,
    texto_anterior: str | None = None,
    texto_novo: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> None:
    con.execute(
        "INSERT INTO comentarios_auditoria"
        " (comentario_id, acao, texto_anterior, texto_novo, ator_id, ator_nome,"
        "  ator_papel, em, ip, user_agent)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (comentario_id, acao.value, texto_anterior, texto_novo, ator.id, ator.nome,
         ator.papel.value, _agora(), ip, user_agent),
    )


def auditoria(comentario_id: int) -> list[dict]:
    with conectar() as con:
        rows = con.execute(
            "SELECT * FROM comentarios_auditoria WHERE comentario_id = ?"
            " ORDER BY em DESC, id DESC",
            (comentario_id,),
        ).fetchall()
    return [{
        "id": r["id"],
        "acao": r["acao"],
        "textoAnterior": r["texto_anterior"],
        "textoNovo": r["texto_novo"],
        "ator": {"id": r["ator_id"], "nome": r["ator_nome"], "papel": r["ator_papel"]},
        "em": r["em"],
        "ip": r["ip"],
        "userAgent": r["user_agent"],
    } for r in rows]


# ------------------------------------------------------------------- consultas
def obter(comentario_id: int) -> sqlite3.Row | None:
    with conectar() as con:
        return con.execute(
            "SELECT * FROM comentarios WHERE id = ?", (comentario_id,)
        ).fetchone()


def listar(
    contexto_hash: str,
    incluir_arquivados: bool = False,
    limite: int = 20,
    cursor: str | None = None,
) -> tuple[list[sqlite3.Row], str | None, int]:
    """Timeline paginada por keyset (criado_em, id) — estavel sob insercao.

    Retorna (itens, proximo_cursor, total).
    """
    onde = ["contexto_hash = ?"]
    args: list = [contexto_hash]
    if not incluir_arquivados:
        onde.append("status = ?")
        args.append(StatusComentario.ativo.value)

    # o total e do contexto inteiro, nao da pagina: guardamos o WHERE antes
    # de acrescentar a clausula do cursor
    onde_total, args_total = list(onde), list(args)
    if cursor:
        criado_em, cid = _decodificar_cursor(cursor)
        onde.append("(criado_em < ? OR (criado_em = ? AND id < ?))")
        args += [criado_em, criado_em, cid]

    with conectar() as con:
        # limite+1 revela se ha proxima pagina sem uma segunda consulta
        rows = con.execute(
            f"SELECT * FROM comentarios WHERE {' AND '.join(onde)}"
            " ORDER BY criado_em DESC, id DESC LIMIT ?",
            (*args, limite + 1),
        ).fetchall()
        total = con.execute(
            f"SELECT COUNT(*) AS n FROM comentarios"
            f" WHERE {' AND '.join(onde_total)}",
            args_total,
        ).fetchone()["n"]

    proximo = _codificar_cursor(rows[limite - 1]) if len(rows) > limite else None
    return rows[:limite], proximo, total


def resumo(hashes: dict[str, str]) -> list[dict]:
    """Contagem por visual num unico SELECT — alimenta todos os badges da pagina.

    `hashes` mapeia visual_id -> contexto_hash (ja derivado do filtro atual).
    Visuais sem comentario ficam de fora da resposta.
    """
    if not hashes:
        return []
    por_hash = {h: v for v, h in hashes.items()}
    marcas = ",".join("?" * len(por_hash))
    with conectar() as con:
        rows = con.execute(
            f"SELECT contexto_hash, COUNT(*) AS total, MAX(criado_em) AS ultimo_em"
            f"  FROM comentarios"
            f" WHERE contexto_hash IN ({marcas}) AND status = 'ativo'"
            f" GROUP BY contexto_hash",
            tuple(por_hash),
        ).fetchall()
        itens = []
        for r in rows:
            autor = con.execute(
                "SELECT autor_nome FROM comentarios"
                " WHERE contexto_hash = ? AND status = 'ativo'"
                " ORDER BY criado_em DESC, id DESC LIMIT 1",
                (r["contexto_hash"],),
            ).fetchone()
            itens.append({
                "visualId": por_hash[r["contexto_hash"]],
                "contextoHash": r["contexto_hash"],
                "total": r["total"],
                "ultimoEm": r["ultimo_em"],
                "ultimoAutor": autor["autor_nome"] if autor else None,
            })
    return sorted(itens, key=lambda i: i["visualId"])


def por_periodo(ano: int, mes: int | None = None) -> list[sqlite3.Row]:
    """Comentarios ativos do periodo — ata da reuniao e anexo do PDF."""
    onde = ["status = 'ativo'", "ano = ?"]
    args: list = [ano]
    if mes is not None:
        onde.append("mes = ?")
        args.append(mes)
    with conectar() as con:
        return con.execute(
            f"SELECT * FROM comentarios WHERE {' AND '.join(onde)}"
            " ORDER BY pagina, visual_id, criado_em DESC",
            args,
        ).fetchall()


def contar_do_autor(autor_id: int) -> int:
    with conectar() as con:
        return con.execute(
            "SELECT COUNT(*) AS n FROM comentarios WHERE autor_id = ?", (autor_id,)
        ).fetchone()["n"]


# -------------------------------------------------------------------- mutacoes
def criar(
    *,
    visual_id: str,
    pagina: str,
    contexto_hash: str,
    ctx: dict,
    texto: str,
    autor: UsuarioPublico,
    thread_pai_id: int | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> sqlite3.Row:
    agora = _agora()
    with conectar() as con:
        cur = con.execute(
            "INSERT INTO comentarios"
            " (visual_id, pagina, contexto_hash, contexto_json, ano, mes, unidade,"
            "  texto, status, thread_pai_id, autor_id, autor_nome, autor_papel,"
            "  autor_cargo, autor_avatar_url, criado_em, versao)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ativo', ?, ?, ?, ?, ?, ?, ?, 1)",
            (visual_id, pagina, contexto_hash,
             json.dumps(ctx, sort_keys=True, ensure_ascii=False),
             ctx.get("ano"), ctx.get("mes"), ctx.get("unidade"),
             texto, thread_pai_id, autor.id, autor.nome, autor.papel.value,
             autor.cargo, autor.avatarUrl, agora),
        )
        novo_id = cur.lastrowid
        _registrar(con, novo_id, AcaoAuditoria.criado, autor,
                   texto_novo=texto, ip=ip, user_agent=user_agent)
        return con.execute(
            "SELECT * FROM comentarios WHERE id = ?", (novo_id,)
        ).fetchone()


class ConflitoDeVersao(Exception):
    """Outra pessoa editou o comentario entre a leitura e a gravacao."""


def atualizar_texto(
    comentario_id: int,
    texto: str,
    versao: int,
    ator: UsuarioPublico,
    ip: str | None = None,
    user_agent: str | None = None,
) -> sqlite3.Row:
    agora = _agora()
    with conectar() as con:
        atual = con.execute(
            "SELECT texto FROM comentarios WHERE id = ?", (comentario_id,)
        ).fetchone()
        cur = con.execute(
            "UPDATE comentarios SET texto = ?, editado_em = ?, editado_por_id = ?,"
            "       versao = versao + 1"
            " WHERE id = ? AND versao = ?",
            (texto, agora, ator.id, comentario_id, versao),
        )
        if cur.rowcount == 0:
            raise ConflitoDeVersao
        _registrar(con, comentario_id, AcaoAuditoria.editado, ator,
                   texto_anterior=atual["texto"] if atual else None,
                   texto_novo=texto, ip=ip, user_agent=user_agent)
        return con.execute(
            "SELECT * FROM comentarios WHERE id = ?", (comentario_id,)
        ).fetchone()


def definir_status(
    comentario_id: int,
    status: StatusComentario,
    ator: UsuarioPublico,
    ip: str | None = None,
    user_agent: str | None = None,
) -> sqlite3.Row:
    acao = (AcaoAuditoria.arquivado if status == StatusComentario.arquivado
            else AcaoAuditoria.reativado)
    with conectar() as con:
        con.execute(
            "UPDATE comentarios SET status = ? WHERE id = ?",
            (status.value, comentario_id),
        )
        _registrar(con, comentario_id, acao, ator, ip=ip, user_agent=user_agent)
        return con.execute(
            "SELECT * FROM comentarios WHERE id = ?", (comentario_id,)
        ).fetchone()


def excluir(comentario_id: int, ator: UsuarioPublico) -> bool:
    """Hard delete (admin). A auditoria sobrevive — nao tem FK para comentarios."""
    with conectar() as con:
        atual = con.execute(
            "SELECT texto FROM comentarios WHERE id = ?", (comentario_id,)
        ).fetchone()
        if atual is None:
            return False
        con.execute("DELETE FROM comentarios WHERE id = ?", (comentario_id,))
        _registrar(con, comentario_id, AcaoAuditoria.excluido, ator,
                   texto_anterior=atual["texto"])
        return True
