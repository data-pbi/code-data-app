"""Filtro global (ano, mes, unidade, equipes) aplicado aos frames.

Regra fixa do modelo: fVerba NÃO tem IdUnidade — a visão por unidade da verba
sai do rateio em semantic.measures, nunca de filtro direto.
"""
from dataclasses import dataclass, field

import pandas as pd


@dataclass(frozen=True)
class Filtro:
    ano: int | None = None
    mes: int | None = None
    unidade: int | None = None          # None = Grupo (Matriz + Filial)
    equipes: tuple[int, ...] = field(default_factory=tuple)


def aplicar(df: pd.DataFrame, filtro: Filtro, com_unidade: bool = True) -> pd.DataFrame:
    mask = pd.Series(True, index=df.index)
    if filtro.ano is not None and "Ano" in df.columns:
        mask &= df["Ano"] == filtro.ano
    if filtro.mes is not None and "Mes" in df.columns:
        mask &= df["Mes"] == filtro.mes
    if com_unidade and filtro.unidade is not None and "IdUnidade" in df.columns:
        mask &= df["IdUnidade"] == filtro.unidade
    if filtro.equipes and "IdEquipe" in df.columns:
        mask &= df["IdEquipe"].isin(filtro.equipes)
    return df[mask]
