"""Dependencies FastAPI: filtro global e DataStore singleton."""
from fastapi import HTTPException, Query

from app.core.data.filters import Filtro
from app.core.data.loader import STORE, DataStore


def get_store() -> DataStore:
    return STORE


def get_filtro(
    ano: int | None = Query(None, ge=2000, le=2100),
    mes: int | None = Query(None, ge=1, le=12),
    unidade: int | None = Query(None, description="1=Matriz, 2=Filial, omitido=Grupo"),
    equipe: list[int] | None = Query(None),
) -> Filtro:
    if unidade is not None and unidade not in (1, 2):
        raise HTTPException(status_code=422, detail="unidade deve ser 1 (Matriz) ou 2 (Filial)")
    return Filtro(ano=ano, mes=mes, unidade=unidade, equipes=tuple(equipe or ()))
