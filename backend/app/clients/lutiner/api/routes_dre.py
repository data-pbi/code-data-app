"""KPIs, DRE completa e waterfall."""
from fastapi import APIRouter, Depends

from app.core.api.deps import get_filtro, get_store
from app.core.data.filters import Filtro
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic import dre, waterfall as wf

router = APIRouter(tags=["dre"])


@router.get("/kpis")
def kpis(filtro: Filtro = Depends(get_filtro),
         store: DataStore = Depends(get_store)) -> dict:
    return dre.kpis(store, filtro)


@router.get("/dre")
def dre_completa(filtro: Filtro = Depends(get_filtro),
                 store: DataStore = Depends(get_store)) -> dict:
    return dre.dre_completa(store, filtro)


@router.get("/dre/waterfall")
def dre_waterfall(filtro: Filtro = Depends(get_filtro),
                  store: DataStore = Depends(get_store)) -> dict:
    return wf.waterfall(store, filtro)
