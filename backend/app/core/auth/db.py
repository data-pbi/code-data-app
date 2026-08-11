"""Persistencia dos usuarios em SQLite (stdlib, sem ORM)."""
import sqlite3
from datetime import datetime, timezone

from app import config
from app.core.auth import security
from app.core.auth.models import Papel, UsuarioAtualizar, UsuarioCriar, UsuarioPublico
from app.db import conectar as _conectar

_SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario    TEXT NOT NULL UNIQUE COLLATE NOCASE,
    nome       TEXT NOT NULL,
    papel      TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    ativo      INTEGER NOT NULL DEFAULT 1,
    criado_em  TEXT NOT NULL
);
"""

# Colunas acrescentadas depois da v1 — a timeline de comentarios mostra o cargo
# e o avatar do autor. ALTER TABLE nao aceita IF NOT EXISTS: checamos antes.
_COLUNAS_EXTRA = {"cargo": "TEXT", "avatar_url": "TEXT", "cliente_slug": "TEXT"}


def init_db() -> None:
    with _conectar() as con:
        con.executescript(_SCHEMA)
        existentes = {r["name"] for r in con.execute("PRAGMA table_info(usuarios)")}
        for coluna, tipo in _COLUNAS_EXTRA.items():
            if coluna not in existentes:
                con.execute(f"ALTER TABLE usuarios ADD COLUMN {coluna} {tipo}")
        # backfill: usuarios papel=cliente criados antes do vinculo existir
        # ficariam bloqueados por exigir_acesso_ao_cliente ate um admin editar
        # cada um manualmente — assume o cliente ativo do deploy.
        con.execute(
            "UPDATE usuarios SET cliente_slug = ?"
            " WHERE papel = 'cliente' AND cliente_slug IS NULL",
            (config.CLIENTE_ATIVO,),
        )


def _para_publico(row: sqlite3.Row) -> UsuarioPublico:
    chaves = row.keys()
    return UsuarioPublico(
        id=row["id"],
        usuario=row["usuario"],
        nome=row["nome"],
        papel=Papel(row["papel"]),
        ativo=bool(row["ativo"]),
        criadoEm=row["criado_em"],
        cargo=row["cargo"] if "cargo" in chaves else None,
        avatarUrl=row["avatar_url"] if "avatar_url" in chaves else None,
        clienteSlug=row["cliente_slug"] if "cliente_slug" in chaves else None,
    )


def contar() -> int:
    with _conectar() as con:
        return con.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"]


def listar() -> list[UsuarioPublico]:
    with _conectar() as con:
        rows = con.execute(
            "SELECT * FROM usuarios ORDER BY usuario COLLATE NOCASE"
        ).fetchall()
    return [_para_publico(r) for r in rows]


def obter_por_id(uid: int) -> UsuarioPublico | None:
    with _conectar() as con:
        row = con.execute("SELECT * FROM usuarios WHERE id = ?", (uid,)).fetchone()
    return _para_publico(row) if row else None


def criar(dados: UsuarioCriar) -> UsuarioPublico:
    """Cria um usuario. Levanta ValueError se o login ja existir."""
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    try:
        with _conectar() as con:
            cur = con.execute(
                "INSERT INTO usuarios"
                " (usuario, nome, papel, senha_hash, ativo, criado_em, cargo, avatar_url,"
                "  cliente_slug)"
                " VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)",
                (
                    dados.usuario.strip(),
                    dados.nome.strip(),
                    dados.papel.value,
                    security.gerar_hash(dados.senha),
                    agora,
                    dados.cargo,
                    dados.avatarUrl,
                    dados.clienteSlug,
                ),
            )
            novo_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"Ja existe um usuario com o login '{dados.usuario}'.")
    return obter_por_id(novo_id)  # type: ignore[return-value]


def atualizar(uid: int, dados: UsuarioAtualizar) -> UsuarioPublico | None:
    campos: list[str] = []
    valores: list = []
    if dados.nome is not None:
        campos.append("nome = ?")
        valores.append(dados.nome.strip())
    if dados.papel is not None:
        campos.append("papel = ?")
        valores.append(dados.papel.value)
    if dados.ativo is not None:
        campos.append("ativo = ?")
        valores.append(1 if dados.ativo else 0)
    if dados.senha is not None:
        campos.append("senha_hash = ?")
        valores.append(security.gerar_hash(dados.senha))
    if dados.cargo is not None:
        campos.append("cargo = ?")
        valores.append(dados.cargo.strip() or None)
    if dados.avatarUrl is not None:
        campos.append("avatar_url = ?")
        valores.append(dados.avatarUrl.strip() or None)
    if dados.clienteSlug is not None:
        campos.append("cliente_slug = ?")
        valores.append(dados.clienteSlug.strip() or None)
    if not campos:
        return obter_por_id(uid)
    valores.append(uid)
    with _conectar() as con:
        cur = con.execute(
            f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?", valores
        )
        if cur.rowcount == 0:
            return None
    return obter_por_id(uid)


def excluir(uid: int) -> bool:
    with _conectar() as con:
        cur = con.execute("DELETE FROM usuarios WHERE id = ?", (uid,))
        return cur.rowcount > 0


def autenticar(usuario: str, senha: str) -> UsuarioPublico | None:
    """Valida credenciais; ignora usuarios inativos."""
    with _conectar() as con:
        row = con.execute(
            "SELECT * FROM usuarios WHERE usuario = ? COLLATE NOCASE", (usuario.strip(),)
        ).fetchone()
    if not row or not row["ativo"]:
        return None
    if not security.conferir_senha(senha, row["senha_hash"]):
        return None
    return _para_publico(row)


def semear_admin_inicial() -> None:
    """Cria o admin padrao no primeiro startup (quando nao ha usuarios)."""
    if contar() > 0:
        return
    criar(
        UsuarioCriar(
            usuario=config.ADMIN_INICIAL_USUARIO,
            nome=config.ADMIN_INICIAL_NOME,
            senha=config.ADMIN_INICIAL_SENHA,
            papel=Papel.admin,
        )
    )
    print(
        "[auth] Admin inicial criado: "
        f"'{config.ADMIN_INICIAL_USUARIO}' / '{config.ADMIN_INICIAL_SENHA}' "
        "— TROQUE a senha apos o primeiro login."
    )
