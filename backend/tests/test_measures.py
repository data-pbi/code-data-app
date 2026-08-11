"""Valida a camada semântica contra os valores de referência do cliente
(abril/2026, confirmados no HUB e no log de medidas do Power BI)."""
import pytest

from app.core.data.filters import Filtro
from app.core.data.loader import STORE
from app.clients.lutiner.semantic.dre import agregar, dre_completa
from app.clients.lutiner.semantic.measures import COLS_LINHAS, grao_dre, verba_rateada
from app.clients.lutiner.semantic.waterfall import waterfall

TOL = 0.01
GRUPO_ABR = Filtro(ano=2026, mes=4)


def test_valores_referencia_grupo():
    v = agregar(STORE, GRUPO_ABR)
    assert v[1] == pytest.approx(24_986_500.36, abs=TOL)      # Vendas
    assert v[7] == pytest.approx(5_749_994.66, abs=TOL)       # Margem
    assert v[17] == pytest.approx(160_299.02, abs=TOL)        # Resultado antes IR


def test_vendas_matriz_filial():
    m = agregar(STORE, Filtro(ano=2026, mes=4, unidade=1))
    f = agregar(STORE, Filtro(ano=2026, mes=4, unidade=2))
    assert m[1] == pytest.approx(20_765_566.53, abs=TOL)
    assert f[1] == pytest.approx(4_220_933.83, abs=TOL)


def test_matriz_mais_filial_igual_grupo():
    g = agregar(STORE, GRUPO_ABR)
    m = agregar(STORE, Filtro(ano=2026, mes=4, unidade=1))
    f = agregar(STORE, Filtro(ano=2026, mes=4, unidade=2))
    for n in range(1, 18):
        assert m[n] + f[n] == pytest.approx(g[n], abs=TOL), f"linha {n}"


def test_verba_rateada_soma_igual_fverba():
    total_rateado = verba_rateada(STORE)["L3"].sum()
    total_fverba = STORE.tabela("fVerba")["VlrVerba"].sum()
    assert total_rateado == pytest.approx(total_fverba, abs=TOL)


def test_waterfall_fecha_no_resultado():
    w = waterfall(STORE, GRUPO_ABR)["passos"]
    acumulado = sum(p["valor"] for p in w if p["tipo"] != "total")
    total = next(p for p in w if p["tipo"] == "total")["valor"]
    assert acumulado == pytest.approx(total, abs=TOL)
    assert total == pytest.approx(160_299.02, abs=TOL)


def test_dre_completa_consistente():
    d = dre_completa(STORE, GRUPO_ABR)
    assert len(d["linhas"]) == 17
    for linha in d["linhas"]:
        v = linha["valores"]
        assert v["matriz"] + v["filial"] == pytest.approx(v["grupo"], abs=0.02)
        soma_equipes = sum(linha["porEquipe"].values())
        assert soma_equipes == pytest.approx(v["grupo"], abs=0.05)


def test_grao_sem_nulos():
    g = grao_dre(STORE)
    assert not g[COLS_LINHAS].isna().any().any()
    assert set(g["IdUnidade"].dropna().unique()) <= {1, 2}
