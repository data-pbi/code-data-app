"""Séries e aberturas: tempo, equipe, unidade, departamento, conta, centro de custo."""
import pandas as pd

from app.core.data.filters import Filtro, aplicar
from app.core.datas import NOMES_MES
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic.measures import COLS_LINHAS, grao_dre

# reexportado: routes_meta importa daqui desde a versao anterior
_NOMES_MES = NOMES_MES


def _pct(num: float, den: float) -> float | None:
    return round(num / den, 6) if den else None


def vendas_mensal(store: DataStore, filtro: Filtro) -> list[dict]:
    """Todos os meses (ignora o filtro de mês/ano — é a série histórica)."""
    f = Filtro(unidade=filtro.unidade, equipes=filtro.equipes)
    g = aplicar(grao_dre(store), f).groupby(["Ano", "Mes"], as_index=False)[
        COLS_LINHAS].sum().sort_values(["Ano", "Mes"])
    return [{
        "anoMes": f"{int(r.Ano)}-{int(r.Mes):02d}",
        "ano": int(r.Ano),
        "mes": int(r.Mes),
        "nomeMes": _NOMES_MES[int(r.Mes)],
        "vendas": round(r.L1, 2),
        "margem": round(r.L7, 2),
        "margemPct": _pct(r.L7, r.L1),
    } for r in g.itertuples()]


def _por_equipe(store: DataStore, filtro: Filtro) -> pd.DataFrame:
    g = aplicar(grao_dre(store), filtro).groupby("IdEquipe", as_index=False)[
        COLS_LINHAS].sum()
    equipes = store.tabela("dEquipe")
    return g.merge(equipes, on="IdEquipe", how="left")


def equipes_resultado(store: DataStore, filtro: Filtro) -> list[dict]:
    g = _por_equipe(store, filtro).sort_values("L11", ascending=False)
    return [{
        "idEquipe": int(r.IdEquipe),
        "nome": r.NomeEquipe,
        "canal": r.Canal,
        "vendas": round(r.L1, 2),
        "margem": round(r.L7, 2),
        "margemPct": _pct(r.L7, r.L1),
        "resultadoDireto": round(r.L11, 2),
        "resultadoAntesIR": round(r.L17, 2),
    } for r in g.itertuples()]


def equipes_composicao_custos(store: DataStore, filtro: Filtro) -> list[dict]:
    g = _por_equipe(store, filtro).sort_values("IdEquipe")
    return [{
        "idEquipe": int(r.IdEquipe),
        "nome": r.NomeEquipe,
        "remuneracaoGestao": round(r.L8, 2),
        "despesasDiretas": round(r.L9, 2),
        "despesasReembolsaveis": round(r.L10, 2),
        "logisticaInterna": round(r.L13, 2),
        "logisticaExterna": round(r.L14, 2),
        "rateioComercial": round(r.L16, 2),
    } for r in g.itertuples()]


def unidades_vendas_margem(store: DataStore, filtro: Filtro) -> list[dict]:
    """Abertura por unidade — ignora o filtro de unidade (é a própria abertura)."""
    f = Filtro(ano=filtro.ano, mes=filtro.mes, equipes=filtro.equipes)
    g = aplicar(grao_dre(store), f).groupby("IdUnidade", as_index=False)[
        COLS_LINHAS].sum()
    g = g.merge(store.tabela("dUnidade"), on="IdUnidade", how="left").sort_values("IdUnidade")
    return [{
        "idUnidade": int(r.IdUnidade),
        "nome": r.NomeUnidade,
        "vendas": round(r.L1, 2),
        "margem": round(r.L7, 2),
        "margemPct": _pct(r.L7, r.L1),
        "resultadoAntesIR": round(r.L17, 2),
    } for r in g.itertuples()]


def departamentos_margem(store: DataStore, filtro: Filtro, top: int) -> list[dict]:
    fm = aplicar(store.tabela("fMargem"), filtro)
    g = fm.groupby("IdDepartamento", as_index=False).agg(
        vendas=("VlrVenda", "sum"), margem=("VlrLucroCustoMedio", "sum"))
    # verba por departamento: fVerba não tem unidade — total do depto
    fv = aplicar(store.tabela("fVerba"), filtro, com_unidade=False)
    verba = fv.groupby("IdDepartamento", as_index=False)["VlrVerba"].sum()
    g = (g.merge(verba, on="IdDepartamento", how="left")
          .merge(store.tabela("dDepartamento"), on="IdDepartamento", how="left"))
    g["VlrVerba"] = g["VlrVerba"].fillna(0.0)
    g = g.sort_values("vendas", ascending=False).head(top)
    return [{
        "idDepartamento": int(r.IdDepartamento),
        "nome": r.NomeDepartamento,
        "vendas": round(r.vendas, 2),
        "margem": round(r.margem, 2),
        "margemPct": _pct(r.margem, r.vendas),
        "verba": round(r.VlrVerba, 2),
    } for r in g.itertuples()]


def despesas_por_conta(store: DataStore, filtro: Filtro, fonte: str, top: int) -> list[dict]:
    if fonte == "fDespesaEquipe":
        df = aplicar(store.tabela("fDespesaEquipe"), filtro)
        col = "Valor"
    else:
        df = aplicar(store.tabela("fDespesa"), filtro)  # não tem IdEquipe (filtro é no-op)
        col = "VlrDespesa"
    g = df.groupby("IdConta", as_index=False)[col].sum().rename(columns={col: "valor"})
    total = float(g["valor"].sum())
    g = (g.merge(store.tabela("dConta"), on="IdConta", how="left")
          .sort_values("valor", ascending=False).head(top))
    return [{
        "idConta": r.IdConta,
        "descricaoConta": r.DescricaoConta if isinstance(r.DescricaoConta, str) else r.IdConta,
        "valor": round(r.valor, 2),
        "pct": _pct(r.valor, total),
    } for r in g.itertuples()]


def despesas_por_centro_custo(store: DataStore, filtro: Filtro) -> list[dict]:
    df = aplicar(store.tabela("fDespesa"), filtro)
    g = df.groupby("IdCentroCusto", as_index=False)["VlrDespesa"].sum()
    total = float(g["VlrDespesa"].sum())
    g = (g.merge(store.tabela("dCentroCusto"), on="IdCentroCusto", how="left")
          .sort_values("VlrDespesa", ascending=False))
    return [{
        "idCentroCusto": int(r.IdCentroCusto),
        "nome": r.NomeCentroCusto,
        "valor": round(r.VlrDespesa, 2),
        "pct": _pct(r.VlrDespesa, total),
    } for r in g.itertuples()]
