"""Comentarios contextuais: contexto/hash, RBAC, posse, concorrencia e trilha."""
import pytest

from app.core.comments import contexto
from app.core.data.filters import Filtro

FILTRO_PADRAO = {"ano": 2026, "mes": 4, "unidade": 1}


def _criar(client, visual_id="kpi-vendas", texto="Comentario de teste", **params):
    return client.post(
        "/api/comentarios",
        params={**FILTRO_PADRAO, **params},
        json={"visualId": visual_id, "texto": texto},
    )


# ---------------------------------------------------------------- contexto/hash
def test_hash_e_estavel_e_canonico():
    a = Filtro(ano=2026, mes=4, unidade=1, equipes=(3, 1))
    b = Filtro(ano=2026, mes=4, unidade=1, equipes=(1, 3))  # ordem diferente
    ha = contexto.hash_contexto("kpi-vendas", contexto.reduzir("kpi-vendas", a))
    hb = contexto.hash_contexto("kpi-vendas", contexto.reduzir("kpi-vendas", b))
    assert ha == hb


def test_hash_muda_com_o_visual():
    f = Filtro(ano=2026, mes=4, unidade=1)
    h1 = contexto.hash_contexto("kpi-vendas", contexto.reduzir("kpi-vendas", f))
    h2 = contexto.hash_contexto("kpi-margem", contexto.reduzir("kpi-margem", f))
    assert h1 != h2


def test_escopo_ignora_dimensao_que_o_visual_nao_enxerga():
    """A serie mensal e historica: trocar de mes nao pode esconder o comentario."""
    abril = Filtro(ano=2026, mes=4, unidade=1)
    maio = Filtro(ano=2026, mes=5, unidade=1)
    vid = "grafico-serie-vendas"
    assert contexto.reduzir(vid, abril) == contexto.reduzir(vid, maio)

    # ja o KPI de vendas depende do mes
    assert contexto.reduzir("kpi-vendas", abril) != contexto.reduzir("kpi-vendas", maio)


def test_escopo_do_comparativo_por_unidade_ignora_unidade():
    matriz = Filtro(ano=2026, mes=4, unidade=1)
    filial = Filtro(ano=2026, mes=4, unidade=2)
    assert (contexto.reduzir("grafico-unidades", matriz)
            == contexto.reduzir("grafico-unidades", filial))


def test_linhas_da_dre_sao_ancoras_validas():
    pagina, escopo, titulo = contexto.descrever("dre-linha-17")
    assert pagina == "dre"
    assert "Resultado antes IR" in titulo
    with pytest.raises(contexto.VisualDesconhecido):
        contexto.descrever("dre-linha-18")


def test_rotulo_legivel():
    vid = "kpi-vendas"
    ctx = contexto.reduzir(vid, Filtro(ano=2026, mes=4, unidade=1))
    rotulo = contexto.rotular(vid, ctx, {1: "Matriz"}, {})
    assert rotulo == "Abril/2026 · Matriz · Todas as equipes"


# ------------------------------------------------------------------------ RBAC
def test_sem_token_401(client_anon):
    assert client_anon.get("/api/comentarios/resumo",
                           params={"pagina": "dre"}).status_code == 401


def test_cliente_le_mas_nao_escreve(client_cliente):
    assert client_cliente.get("/api/comentarios/resumo",
                              params={"pagina": "dre", **FILTRO_PADRAO}).status_code == 200
    r = _criar(client_cliente)
    assert r.status_code == 403
    assert "gestores" in r.json()["detail"]


def test_gestor_cria_e_ve_na_timeline(client_gestor):
    novo = _criar(client_gestor, "dre-linha-17", "Rateio comercial extraordinario.")
    assert novo.status_code == 201, novo.text
    corpo = novo.json()
    assert corpo["autor"]["papel"] == "gestor"
    assert corpo["autor"]["iniciais"] == "AG"
    assert corpo["autor"]["cargo"] == "Diretor Comercial"
    assert corpo["contextoRotulo"] == "Abril/2026 · Matriz · Todas as equipes"
    assert corpo["versao"] == 1
    assert corpo["podeEditar"] is True

    lista = client_gestor.get("/api/comentarios",
                              params={"visualId": "dre-linha-17", **FILTRO_PADRAO})
    assert lista.status_code == 200
    assert any(i["id"] == corpo["id"] for i in lista.json()["itens"])


def test_comentario_so_aparece_no_proprio_contexto(client_gestor):
    _criar(client_gestor, "kpi-margem", "So para abril/Matriz.")
    outro = client_gestor.get(
        "/api/comentarios",
        params={"visualId": "kpi-margem", "ano": 2026, "mes": 5, "unidade": 1},
    )
    assert outro.json()["total"] == 0


def test_leitor_recebe_pode_editar_falso(client_gestor, client_cliente):
    _criar(client_gestor, "kpi-vendas", "Visivel para o cliente.")
    lista = client_cliente.get("/api/comentarios",
                               params={"visualId": "kpi-vendas", **FILTRO_PADRAO})
    assert lista.json()["podeComentar"] is False
    assert all(i["podeEditar"] is False for i in lista.json()["itens"])


def test_gestor_nao_edita_comentario_alheio(client_gestor, client_gestor2):
    novo = _criar(client_gestor, "kpi-margem-pct", "Meu comentario.")
    cid = novo.json()["id"]
    alheio = client_gestor2.put(f"/api/comentarios/{cid}",
                                json={"texto": "Invadindo", "versao": 1})
    assert alheio.status_code == 403


def test_admin_edita_qualquer_comentario(client_gestor, client):
    novo = _criar(client_gestor, "kpi-resultado-ir", "Original do gestor.")
    cid = novo.json()["id"]
    r = client.put(f"/api/comentarios/{cid}",
                   json={"texto": "Ajustado pelo admin.", "versao": 1})
    assert r.status_code == 200
    assert r.json()["texto"] == "Ajustado pelo admin."
    assert r.json()["versao"] == 2
    assert r.json()["editadoEm"] is not None


# --------------------------------------------------------------- concorrencia
def test_versao_desatualizada_da_409(client_gestor):
    novo = _criar(client_gestor, "tabela-dre", "Primeira versao.")
    cid = novo.json()["id"]
    assert client_gestor.put(f"/api/comentarios/{cid}",
                             json={"texto": "Segunda.", "versao": 1}).status_code == 200
    # a segunda pessoa ainda tinha a versao 1 em tela
    conflito = client_gestor.put(f"/api/comentarios/{cid}",
                                 json={"texto": "Terceira.", "versao": 1})
    assert conflito.status_code == 409


# -------------------------------------------------------- arquivar e auditoria
def test_arquivar_some_da_timeline_mas_fica_auditavel(client_gestor, client):
    novo = _criar(client_gestor, "grafico-waterfall-dre", "Para arquivar.")
    cid = novo.json()["id"]
    assert client_gestor.post(f"/api/comentarios/{cid}/arquivar").status_code == 200

    p = {"visualId": "grafico-waterfall-dre", **FILTRO_PADRAO}
    assert all(i["id"] != cid for i in client_gestor.get("/api/comentarios", params=p).json()["itens"])
    com_arquivados = client_gestor.get(
        "/api/comentarios", params={**p, "incluirArquivados": True}
    ).json()["itens"]
    assert any(i["id"] == cid and i["status"] == "arquivado" for i in com_arquivados)

    trilha = client.get(f"/api/comentarios/{cid}/auditoria").json()["eventos"]
    assert {e["acao"] for e in trilha} == {"criado", "arquivado"}

    assert client_gestor.post(f"/api/comentarios/{cid}/reativar").status_code == 200


def test_auditoria_e_so_do_admin(client_gestor):
    novo = _criar(client_gestor, "kpi-vendas", "Trilha restrita.")
    cid = novo.json()["id"]
    assert client_gestor.get(f"/api/comentarios/{cid}/auditoria").status_code == 403


def test_auditoria_guarda_texto_anterior(client_gestor, client):
    novo = _criar(client_gestor, "grafico-centro-custo", "Texto original.")
    cid = novo.json()["id"]
    client_gestor.put(f"/api/comentarios/{cid}",
                      json={"texto": "Texto corrigido.", "versao": 1})
    edicao = [e for e in client.get(f"/api/comentarios/{cid}/auditoria").json()["eventos"]
              if e["acao"] == "editado"][0]
    assert edicao["textoAnterior"] == "Texto original."
    assert edicao["textoNovo"] == "Texto corrigido."


# -------------------------------------------------------------------- resumo
def test_resumo_conta_por_visual_e_traz_etag(client_gestor):
    _criar(client_gestor, "grafico-resultado-equipe", "Um.")
    _criar(client_gestor, "grafico-resultado-equipe", "Dois.")
    r = client_gestor.get("/api/comentarios/resumo",
                          params={"pagina": "visao-executiva", **FILTRO_PADRAO})
    assert r.status_code == 200
    item = next(i for i in r.json()["itens"] if i["visualId"] == "grafico-resultado-equipe")
    assert item["total"] == 2
    assert item["ultimoAutor"] == "Ana Gestora"

    etag = r.headers["ETag"]
    repetido = client_gestor.get("/api/comentarios/resumo",
                                 params={"pagina": "visao-executiva", **FILTRO_PADRAO},
                                 headers={"If-None-Match": etag})
    assert repetido.status_code == 304


def test_resumo_de_pagina_invalida_422(client_gestor):
    assert client_gestor.get("/api/comentarios/resumo",
                             params={"pagina": "inexistente"}).status_code == 422


# ----------------------------------------------------------------- paginacao
def test_paginacao_por_cursor(client_gestor):
    for i in range(5):
        _criar(client_gestor, "grafico-departamentos", f"Comentario {i}")
    p = {"visualId": "grafico-departamentos", **FILTRO_PADRAO, "limite": 2}
    pagina1 = client_gestor.get("/api/comentarios", params=p).json()
    assert len(pagina1["itens"]) == 2
    assert pagina1["total"] == 5
    assert pagina1["proximoCursor"]

    pagina2 = client_gestor.get(
        "/api/comentarios", params={**p, "cursor": pagina1["proximoCursor"]}
    ).json()
    assert len(pagina2["itens"]) == 2
    ids1 = {i["id"] for i in pagina1["itens"]}
    assert not (ids1 & {i["id"] for i in pagina2["itens"]})


def test_cursor_invalido_422(client_gestor):
    r = client_gestor.get("/api/comentarios",
                          params={"visualId": "kpi-vendas", **FILTRO_PADRAO,
                                  "cursor": "nao-e-base64-valido!!"})
    assert r.status_code == 422


# ------------------------------------------------------------------ validacao
def test_visual_desconhecido_422(client_gestor):
    r = _criar(client_gestor, "kpi-inventado")
    assert r.status_code == 422


def test_texto_vazio_422(client_gestor):
    assert _criar(client_gestor, "kpi-vendas", "   ").status_code == 422


def test_janela_de_edicao_expirada_410(client_gestor, monkeypatch):
    """Politica opcional (LUTINER_COMENTARIO_JANELA_EDICAO_HORAS): passou, so arquiva."""
    from app import config
    from app.core.comments import db as com_db

    novo = _criar(client_gestor, "kpi-margem", "Comentario antigo.")
    cid = novo.json()["id"]
    con = com_db.conectar()  # envelhece o registro para alem da janela
    try:
        with con:
            con.execute("UPDATE comentarios SET criado_em = '2026-04-01T10:00:00Z'"
                        " WHERE id = ?", (cid,))
    finally:
        con.close()  # no Windows, conexao aberta trava o unlink do banco temporario
    monkeypatch.setattr(config, "COMENTARIO_JANELA_EDICAO_HORAS", 24)

    r = client_gestor.put(f"/api/comentarios/{cid}",
                          json={"texto": "Tarde demais.", "versao": 1})
    assert r.status_code == 410
    # arquivar continua permitido
    assert client_gestor.post(f"/api/comentarios/{cid}/arquivar").status_code == 200


def test_comentario_inexistente_404(client_gestor):
    assert client_gestor.put("/api/comentarios/999999",
                             json={"texto": "x", "versao": 1}).status_code == 404


# --------------------------------------------------------------------- periodo
def test_periodo_agrega_a_ata_do_mes(client_gestor):
    _criar(client_gestor, "tabela-equipes", "Ponto da ata.")
    r = client_gestor.get("/api/comentarios/periodo", params={"ano": 2026, "mes": 4})
    assert r.status_code == 200
    assert any(i["texto"] == "Ponto da ata." for i in r.json()["itens"])
    assert r.json()["total"] >= 1


# ------------------------------------------------- integridade com os usuarios
def test_usuario_com_comentario_nao_pode_ser_excluido(client, client_anon):
    novo = client.post("/api/usuarios", json={
        "usuario": "gestor_temp", "nome": "Gestor Temp",
        "senha": "gestor12345", "papel": "gestor", "cargo": "Controller",
    })
    uid = novo.json()["id"]
    assert novo.json()["podeComentar"] is True
    assert novo.json()["cargo"] == "Controller"

    tok = client_anon.post("/api/auth/login", json={
        "usuario": "gestor_temp", "senha": "gestor12345"}).json()["token"]
    temp = client_anon.post(
        "/api/comentarios",
        params=FILTRO_PADRAO,
        json={"visualId": "kpi-vendas", "texto": "Comentario do temporario."},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert temp.status_code == 201

    r = client.delete(f"/api/usuarios/{uid}")
    assert r.status_code == 409
    assert "desative" in r.json()["detail"]

    # o caminho correto: desativar
    assert client.put(f"/api/usuarios/{uid}", json={"ativo": False}).status_code == 200


def test_gestor_rebaixado_perde_a_escrita(client, client_anon):
    client.post("/api/usuarios", json={
        "usuario": "gestor_rebaixado", "nome": "Gestor R",
        "senha": "gestor12345", "papel": "gestor",
    })
    login = client_anon.post("/api/auth/login", json={
        "usuario": "gestor_rebaixado", "senha": "gestor12345"}).json()
    uid, tok = login["usuario"]["id"], login["token"]
    h = {"Authorization": f"Bearer {tok}"}

    # rebaixado para cliente DEPOIS de o token ser emitido
    r_rebaixa = client.put(f"/api/usuarios/{uid}",
                           json={"papel": "cliente", "clienteSlug": "lutiner"})
    assert r_rebaixa.status_code == 200, r_rebaixa.text
    r = client_anon.post("/api/comentarios", params=FILTRO_PADRAO, headers=h,
                         json={"visualId": "kpi-vendas", "texto": "Ainda posso?"})
    assert r.status_code == 403  # o papel vem do banco, nao do token
