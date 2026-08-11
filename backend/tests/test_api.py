"""Testes de contrato da API (TestClient, sem servidor)."""
import pytest


def test_health_publico(client_anon):
    r = client_anon.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_sem_token_401(client_anon):
    assert client_anon.get("/api/kpis", params={"ano": 2026, "mes": 4}).status_code == 401
    assert client_anon.get("/api/filters").status_code == 401


def test_filters(client):
    r = client.get("/api/filters")
    assert r.status_code == 200
    corpo = r.json()
    assert len(corpo["equipes"]) == 7
    assert len(corpo["unidades"]) == 2
    assert {"ano": 2026, "mes": 4, "nome": "Abril", "anoMes": "2026-04"} in corpo["meses"]


def test_kpis_referencia(client):
    r = client.get("/api/kpis", params={"ano": 2026, "mes": 4})
    assert r.status_code == 200
    k = r.json()
    assert k["vendas"] == pytest.approx(24_986_500.36, abs=0.01)
    assert k["resultadoAntesIR"] == pytest.approx(160_299.02, abs=0.01)


def test_dre_17_linhas(client):
    r = client.get("/api/dre", params={"ano": 2026, "mes": 4})
    assert r.status_code == 200
    assert len(r.json()["linhas"]) == 17


def test_unidade_invalida_422(client):
    assert client.get("/api/kpis", params={"unidade": 3}).status_code == 422


def test_mes_sem_dados_zera(client):
    r = client.get("/api/kpis", params={"ano": 2030, "mes": 1})
    assert r.status_code == 200
    assert r.json()["vendas"] == 0


def test_series_e_aberturas(client):
    for rota in ("/api/series/vendas-mensal", "/api/equipes/resultado",
                 "/api/equipes/composicao-custos", "/api/unidades/vendas-margem",
                 "/api/departamentos/margem", "/api/despesas/por-conta",
                 "/api/despesas/por-centro-custo"):
        r = client.get(rota, params={"ano": 2026, "mes": 4})
        assert r.status_code == 200, rota
        assert isinstance(r.json(), list), rota


def test_job_status_idle(client):
    r = client.get("/api/jobs/relatorio/status")
    assert r.status_code == 200
    assert r.json()["estado"] in ("idle", "running", "done", "error")


# ------------------------------------------------------------------ auth/RBAC
def test_login_e_me(client_anon, token_admin):
    r = client_anon.post("/api/auth/login",
                         json={"usuario": "admin_test", "senha": "admin12345"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["usuario"]["papel"] == "admin"
    assert corpo["usuario"]["podeGerenciarUsuarios"] is True
    tok = corpo["token"]
    me = client_anon.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert me.status_code == 200
    assert me.json()["usuario"] == "admin_test"


def test_login_invalido_401(client_anon):
    r = client_anon.post("/api/auth/login",
                         json={"usuario": "admin_test", "senha": "errada"})
    assert r.status_code == 401


def test_admin_cria_e_exclui_usuario(client):
    novo = client.post("/api/usuarios", json={
        "usuario": "cliente_x", "nome": "Cliente X",
        "senha": "cliente123", "papel": "cliente", "clienteSlug": "lutiner",
    })
    assert novo.status_code == 201, novo.text
    uid = novo.json()["id"]
    assert novo.json()["podeComentar"] is False
    assert novo.json()["clienteSlug"] == "lutiner"

    # login duplicado -> 409
    dup = client.post("/api/usuarios", json={
        "usuario": "cliente_x", "nome": "Outro",
        "senha": "cliente123", "papel": "cliente", "clienteSlug": "lutiner",
    })
    assert dup.status_code == 409

    assert client.delete(f"/api/usuarios/{uid}").status_code == 204


def test_cliente_nao_gerencia_usuarios(client, client_anon):
    client.post("/api/usuarios", json={
        "usuario": "cliente_y", "nome": "Cliente Y",
        "senha": "cliente123", "papel": "cliente", "clienteSlug": "lutiner",
    })
    login = client_anon.post("/api/auth/login",
                             json={"usuario": "cliente_y", "senha": "cliente123"})
    tok = login.json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    # cliente ve o dashboard...
    assert client_anon.get("/api/kpis", params={"ano": 2026, "mes": 4},
                           headers=h).status_code == 200
    # ...mas nao gerencia usuarios
    assert client_anon.get("/api/usuarios", headers=h).status_code == 403


def test_senha_curta_rejeitada(client):
    r = client.post("/api/usuarios", json={
        "usuario": "z", "nome": "Z", "senha": "123", "papel": "cliente",
    })
    assert r.status_code == 422


# ------------------------------------------------------- vinculo usuario x cliente
def test_criar_cliente_sem_vinculo_422(client):
    r = client.post("/api/usuarios", json={
        "usuario": "sem_vinculo", "nome": "Sem Vinculo",
        "senha": "cliente123", "papel": "cliente",
    })
    assert r.status_code == 422


def test_criar_gestor_com_vinculo_422(client):
    r = client.post("/api/usuarios", json={
        "usuario": "gestor_com_vinculo", "nome": "Gestor Com Vinculo",
        "senha": "gestor12345", "papel": "gestor", "clienteSlug": "lutiner",
    })
    assert r.status_code == 422


def test_editar_sem_limpar_vinculo_ao_trocar_papel_400(client):
    novo = client.post("/api/usuarios", json={
        "usuario": "editar_vinculo", "nome": "Editar Vinculo",
        "senha": "cliente123", "papel": "cliente", "clienteSlug": "lutiner",
    })
    uid = novo.json()["id"]
    # muda pra gestor sem limpar o clienteSlug -> inconsistente
    r = client.put(f"/api/usuarios/{uid}", json={"papel": "gestor"})
    assert r.status_code == 400
    # limpando explicitamente (mesma convencao de cargo/avatarUrl: "" = limpar)
    ok = client.put(f"/api/usuarios/{uid}", json={"papel": "gestor", "clienteSlug": ""})
    assert ok.status_code == 200
    assert ok.json()["clienteSlug"] is None


def test_editar_removendo_vinculo_de_cliente_400(client):
    novo = client.post("/api/usuarios", json={
        "usuario": "remove_vinculo", "nome": "Remove Vinculo",
        "senha": "cliente123", "papel": "cliente", "clienteSlug": "lutiner",
    })
    uid = novo.json()["id"]
    r = client.put(f"/api/usuarios/{uid}", json={"clienteSlug": ""})
    assert r.status_code == 400


def test_cliente_acessa_o_proprio_slug(client_cliente):
    r = client_cliente.get("/api/c/lutiner/filters")
    assert r.status_code == 200


def test_cliente_nao_acessa_slug_alheio_403(client_cliente_outro_slug):
    r = client_cliente_outro_slug.get("/api/c/lutiner/filters")
    assert r.status_code == 403


def test_gestor_acessa_qualquer_slug(client_gestor):
    r = client_gestor.get("/api/c/lutiner/filters")
    assert r.status_code == 200
