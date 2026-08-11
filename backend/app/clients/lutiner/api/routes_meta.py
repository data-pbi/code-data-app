"""Endpoints de saúde e opções de filtro."""
from fastapi import APIRouter, Depends

from app.core.api.deps import get_store
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic.measures import grao_dre
from app.clients.lutiner.semantic.series import _NOMES_MES

router = APIRouter(tags=["meta"])


@router.get("/health")
def health(store: DataStore = Depends(get_store)) -> dict:
    return {"status": "ok", "csvToken": store.token}


@router.get("/filters")
def filters(store: DataStore = Depends(get_store)) -> dict:
    g = grao_dre(store)
    meses = (g[["Ano", "Mes"]].drop_duplicates()
             .sort_values(["Ano", "Mes"]).itertuples())
    equipes = store.tabela("dEquipe").sort_values("IdEquipe")
    unidades = store.tabela("dUnidade").sort_values("IdUnidade")
    return {
        "anos": sorted(int(a) for a in g["Ano"].dropna().unique()),
        "meses": [{"ano": int(m.Ano), "mes": int(m.Mes),
                   "nome": _NOMES_MES[int(m.Mes)],
                   "anoMes": f"{int(m.Ano)}-{int(m.Mes):02d}"} for m in meses],
        "unidades": [{"id": int(r.IdUnidade), "nome": r.NomeUnidade}
                     for r in unidades.itertuples()],
        "equipes": [{"id": int(r.IdEquipe), "nome": r.NomeEquipe, "canal": r.Canal}
                    for r in equipes.itertuples()],
    }
