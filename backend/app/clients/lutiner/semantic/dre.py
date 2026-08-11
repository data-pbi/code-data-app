"""Agregações da DRE: KPIs e a demonstração completa (17 linhas)."""
import pandas as pd

from app import config
from app.core.data.filters import Filtro, aplicar
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic.measures import COLS_LINHAS, grao_dre


def agregar(store: DataStore, filtro: Filtro) -> dict[int, float]:
    """Soma as 17 linhas do grão sob o filtro. Retorna {numero_linha: valor}."""
    g = aplicar(grao_dre(store), filtro)
    somas = g[COLS_LINHAS].sum()
    return {n: float(somas[f"L{n}"]) for n in range(1, 18)}


def _mes_anterior(store: DataStore, filtro: Filtro) -> Filtro | None:
    if filtro.ano is None or filtro.mes is None:
        return None
    ano, mes = (filtro.ano, filtro.mes - 1) if filtro.mes > 1 else (filtro.ano - 1, 12)
    g = grao_dre(store)
    if not ((g["Ano"] == ano) & (g["Mes"] == mes)).any():
        return None
    return Filtro(ano=ano, mes=mes, unidade=filtro.unidade, equipes=filtro.equipes)


def _kpis_de(valores: dict[int, float]) -> dict:
    vendas = valores[1]
    return {
        "vendas": round(vendas, 2),
        "margem": round(valores[7], 2),
        "margemPct": round(valores[7] / vendas, 6) if vendas else None,
        "resultadoAntesIR": round(valores[17], 2),
    }


def kpis(store: DataStore, filtro: Filtro) -> dict:
    resultado = _kpis_de(agregar(store, filtro))
    anterior = _mes_anterior(store, filtro)
    resultado["mesAnterior"] = _kpis_de(agregar(store, anterior)) if anterior else None
    return resultado


def dre_completa(store: DataStore, filtro: Filtro) -> dict:
    """17 linhas × {matriz, filial, grupo} + abertura por equipe.

    As colunas Matriz/Filial/Grupo ignoram o filtro de unidade (são a abertura);
    `porEquipe` respeita o filtro completo.
    """
    sem_unidade = Filtro(ano=filtro.ano, mes=filtro.mes, unidade=None,
                         equipes=filtro.equipes)
    g = aplicar(grao_dre(store), sem_unidade)

    soma_matriz = g[g["IdUnidade"] == config.ID_MATRIZ][COLS_LINHAS].sum()
    soma_filial = g[g["IdUnidade"] == config.ID_FILIAL][COLS_LINHAS].sum()
    soma_grupo = g[COLS_LINHAS].sum()

    por_equipe = (aplicar(grao_dre(store), filtro)
                  .groupby("IdEquipe")[COLS_LINHAS].sum())
    vendas_grupo = float(soma_grupo["L1"])

    linhas = []
    for num, id_linha, nome, tipo in config.LINHAS_DRE:
        col = f"L{num}"
        linhas.append({
            "num": num,
            "id": id_linha,
            "nome": nome,
            "tipo": tipo,
            "valores": {
                "matriz": round(float(soma_matriz[col]), 2),
                "filial": round(float(soma_filial[col]), 2),
                "grupo": round(float(soma_grupo[col]), 2),
            },
            "porEquipe": {int(ide): round(float(v), 2)
                          for ide, v in por_equipe[col].items()},
            "pctVendasGrupo": (round(float(soma_grupo[col]) / vendas_grupo, 6)
                               if vendas_grupo else None),
        })
    return {"linhas": linhas}
