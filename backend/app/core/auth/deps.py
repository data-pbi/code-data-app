"""Dependencies de autenticacao/autorizacao para as rotas FastAPI."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth import db, security
from app.core.auth.models import Papel, UsuarioPublico, pode_comentar

_bearer = HTTPBearer(auto_error=False, description="Token JWT do login")

_NAO_AUTENTICADO = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Nao autenticado.",
    headers={"WWW-Authenticate": "Bearer"},
)


def obter_usuario_atual(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UsuarioPublico:
    if cred is None or not cred.credentials:
        raise _NAO_AUTENTICADO
    payload = security.ler_token(cred.credentials)
    if not payload or "sub" not in payload:
        raise _NAO_AUTENTICADO
    try:
        uid = int(payload["sub"])
    except (TypeError, ValueError):
        raise _NAO_AUTENTICADO
    usuario = db.obter_por_id(uid)
    if usuario is None or not usuario.ativo:
        raise _NAO_AUTENTICADO
    return usuario


def exigir_admin(
    usuario: UsuarioPublico = Depends(obter_usuario_atual),
) -> UsuarioPublico:
    if usuario.papel != Papel.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas administradores podem executar esta acao.",
        )
    return usuario


def exigir_comentarista(
    usuario: UsuarioPublico = Depends(obter_usuario_atual),
) -> UsuarioPublico:
    """Escrita de comentarios: gestor e admin. Cliente le, mas nao escreve.

    O papel vem do banco (obter_usuario_atual recarrega o usuario), nao do
    token: um gestor rebaixado perde a escrita na requisicao seguinte, sem
    esperar o token de 8h expirar.
    """
    if not pode_comentar(usuario.papel):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas gestores podem comentar.",
        )
    return usuario


def exigir_acesso_ao_cliente(slug: str):
    """Autorizacao por tenant: usuario papel=cliente so acessa o proprio slug.

    Fabrica (nao uma dependency estatica) porque precisa fechar sobre o slug
    da rota — main.py cria uma instancia por cliente montado. Gestor e admin
    sempre passam: gestor escolhe o cliente na tela de selecao (sem vinculo
    fixo), admin nunca chega a chamar rota de dashboard pela UI, mas nao ha
    motivo pra bloquear via API por consistencia.
    """
    def _dep(usuario: UsuarioPublico = Depends(obter_usuario_atual)) -> UsuarioPublico:
        if usuario.papel == Papel.cliente and usuario.clienteSlug != slug:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Voce nao tem acesso a este cliente.",
            )
        return usuario

    return _dep
