"""Modelos e papeis da autenticacao.

Papeis e o que cada um pode fazer:
- cliente: visualiza SOMENTE o dashboard do cliente vinculado (clienteSlug).
- gestor: visualiza qualquer dashboard (escolhe na tela de selecao) + comenta.
- admin: gerencia usuarios (criar/editar/excluir); nunca abre dashboard.
"""
import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator

from app import config


class Papel(str, Enum):
    admin = "admin"
    gestor = "gestor"
    cliente = "cliente"


def pode_gerenciar_usuarios(papel: Papel) -> bool:
    return papel == Papel.admin


def pode_comentar(papel: Papel) -> bool:
    return papel in (Papel.admin, Papel.gestor)


class UsuarioPublico(BaseModel):
    """Usuario sem o hash da senha — seguro para expor na API."""

    id: int
    usuario: str
    nome: str
    papel: Papel
    ativo: bool
    criadoEm: str
    cargo: str | None = None       # "Diretora Comercial" — exibido na timeline
    avatarUrl: str | None = None   # sem foto, o front cai nas iniciais do nome
    clienteSlug: str | None = None  # obrigatorio quando papel == cliente

    # permissoes derivadas do papel (o frontend usa para liberar UI)
    @property
    def podeGerenciarUsuarios(self) -> bool:
        return pode_gerenciar_usuarios(self.papel)

    @property
    def podeComentar(self) -> bool:
        return pode_comentar(self.papel)

    def com_permissoes(self) -> dict:
        d = self.model_dump()
        d["podeGerenciarUsuarios"] = self.podeGerenciarUsuarios
        d["podeComentar"] = self.podeComentar
        return d


class LoginRequest(BaseModel):
    usuario: str
    senha: str


class TokenResponse(BaseModel):
    token: str
    tipo: str = "bearer"
    expiraEm: int  # epoch (segundos)
    usuario: dict  # UsuarioPublico.com_permissoes()


def _validar_senha(v: str) -> str:
    if len(v) < config.SENHA_MIN:
        raise ValueError(f"A senha deve ter ao menos {config.SENHA_MIN} caracteres.")
    return v


def _validar_login(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("O login nao pode ser vazio.")
    if len(v) > 60:
        raise ValueError("O login deve ter no maximo 60 caracteres.")
    return v


_RE_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _validar_slug(v: str | None) -> str | None:
    """Formato do slug de cliente — nao valida existencia.

    Clientes "em construcao" nao tem pacote em app/clients/, entao nunca
    aparecem em registry.descobrir(); validar contra o registry quebraria
    justamente o caso que precisa funcionar (vincular um usuario a um
    cliente que ainda nao tem dashboard).
    """
    if v is None or v == "":
        return v  # "" sinaliza "limpar o vinculo", mesmo padrao de cargo/avatarUrl
    v = v.strip().lower()
    if not _RE_SLUG.match(v) or len(v) > 60:
        raise ValueError("Identificador de cliente invalido.")
    return v


class UsuarioCriar(BaseModel):
    usuario: str
    nome: str = Field(min_length=1, max_length=120)
    senha: str
    papel: Papel = Papel.cliente
    cargo: str | None = Field(default=None, max_length=120)
    avatarUrl: str | None = Field(default=None, max_length=500)
    clienteSlug: str | None = Field(default=None, max_length=60)

    _v_login = field_validator("usuario")(_validar_login)
    _v_senha = field_validator("senha")(_validar_senha)
    _v_cliente_slug = field_validator("clienteSlug")(_validar_slug)

    @model_validator(mode="after")
    def _v_papel_cliente(self) -> "UsuarioCriar":
        if self.papel == Papel.cliente and not self.clienteSlug:
            raise ValueError("Usuarios com papel 'cliente' precisam de um cliente vinculado.")
        if self.papel != Papel.cliente and self.clienteSlug:
            raise ValueError("Apenas usuarios com papel 'cliente' podem ter um cliente vinculado.")
        return self


class UsuarioAtualizar(BaseModel):
    """Todos os campos opcionais — atualizacao parcial (admin).

    A regra cruzada "papel==cliente exige clienteSlug" depende do estado
    *final* apos o merge com o registro existente — fica na rota
    (routes_auth.py), nao aqui, no mesmo estilo da trava anti-lockout.
    """

    nome: str | None = Field(default=None, min_length=1, max_length=120)
    senha: str | None = None
    papel: Papel | None = None
    ativo: bool | None = None
    cargo: str | None = Field(default=None, max_length=120)
    avatarUrl: str | None = Field(default=None, max_length=500)
    clienteSlug: str | None = Field(default=None, max_length=60)

    @field_validator("senha")
    @classmethod
    def _v_senha(cls, v: str | None) -> str | None:
        return None if v is None else _validar_senha(v)

    _v_cliente_slug = field_validator("clienteSlug")(_validar_slug)
