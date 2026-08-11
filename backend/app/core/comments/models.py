"""Modelos de entrada e serializacao dos comentarios contextuais."""
import json
import sqlite3
from enum import Enum

from pydantic import BaseModel, Field, field_validator

from app import config
from app.core.auth.models import Papel, UsuarioPublico
from app.core.comments import contexto


class StatusComentario(str, Enum):
    ativo = "ativo"
    arquivado = "arquivado"


class AcaoAuditoria(str, Enum):
    criado = "criado"
    editado = "editado"
    arquivado = "arquivado"
    reativado = "reativado"
    excluido = "excluido"


def _validar_texto(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("O comentario nao pode ser vazio.")
    if len(v) > config.COMENTARIO_TEXTO_MAX:
        raise ValueError(
            f"O comentario deve ter no maximo {config.COMENTARIO_TEXTO_MAX} caracteres."
        )
    return v


class ComentarioCriar(BaseModel):
    """O contexto NAO vem daqui — vem dos query params, derivado no servidor."""

    visualId: str = Field(min_length=1, max_length=60)
    texto: str
    threadPaiId: int | None = None

    _v_texto = field_validator("texto")(_validar_texto)


class ComentarioEditar(BaseModel):
    texto: str
    versao: int = Field(ge=1, description="versao lida — trava de escrita concorrente")

    _v_texto = field_validator("texto")(_validar_texto)


def _iniciais(nome: str) -> str:
    partes = [p for p in nome.split() if p]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def para_api(
    row: sqlite3.Row,
    usuario: UsuarioPublico,
    contexto_rotulo: str | None = None,
) -> dict:
    """Serializa a linha do banco no formato que o front consome.

    `podeEditar` sai calculado do servidor: a regra de posse (autor, ou admin)
    fica num lugar so e o front nao a reimplementa.
    """
    ctx = json.loads(row["contexto_json"])
    pode_editar = (
        row["autor_id"] == usuario.id or usuario.papel == Papel.admin
    ) and usuario.podeComentar
    return {
        "id": row["id"],
        "visualId": row["visual_id"],
        "pagina": row["pagina"],
        "contextoHash": row["contexto_hash"],
        "contexto": ctx,
        "contextoRotulo": (
            contexto_rotulo
            if contexto_rotulo is not None
            else contexto.rotular(row["visual_id"], ctx)
        ),
        "texto": row["texto"],
        "status": row["status"],
        "threadPaiId": row["thread_pai_id"],
        "autor": {
            "id": row["autor_id"],
            "nome": row["autor_nome"],
            "papel": row["autor_papel"],
            "cargo": row["autor_cargo"],
            "avatarUrl": row["autor_avatar_url"],
            "iniciais": _iniciais(row["autor_nome"]),
        },
        "criadoEm": row["criado_em"],
        "editadoEm": row["editado_em"],
        "versao": row["versao"],
        "podeEditar": pode_editar,
    }
