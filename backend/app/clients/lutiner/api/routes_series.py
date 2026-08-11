"""Séries temporais e aberturas por equipe/unidade/departamento."""
from fastapi import APIRouter, Depends, Query

from app.core.api.deps import get_filtro, get_store
from app.core.data.filters import Filtro
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic import series

router = APIRouter(tags=["series"])


@router.get("/series/vendas-mensal")
def vendas_mensal(filtro: Filtro = Depends(get_filtro),
                  store: DataStore = Depends(get_store)) -> list[dict]:
    return series.vendas_mensal(store, filtro)


@router.get("/equipes/resultado")
def equipes_resultado(filtro: Filtro = Depends(get_filtro),
                      store: DataStore = Depends(get_store)) -> list[dict]:
    return series.equipes_resultado(store, filtro)


@router.get("/equipes/composicao-custos")
def equipes_composicao(filtro: Filtro = Depends(get_filtro),
                       store: DataStore = Depends(get_store)) -> list[dict]:
    return series.equipes_composicao_custos(store, filtro)


@router.get("/unidades/vendas-margem")
def unidades_vendas_margem(filtro: Filtro = Depends(get_filtro),
                           store: DataStore = Depends(get_store)) -> list[dict]:
    return series.unidades_vendas_margem(store, filtro)


@router.get("/departamentos/margem")
def departamentos_margem(top: int = Query(20, ge=1, le=100),
                         filtro: Filtro = Depends(get_filtro),
                         store: DataStore = Depends(get_store)) -> list[dict]:
    return series.departamentos_margem(store, filtro, top)
