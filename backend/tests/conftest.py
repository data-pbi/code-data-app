"""Fixtures compartilhadas: banco de usuarios isolado e clientes autenticados."""
import contextlib
import gc
import pathlib
import tempfile

import pytest
from fastapi.testclient import TestClient

from app import config


@pytest.fixture(scope="session", autouse=True)
def _db_temp():
    """Aponta o banco de usuarios para um arquivo temporario (nao toca o real)."""
    tmp = pathlib.Path(tempfile.gettempdir()) / "lutiner_test_usuarios.db"
    if tmp.exists():
        tmp.unlink()
    config.DB_USUARIOS = tmp
    from app.core.auth import db
    from app.core.comments import db as com_db
    db.init_db()
    com_db.init_db()
    yield
    # WAL deixa arquivos irmaos e mantem o .db travado enquanto houver conexao
    # viva; um gc.collect() fecha as que sobraram nas requisicoes do TestClient.
    gc.collect()
    for sufixo in ("", "-wal", "-shm"):
        p = tmp.with_name(tmp.name + sufixo)
        with contextlib.suppress(FileNotFoundError, PermissionError):
            p.unlink()


@pytest.fixture(scope="session")
def token_admin(_db_temp) -> str:
    from app.core.auth import db, security
    from app.core.auth.models import Papel, UsuarioCriar

    if db.autenticar("admin_test", "admin12345") is None:
        db.criar(UsuarioCriar(
            usuario="admin_test", nome="Admin Teste",
            senha="admin12345", papel=Papel.admin,
        ))
    u = db.autenticar("admin_test", "admin12345")
    token, _ = security.criar_token(str(u.id), u.papel.value)
    return token


def _token_de(usuario: str, senha: str, nome: str, papel, cliente_slug: str | None = None) -> str:
    """Cria (se preciso) e devolve o token do usuario com aquele papel."""
    from app.core.auth import db, security
    from app.core.auth.models import UsuarioCriar

    if db.autenticar(usuario, senha) is None:
        db.criar(UsuarioCriar(usuario=usuario, nome=nome, senha=senha, papel=papel,
                              cargo="Diretor Comercial", clienteSlug=cliente_slug))
    u = db.autenticar(usuario, senha)
    token, _ = security.criar_token(str(u.id), u.papel.value)
    return token


@pytest.fixture(scope="session")
def token_gestor(_db_temp) -> str:
    from app.core.auth.models import Papel
    return _token_de("gestor_test", "gestor12345", "Ana Gestora", Papel.gestor)


@pytest.fixture(scope="session")
def token_gestor2(_db_temp) -> str:
    from app.core.auth.models import Papel
    return _token_de("gestor2_test", "gestor12345", "Bruno Gestor", Papel.gestor)


@pytest.fixture(scope="session")
def token_cliente(_db_temp) -> str:
    from app.core.auth.models import Papel
    return _token_de("cliente_test", "cliente12345", "Carla Cliente", Papel.cliente,
                     cliente_slug="lutiner")


@pytest.fixture(scope="session")
def token_cliente_outro_slug(_db_temp) -> str:
    """Vinculado a um slug que nao e 'lutiner' — usado para testar o 403."""
    from app.core.auth.models import Papel
    return _token_de("cliente_outro_test", "cliente12345", "Davi Outro Cliente",
                     Papel.cliente, cliente_slug="outrocliente")


@pytest.fixture()
def client_anon() -> TestClient:
    from app.main import app
    return TestClient(app)


def _client_com(token: str) -> TestClient:
    from app.main import app
    c = TestClient(app)
    c.headers.update({"Authorization": f"Bearer {token}"})
    return c


@pytest.fixture()
def client_gestor(token_gestor) -> TestClient:
    return _client_com(token_gestor)


@pytest.fixture()
def client_gestor2(token_gestor2) -> TestClient:
    return _client_com(token_gestor2)


@pytest.fixture()
def client_cliente(token_cliente) -> TestClient:
    return _client_com(token_cliente)


@pytest.fixture()
def client_cliente_outro_slug(token_cliente_outro_slug) -> TestClient:
    return _client_com(token_cliente_outro_slug)


@pytest.fixture()
def client(token_admin) -> TestClient:
    """Cliente autenticado como admin (Bearer)."""
    from app.main import app
    c = TestClient(app)
    c.headers.update({"Authorization": f"Bearer {token_admin}"})
    return c
