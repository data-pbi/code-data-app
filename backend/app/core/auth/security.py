"""Hash de senha (bcrypt) e emissao/validacao de tokens JWT."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app import config

# bcrypt trunca em 72 bytes; truncamos de forma consistente no hash e na verificacao.
_LIMITE_BCRYPT = 72


def _bytes_senha(senha: str) -> bytes:
    return senha.encode("utf-8")[:_LIMITE_BCRYPT]


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(_bytes_senha(senha), bcrypt.gensalt()).decode("utf-8")


def conferir_senha(senha: str, hash_armazenado: str) -> bool:
    try:
        return bcrypt.checkpw(_bytes_senha(senha), hash_armazenado.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def criar_token(sub: str, papel: str) -> tuple[str, int]:
    """Retorna (token, epoch de expiracao)."""
    expira = datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRA_HORAS)
    payload = {"sub": sub, "papel": papel, "exp": expira}
    token = jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALG)
    return token, int(expira.timestamp())


def ler_token(token: str) -> dict | None:
    """Decodifica e valida o token; None se invalido ou expirado."""
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALG])
    except jwt.PyJWTError:
        return None
