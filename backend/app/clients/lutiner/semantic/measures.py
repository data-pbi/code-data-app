"""As 17 linhas da DRE calculadas no grão (IdEquipe, IdUnidade, Ano, Mes).

Todas as linhas são aditivas nesse grão (L5/L7/L11/L15/L17 são combinações
lineares e L12 = 0,25% de L1), portanto qualquer agregação (Grupo, Matriz,
Filial, por equipe, por mês) é uma soma simples do grão — Matriz + Filial ==
Grupo por construção.

Referência de negócio: gerar_resultado_matriz.py::calcular_dre + medidas DAX
do projeto_lutiner.pbip. Diferença intencional: a linha 3 (Verbas a Receber)
usa o rateio Matriz/Filial por departamento do Power BI, não o "100% Matriz"
do Excel gerado.
"""
import numpy as np
import pandas as pd

from app import config
from app.core.data.loader import DataStore

CHAVE = ["IdEquipe", "IdUnidade", "Ano", "Mes"]
COLS_LINHAS = [f"L{n}" for n in range(1, 18)]


def verba_rateada(store: DataStore) -> pd.DataFrame:
    """Linha 3 por (equipe, unidade, mês) — regra do Power BI.

    Por (equipe, departamento, mês): taxa = Verba / VendaTotal(todas unidades);
    VerbaFilial = taxa × VendaFilial; VerbaMatriz = Verba − VerbaFilial.
    Departamento sem venda → verba integral na Matriz (taxa 0).
    """
    kd = ["IdEquipe", "IdDepartamento", "Ano", "Mes"]
    fv = store.tabela("fVerba")
    fm = store.tabela("fMargem")

    verba_d = fv.groupby(kd, as_index=False)["VlrVerba"].sum()
    venda_total_d = (fm.groupby(kd, as_index=False)["VlrVenda"].sum()
                       .rename(columns={"VlrVenda": "VendaTotal"}))
    venda_filial_d = (fm[fm["IdUnidade"] == config.ID_FILIAL]
                        .groupby(kd, as_index=False)["VlrVenda"].sum()
                        .rename(columns={"VlrVenda": "VendaFilial"}))

    df = (verba_d.merge(venda_total_d, on=kd, how="left")
                 .merge(venda_filial_d, on=kd, how="left"))
    df[["VendaTotal", "VendaFilial"]] = df[["VendaTotal", "VendaFilial"]].fillna(0.0)
    taxa = np.where(df["VendaTotal"] != 0, df["VlrVerba"] / df["VendaTotal"], 0.0)
    df["VerbaFilial"] = taxa * df["VendaFilial"]
    df["VerbaMatriz"] = df["VlrVerba"] - df["VerbaFilial"]

    agg = df.groupby(["IdEquipe", "Ano", "Mes"], as_index=False)[
        ["VerbaMatriz", "VerbaFilial"]].sum()
    matriz = agg.assign(IdUnidade=config.ID_MATRIZ, L3=agg["VerbaMatriz"])
    filial = agg.assign(IdUnidade=config.ID_FILIAL, L3=agg["VerbaFilial"])
    out = pd.concat([matriz, filial], ignore_index=True)[CHAVE + ["L3"]]
    out["IdUnidade"] = out["IdUnidade"].astype("Int64")
    return out


def _soma_por_grao(df: pd.DataFrame, col_valor: str, nome: str) -> pd.DataFrame:
    return (df.groupby(CHAVE, as_index=False)[col_valor].sum()
              .rename(columns={col_valor: nome}))


def _construir_grao(store: DataStore) -> pd.DataFrame:
    fm = store.tabela("fMargem").assign(
        _L4=lambda d: d["VlrICMS"] + d["VlrPIS"] + d["VlrCOFINS"])
    base = fm.groupby(CHAVE, as_index=False).agg(
        L1=("VlrVenda", "sum"),
        L2=("VlrCMVCustoMedio", "sum"),
        L4=("_L4", "sum"))

    fc = store.tabela("fComissao").assign(
        _L6=lambda d: d["VlrComissao"] * (1 + config.MULT_ENCARGO_13)
        + d["VlrG9"] + d["VlrFeriasRescisao"] + d["VlrINSS"] + d["VlrFGTS"])
    fde = store.tabela("fDespesaEquipe")
    flog = store.tabela("fLogisticaRateio")

    partes = [
        verba_rateada(store),
        _soma_por_grao(fc, "_L6", "L6"),
        _soma_por_grao(store.tabela("fRemuneracaoGestao"), "Valor", "L8"),
        _soma_por_grao(fde[fde["TipoDespesa"] == "Direta"], "Valor", "L9"),
        _soma_por_grao(fde[fde["TipoDespesa"] == "Reembolsável"], "Valor", "L10"),
        _soma_por_grao(flog[flog["TipoLogistica"] == "Interna"], "Valor", "L13"),
        _soma_por_grao(flog[flog["TipoLogistica"] == "Externa"], "Valor", "L14"),
        _soma_por_grao(store.tabela("fRateioComercial"), "Valor", "L16"),
    ]
    grao = base
    for parte in partes:
        grao = grao.merge(parte, on=CHAVE, how="outer")

    presentes = [c for c in grao.columns if c.startswith("L")]
    grao[presentes] = grao[presentes].fillna(0.0)

    grao["L5"] = grao["L2"] - grao["L3"] + grao["L4"]
    grao["L7"] = grao["L1"] - grao["L5"] - grao["L6"]
    grao["L11"] = grao["L7"] - grao["L8"] - grao["L9"] - grao["L10"]
    grao["L12"] = config.TAXA_PROVISAO_PERDAS * grao["L1"]
    grao["L15"] = grao["L11"] - grao["L12"] - grao["L13"] - grao["L14"]
    grao["L17"] = grao["L15"] - grao["L16"]
    return grao[CHAVE + COLS_LINHAS]


def grao_dre(store: DataStore) -> pd.DataFrame:
    return store.derivado("grao_dre", _construir_grao)
