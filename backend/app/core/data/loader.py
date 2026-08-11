"""Carrega os 19 CSVs do star schema com cache invalidado por mtime."""
import threading

import pandas as pd

from app import config

# colunas de data por tabela (parse explicito — formato ISO nos CSVs)
_COLUNAS_DATA = {
    "dCalendario": ["DtCompleta", "AnoMes"],
    "fMargem": ["DtReferencia"],
    "fVerba": ["DtReferencia"],
    "fComissao": ["DtReferencia"],
    "fBeneficio": ["DtReferencia"],
    "fDespesa": ["DtReferencia"],
    "fFinanceiro": ["DtReferencia"],
    "fImpostoPago": ["DtReferencia"],
    "fRemuneracaoGestao": ["DtReferencia"],
    "fDespesaEquipe": ["DtReferencia"],
    "fLogisticaRateio": ["DtReferencia"],
    "fRateioComercial": ["DtReferencia"],
}

_TABELAS = [
    "dCalendario", "dUnidade", "dEquipe", "dDepartamento", "dCentroCusto",
    "dConta", "dEntidadeJuridica", "dBeneficio",
    "fMargem", "fVerba", "fComissao", "fBeneficio", "fDespesa", "fFinanceiro",
    "fImpostoPago", "fRemuneracaoGestao", "fDespesaEquipe", "fLogisticaRateio",
    "fRateioComercial",
]


def _ler_csv(nome: str) -> pd.DataFrame:
    caminho = config.DIR_PADRAO / f"{nome}.csv"
    df = pd.read_csv(
        caminho,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
        parse_dates=_COLUNAS_DATA.get(nome, []),
        dtype={"IdConta": str},  # dConta usa chave textual
    )
    # Ids inteiros (evita float por NaN implicito)
    for col in df.columns:
        if col.startswith("Id") and col != "IdConta":
            df[col] = df[col].astype("Int64")
    # celula vazia = 0 nas colunas de valor (mesma semantica do gerador: `or 0.0`)
    numericas = df.select_dtypes(include="float").columns
    df[numericas] = df[numericas].fillna(0.0)
    # colunas derivadas de tempo nas fatos
    if "DtReferencia" in df.columns:
        df["Ano"] = df["DtReferencia"].dt.year.astype("Int64")
        df["Mes"] = df["DtReferencia"].dt.month.astype("Int64")
        df["AnoMes"] = df["DtReferencia"].dt.strftime("%Y-%m")
    return df


class DataStore:
    """Singleton de dados: relê os CSVs quando algum mtime muda."""

    def __init__(self) -> None:
        # RLock: derivado() chama tabela() com o lock já em posse (reentrância)
        self._lock = threading.RLock()
        self._token: float | None = None
        self._tabelas: dict[str, pd.DataFrame] = {}
        self._derivados: dict[str, pd.DataFrame] = {}

    def _mtime_token(self) -> float:
        arquivos = list(config.DIR_PADRAO.glob("*.csv"))
        if not arquivos:
            return 0.0
        return max(p.stat().st_mtime for p in arquivos)

    def _garantir(self) -> None:
        token = self._mtime_token()
        with self._lock:
            if token != self._token:
                try:
                    novas = {t: _ler_csv(t) for t in _TABELAS}
                except Exception:
                    # ETL em andamento apaga/regrava os CSVs: enquanto isso,
                    # continua servindo o snapshot anterior e tenta de novo
                    # na próxima request (token não avança).
                    if self._tabelas:
                        return
                    raise
                self._tabelas = novas
                self._derivados = {}
                self._token = token

    def tabela(self, nome: str) -> pd.DataFrame:
        self._garantir()
        return self._tabelas[nome]

    @property
    def token(self) -> float:
        self._garantir()
        return self._token or 0.0

    def derivado(self, chave: str, fabrica) -> pd.DataFrame:
        """Cache de frames derivados (ex.: grão da DRE), preso ao mesmo token."""
        self._garantir()
        with self._lock:
            if chave not in self._derivados:
                self._derivados[chave] = fabrica(self)
            return self._derivados[chave]


STORE = DataStore()
