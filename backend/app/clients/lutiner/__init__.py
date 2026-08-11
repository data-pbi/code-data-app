"""Modulo do cliente Grupo Lutiner.

Tudo que e especifico do negocio dele mora aqui: a DRE de 17 linhas, as
medidas, as rotas de dados e os scripts de ETL. O nucleo nao importa nada
deste pacote.
"""
from app.clients.base import Cliente
from app.clients.lutiner.api import (
    routes_despesas,
    routes_dre,
    routes_jobs,
    routes_meta,
    routes_series,
)
from app.clients.lutiner.semantic.measures import grao_dre
from app.core.data.loader import STORE


def _aquecer() -> None:
    """Le os CSVs e monta o grao da DRE antes da primeira requisicao."""
    grao_dre(STORE)


CLIENTE = Cliente(
    slug="lutiner",
    nome="Grupo Lutiner",
    routers=(
        routes_meta.router,
        routes_dre.router,
        routes_series.router,
        routes_despesas.router,
        routes_jobs.router,
    ),
    aquecer=_aquecer,
)
