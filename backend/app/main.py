"""Composition root da plataforma.

Monta duas camadas:

  GLOBAL   /api/auth/*, /api/usuarios/*, /api/comentarios/*
           login, papeis e comentarios valem para a plataforma inteira.

  CLIENTE  /api/c/<slug>/*      rota canonica, uma por cliente
           /api/*               atalho do cliente ativo (compatibilidade)

O atalho existe para o front atual, que ainda chama /api/kpis direto. Quando
a UI passar a montar o slug na URL, basta parar de montar o alias — nenhuma
outra linha muda.
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.clients import registry
from app.core.api import routes_auth, routes_comentarios
from app.core.auth import db as auth_db
from app.core.auth.deps import exigir_acesso_ao_cliente
from app.core.comments import db as com_db

CLIENTES = registry.descobrir()


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth_db.init_db()               # usuarios (cria/migra a tabela)
    auth_db.semear_admin_inicial()  # admin padrao no primeiro startup
    com_db.init_db()                # comentarios + trilha de auditoria
    for cliente in CLIENTES.values():
        if cliente.aquecer:
            cliente.aquecer()       # aquece o cache de dados do cliente
    yield


app = FastAPI(title="Code Data App", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["meta"])
def liveness() -> dict:
    """Sonda publica de liveness (nao expoe dados)."""
    return {"status": "ok", "clientes": sorted(CLIENTES)}


# ------------------------------------------------------------------- global
# /auth/login e publico; /auth/me e /usuarios protegem-se internamente
app.include_router(routes_auth.router)
# comentarios: leitura para autenticado, escrita so para gestor/admin —
# cada rota declara a propria dependency
app.include_router(routes_comentarios.router)


# ------------------------------------------------------------------ clientes
# cada slug ganha a propria dependency: autentica (qualquer papel visualiza)
# E, se o usuario for papel=cliente, exige que o slug bata com o dele —
# exigir_acesso_ao_cliente ja injeta obter_usuario_atual internamente.
for slug, cliente in CLIENTES.items():
    protegido = [Depends(exigir_acesso_ao_cliente(slug))]
    for router in cliente.routers:
        app.include_router(router, prefix=f"/api/c/{slug}", dependencies=protegido)
        if slug == config.CLIENTE_ATIVO:
            app.include_router(router, prefix="/api", dependencies=protegido)
