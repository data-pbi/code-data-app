"""Despesas por conta e por centro de custo (página Custos)."""
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.core.api.deps import get_filtro, get_store
from app.core.data.filters import Filtro
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic import series

router = APIRouter(prefix="/despesas", tags=["despesas"])


@router.get("/por-conta")
def por_conta(fonte: Literal["fDespesa", "fDespesaEquipe"] = "fDespesa",
              top: int = Query(30, ge=1, le=300),
              filtro: Filtro = Depends(get_filtro),
              store: DataStore = Depends(get_store)) -> list[dict]:
    return series.despesas_por_conta(store, filtro, fonte, top)


@router.get("/por-centro-custo")
def por_centro_custo(filtro: Filtro = Depends(get_filtro),
                     store: DataStore = Depends(get_store)) -> list[dict]:
    return series.despesas_por_centro_custo(store, filtro)
