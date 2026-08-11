# -*- coding: utf-8 -*-
"""
ETL — Planilhas Padrão (Star Schema) — Cliente Lutiner (Distribuidora)
=====================================================================

Este script lê os arquivos brutos em `planilhas_origem/` (mais os arquivos
CURADOS do usuário em DIR_CURADOS) e materializa cada tabela do MODELO ESTRELA
como um CSV em `planilhas_padrao/`, prontos para importação no Power BI Desktop.

Formato de saída (padrão pt-BR para Power BI):
  - Codificação  : UTF-8-SIG (BOM, para o Excel/PBI reconhecerem acentos)
  - Separador    : ';'
  - Decimal      : ','

Escopo: fechamento de ABRIL/2026 (único período disponível). As abas de
evolução/histórico e as linhas 22-36 do DRE estão FORA do escopo (confirmado
pelo cliente nas dúvidas 13 e 14).

--------------------------------------------------------------------------
MODELO (11 fatos + 8 dimensões) — resumo de grãos:
  fMargem            Equipe x Departamento x Unidade x Mês   (linhas 1,2,4)
  fVerba             Equipe x Departamento x Mês             (linha 3)
  fComissao          Equipe x Unidade x Mês                  (linha 6)
  fBeneficio         Benefício x CentroCusto x Unidade x Mês (apoio)
  fDespesa           Conta x CentroCusto x Unidade x Mês     (apoio/estrutural)
  fFinanceiro        Entidade x Unidade x Data               (apoio)
  fImpostoPago       Entidade x Conta x Data                 (apoio)
  fRemuneracaoGestao Equipe x Unidade x Cargo x Componente x Mês   (linha 8)
  fDespesaEquipe     Equipe x Unidade x Conta x TipoDespesa x Mês  (linhas 9,10)
  fLogisticaRateio   Equipe x Unidade x TipoLogistica x Componente (linhas 13,14)
  fRateioComercial   Equipe x Unidade x Componente x Mês           (linha 16)

  Dimensões: dCalendario, dEquipe, dUnidade, dDepartamento,
             dEntidadeJuridica, dCentroCusto, dBeneficio, dConta.

REDESENHO 2026-07-03 (coesão do modelo): a antiga fato "catch-all" fDRELinha
(colunas genéricas Ordem/Componente, valores semi-agregados por linha do DRE)
e a fato fFolhaPromotor foram RETIRADAS. As 6 linhas de apoio do DRE
(8,9,10,13,14,16) passaram a ser materializadas em 4 fatos TEMÁTICAS coesas com
o resto do modelo (acima). A dimensão de linha genérica dLinhaDRE também foi
retirada — cada fato temática é auto-explicativa (a linha do DRE fica implícita
na fato e nos discriminadores naturais TipoDespesa/TipoLogistica). Detalhes e
justificativa em `artefatos/03_modelo_estrela.md`.
--------------------------------------------------------------------------
ESTE SCRIPT É O ATIVO DE ATUALIZAÇÃO FUTURA DO CLIENTE.
Para reprocessar outro mês:
  1) Substitua os arquivos em planilhas_origem/ mantendo o mesmo layout;
  2) Gere/atualize os arquivos curados em DIR_CURADOS (linhas 8,9,10,13,14,16
     da Matriz) mantendo o mesmo layout de colunas;
  3) Ajuste as constantes MES_REF / ANO_REF / DIA_INICIO / DIA_FIM abaixo;
  4) Rode:  python artefatos/scripts/etl_planilhas_padrao.py
Cada função de extração está comentada com a origem (arquivo/aba/coluna).
--------------------------------------------------------------------------
"""

import os
import re
import csv
import glob
import calendar
import datetime as dt
from collections import OrderedDict

import openpyxl

# ------------------------------------------------------------------ CONFIG ---
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR_ORIGEM = os.path.join(BASE, "planilhas_origem")
DIR_SAIDA = os.path.join(BASE, "planilhas_padrao")
# Arquivos curados/validados pelo usuario (fonte MATRIZ das linhas 8,9,10,13,14,16
# do DRE, ja no grao por Equipe). Ficam FORA de planilhas_origem/, em
# planilhas_curadas/, mas dentro do proprio pipeline. A FILIAL dessas linhas nao
# tem arquivo curado -> vem decifrada da aba 'Resultado' do HUB
# 'Resultado 04.2026 filial.xlsx'.
DIR_CURADOS = os.path.join(BASE, "planilhas_curadas")

ANO_REF = 2026
MES_REF = 4
DIA_INICIO = dt.date(ANO_REF, MES_REF, 1)
DIA_FIM = dt.date(ANO_REF, MES_REF, calendar.monthrange(ANO_REF, MES_REF)[1])
# Data de referência das FATOS MENSAIS (grão mês): 1º dia do mês de fechamento.
DATA_MENSAL = DIA_INICIO.strftime("%Y-%m-%d")

# Mapa Empresa/marca -> IdEquipe (chave natural das equipes de venda)
EQUIPE_POR_NOME = {
    "lutiner": 1, "lanandele": 2, "mirandele": 3, "neduda": 4,
    "neluse": 5, "sadile": 6, "canal flex": 7, "canal-flex": 7,
}
NOME_EQUIPE = {
    1: "Lutiner", 2: "Lanandele", 3: "Mirandele", 4: "Neduda",
    5: "Neluse", 6: "Sadile", 7: "Canal Flex",
}

# Conta especial (plano de contas gerencial) para o rateio de despesa
# compartilhada da Equipe 10 nas linhas 9/10 (aparece com ContaCod 0 na fonte).
CONTA_RATEIO_EQ10 = "0"
# Conta sentinela para linhas da FILIAL sem detalhe de conta na fonte (limitacao
# real: a aba 'Resultado' do HUB filial so da o total por equipe, sem plano de
# contas). Membro "N/A" padrao Kimball, mantem a FK sempre valida (sem nulos).
CONTA_SEM_DETALHE = "SEM_DETALHE"

# Alertas de validação acumulados (impressos ao final)
ALERTAS = []


def alerta(msg):
    ALERTAS.append(msg)


# --------------------------------------------------------------- UTILIDADES ---
def num(v):
    """Converte valor de célula em float; devolve None se não for número."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str):
        s = v.strip().replace(".", "").replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return None
    return None


def txt(v, default=""):
    """Normaliza uma célula de texto (strip). Trata mojibake/celulas vazias
    (ex.: caracteres de substituicao '�' vindos de cabecalhos em branco)
    devolvendo o default informado."""
    if not isinstance(v, str):
        return default
    s = v.strip()
    # remove caracteres de substituicao / controle isolados
    limpo = s.replace("�", "").strip()
    return limpo if limpo else default


def fmt(v):
    """Formata valor para CSV pt-BR (decimal vírgula). None -> vazio."""
    if v is None:
        return ""
    if isinstance(v, float):
        # inteiros exatos sem casas; demais com vírgula
        if v == int(v):
            return str(int(v))
        return ("%.6f" % v).rstrip("0").rstrip(".").replace(".", ",")
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y-%m-%d")
    return str(v)


def escrever_csv(nome, cabecalho, linhas):
    """Grava um CSV UTF-8-SIG, sep=';', decimal=',' e reporta a contagem."""
    caminho = os.path.join(DIR_SAIDA, nome)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        for ln in linhas:
            w.writerow([fmt(v) for v in ln])
    print("  [ok] %-28s %5d linhas" % (nome, len(linhas)))
    return len(linhas)


def carregar(arquivo, aba=None):
    """Abre workbook em planilhas_origem/ com valores em cache (data_only)."""
    wb = openpyxl.load_workbook(
        os.path.join(DIR_ORIGEM, arquivo), data_only=True, read_only=True
    )
    ws = wb[aba] if aba else wb[wb.sheetnames[0]]
    return wb, ws


def carregar_curado(arquivo):
    """Abre um arquivo CURADO (DIR_CURADOS), devolve (wb, ws, mapa_colunas).
    Mapa_colunas = {nome_cabecalho_da_linha_1: indice_de_coluna}. Devolve
    (None, None, None) se o arquivo nao existir (registra alerta)."""
    caminho = os.path.join(DIR_CURADOS, arquivo)
    if not os.path.exists(caminho):
        alerta("arquivo curado ausente: %s" % caminho)
        return None, None, None
    wb = openpyxl.load_workbook(caminho, data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    col = {}
    for c in range(1, ws.max_column + 1):
        h = ws.cell(1, c).value
        if isinstance(h, str):
            col[h.strip()] = c
    return wb, ws, col


# ============================================================================
# DIMENSÕES
# ============================================================================
def dim_calendario():
    """dCalendario — obrigatória. Um dia por linha cobrindo o mês de fechamento
    (grão diário; as fatos mensais apontam para o 1º dia do mês)."""
    meses = ["", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
             "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
    linhas = []
    d = DIA_INICIO
    while d <= DIA_FIM:
        trimestre = (d.month - 1) // 3 + 1
        linhas.append([
            d.strftime("%Y-%m-%d"),          # DtCompleta (chave)
            d.year,                           # Ano
            d.month,                          # Mes
            meses[d.month],                   # NomeMes
            "%04d-%02d" % (d.year, d.month),  # AnoMes (AAAA-MM)
            "T%d" % trimestre,                # Trimestre
        ])
        d += dt.timedelta(days=1)
    return escrever_csv("dCalendario.csv",
                        ["DtCompleta", "Ano", "Mes", "NomeMes", "AnoMes", "Trimestre"],
                        linhas)


def dim_equipe():
    """dEquipe — as 7 equipes de venda (marcas/BUs). Canal Flex (7) só na Matriz.
    Sadile (6) e Canal Flex (7) são equipes distintas (dúvida 7)."""
    linhas = []
    for i in range(1, 8):
        canal = "Canal Flex" if i == 7 else "Convencional"
        linhas.append([i, NOME_EQUIPE[i], canal])
    return escrever_csv("dEquipe.csv", ["IdEquipe", "NomeEquipe", "Canal"], linhas)


def dim_unidade():
    """dUnidade — Matriz vs Filial (Juazeiro). O 'Total/Grupo' das planilhas é
    a soma das duas e vira medida DAX, não linha aqui."""
    linhas = [[1, "Matriz"], [2, "Filial"]]
    return escrever_csv("dUnidade.csv", ["IdUnidade", "NomeUnidade"], linhas)


def dim_entidade_juridica():
    """dEntidadeJuridica — razões sociais usadas em Impostos e Juros (dúvida 8).
    Dimensão separada, não redundante com Equipe."""
    linhas = [
        [1, "SADILE"], [2, "LUREPRE"], [3, "CLAUDIROSE"],
        [4, "Lutiner"], [5, "Lanandele"],
    ]
    return escrever_csv("dEntidadeJuridica.csv",
                        ["IdEntidade", "NomeEntidade"], linhas)


def dim_centro_custo():
    """dCentroCusto — centros de custo da matriz de Despesas.
    'Equipe 10' = bucket compartilhado de Gestores/Promotores (dúvida 20),
    NÃO é equipe de venda real. 'Desp. Ree.' = despesas reembolsáveis."""
    membros = [
        (1, "Diretoria"), (2, "Adm"), (3, "Log. Int."), (4, "Log. Ext."),
        (5, "Comercial"), (6, "Equipe 1"), (7, "Equipe 2"), (8, "Equipe 3"),
        (9, "Equipe 4"), (10, "Equipe 5"), (11, "Equipe 6"), (12, "Equipe 7"),
        (13, "Equipe 10 (Compartilhados)"), (14, "Desp. Ree."), (15, "Desp. Rat."),
    ]
    return escrever_csv("dCentroCusto.csv",
                        ["IdCentroCusto", "NomeCentroCusto"],
                        [[i, n] for i, n in membros])


def dim_beneficio():
    """dBeneficio — tipos de benefício. Extraída dinamicamente dos arquivos
    de Benefícios (matriz + filial)."""
    nomes = OrderedDict()
    for arq in ["Benefícios.xlsx", "Benefícios filial.xlsx"]:
        wb, ws = carregar(arq)
        for r in range(5, ws.max_row + 1):
            b = ws.cell(r, 2).value  # coluna B = nome do benefício
            if isinstance(b, str) and b.strip() and \
               b.strip().upper() not in ("CENTRO DE CUSTO", "CUSTO EMPRESA MENSAL", "BENEFÍCIO"):
                nomes[b.strip()] = True
        wb.close()
    linhas = [[i + 1, nome] for i, nome in enumerate(nomes.keys())]
    return escrever_csv("dBeneficio.csv", ["IdBeneficio", "NomeBeneficio"], linhas)


# dDepartamento e dConta são preenchidas como efeito colateral das fatos que as
# consomem, então usamos coletores globais.
DEPARTAMENTOS = OrderedDict()  # codigo(int) -> nome canônico (primeiro visto)
CONTAS = OrderedDict()         # codigo -> descrição


def registra_departamento(cod, nome):
    try:
        cod = int(cod)
    except (TypeError, ValueError):
        return None
    if cod not in DEPARTAMENTOS and isinstance(nome, str) and nome.strip():
        DEPARTAMENTOS[cod] = nome.strip()
    return cod


def registra_conta(cod, nome):
    """Registra (uma vez) uma conta no coletor global CONTAS. Aceita codigo
    numerico ou string; devolve o codigo normalizado como string."""
    if cod is None:
        return None
    if isinstance(cod, (int, float)) and not isinstance(cod, bool):
        ck = str(int(cod))
    else:
        ck = str(cod).strip()
    if not ck:
        return None
    if ck not in CONTAS:
        CONTAS[ck] = nome.strip() if isinstance(nome, str) and nome.strip() else ck
    return ck


# centros de custo -> IdCentroCusto (mesma ordem/nomes de dim_centro_custo)
CC_NOME_PARA_ID = {
    "Diretoria": 1, "Adm": 2, "Log. Int.": 3, "Log. Ext.": 4, "Comercial": 5,
    "Equipe 1": 6, "Equipe 2": 7, "Equipe 3": 8, "Equipe 4": 9, "Equipe 5": 10,
    "Equipe 6": 11, "Equipe 7": 12, "Equipe 10": 13, "Desp. Ree.": 14,
    "Desp. Rat.": 15,
}


# ============================================================================
# FATOS — processos "maduros" (grão transacional por dimensões reais)
# ============================================================================
def fato_margem():
    """fMargem - grao: Equipe x Departamento x Unidade x Mes.
    Fonte: arquivos 'CMV Venda {Empresa} Abril 2026[ (filial)].xlsx', aba 'Report'.

    CORRECAO POS-VALIDACAO DAX (ver 03_modelo_estrela.md): o arquivo SEM sufixo
    NAO e a Matriz - e o TOTAL consolidado (Grupo = Matriz + Filial). Portanto:
        Filial  = arquivo '(filial)'  (dado direto)
        Matriz  = arquivo sem sufixo (Total) MENOS arquivo '(filial)'  (derivado)
        Total   = Matriz + Filial (medida DAX; nao gera IdUnidade proprio)
    Assim IdUnidade=1 (Matriz) e IdUnidade=2 (Filial) sao aditivos e nao se
    sobrepoem. Canal Flex (equipe 7) so existe no Total (sem filial) -> e Matriz.
    Todas as colunas gravadas sao ADITIVAS; %S/V, verba, comissao e MARGEM -> DAX."""
    COLS = [(5, "VlrVenda"), (7, "VlrCMVCustoMedio"), (10, "VlrCMVBonificacao"),
            (11, "VlrLucroCustoMedio"), (15, "VlrCustoUltimaEntrada"),
            (21, "VlrICMS"), (22, "VlrPIS"), (24, "VlrCOFINS")]
    colidx = [c for c, _ in COLS]

    def ler_report(arq):
        """Le a aba Report num dict {codigo_depto: {col: valor}} (sem TOTAL)."""
        wb, ws = carregar(arq, "Report")
        d = {}
        for r in range(7, ws.max_row + 1):
            cod = ws.cell(r, 1).value
            nome = ws.cell(r, 2).value
            if isinstance(nome, str) and "TOTAL" in nome.upper():
                break
            ci = registra_departamento(cod, nome)
            if ci is None:
                continue
            d[ci] = {c: (num(ws.cell(r, c).value) or 0.0) for c in colidx}
        wb.close()
        return d

    por_equipe = {}
    padrao = os.path.join(DIR_ORIGEM, "CMV Venda *Abril 2026*.xlsx")
    for caminho in sorted(glob.glob(padrao)):
        arq = os.path.basename(caminho)
        low = arq.lower()
        id_equipe = None
        for chave, ide in EQUIPE_POR_NOME.items():
            if chave in low:
                id_equipe = ide
                break
        if id_equipe is None:
            alerta("fMargem: nao identifiquei a equipe do arquivo '%s' (ignorado)." % arq)
            continue
        tipo = "filial" if "(filial)" in low else "total"
        por_equipe.setdefault(id_equipe, {})[tipo] = arq

    linhas = []
    for id_equipe in sorted(por_equipe):
        arqs = por_equipe[id_equipe]
        total = ler_report(arqs["total"]) if "total" in arqs else {}
        filial = ler_report(arqs["filial"]) if "filial" in arqs else {}
        # MATRIZ (IdUnidade=1) = Total - Filial, por departamento e por coluna.
        for cod, tvals in total.items():
            fvals = filial.get(cod, {})
            saida = [tvals.get(c, 0.0) - fvals.get(c, 0.0) for c in colidx]
            linhas.append([id_equipe, cod, 1, DATA_MENSAL] + saida)
        # FILIAL (IdUnidade=2) = dado direto do arquivo '(filial)'
        for cod, fvals in filial.items():
            if cod not in total:
                alerta("fMargem: depto %d vendido na Filial mas ausente no Total "
                       "(equipe %d) - verifique a origem." % (cod, id_equipe))
            linhas.append([id_equipe, cod, 2, DATA_MENSAL] + [fvals.get(c, 0.0) for c in colidx])

    return escrever_csv(
        "fMargem.csv",
        ["IdEquipe", "IdDepartamento", "IdUnidade", "DtReferencia"] + [n for _, n in COLS],
        linhas)


def fato_verba():
    """fVerba — grão: Equipe x Departamento x Mês.
    Fonte: 'Verbas.xlsx', aba '04-2026'. A aba tem 6 blocos (um por equipe 1-6;
    Canal Flex não tem verba), cada bloco com cabeçalho 'EQUIPE N - NOME',
    colunas [código | nome | valor] e uma linha 'TOTAL' que encerra o bloco."""
    linhas = []
    wb, ws = carregar("Verbas.xlsx", "04-2026")
    re_eq = re.compile(r"EQUIPE\s+(\d+)", re.IGNORECASE)
    cabecalhos = []
    for r in range(1, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str):
                m = re_eq.search(v)
                if m:
                    cabecalhos.append((r, c, int(m.group(1))))
    for (r0, c0, id_equipe) in cabecalhos:
        if c0 <= 3:
            col_cod, col_nome, col_val = 1, 2, 3
        else:
            col_cod, col_nome, col_val = 4, 5, 6
        r = r0 + 1
        while r <= ws.max_row:
            nome = ws.cell(r, col_nome).value
            cod = ws.cell(r, col_cod).value
            if isinstance(nome, str) and "TOTAL" in nome.upper():
                break
            if cod is None and (nome is None or not str(nome).strip()):
                break
            cod_int = registra_departamento(cod, nome)
            val = num(ws.cell(r, col_val).value)
            if cod_int is not None and val is not None:
                linhas.append([id_equipe, cod_int, DATA_MENSAL, val])
            r += 1
    wb.close()
    return escrever_csv("fVerba.csv",
                        ["IdEquipe", "IdDepartamento", "DtReferencia", "VlrVerba"],
                        linhas)


def _le_encargos_vendedor():
    """Le os encargos de vendedores da aba 'Comissao' dos HUB (matriz e filial).
    Layout fixo: linhas 5..11 = Equipe 1..7; colunas H=Remuneracoes G9,
    I=Ferias e rescisoes (G1), J=INSS, K=FGTS."""
    enc = {}
    fontes = [("Resultado 04.2026 matriz.xlsx", 1),
              ("Resultado 04.2026 filial.xlsx", 2)]
    for arq, id_unidade in fontes:
        wb, ws = carregar(arq, "Comissão")
        for r in range(5, 12):
            id_equipe = r - 4
            rot = ws.cell(r, 2).value
            if not isinstance(rot, str) or "equipe" not in rot.lower():
                continue
            enc[(id_equipe, id_unidade)] = (
                num(ws.cell(r, 8).value),    # G9 (H)
                num(ws.cell(r, 9).value),    # Ferias/rescisoes (I)
                num(ws.cell(r, 10).value),   # INSS (J)
                num(ws.cell(r, 11).value),   # FGTS (K)
            )
        wb.close()
    return enc


def fato_comissao():
    """fComissao - grao: Equipe x Unidade x Mes.
    Comissao/base/CMV vem de 'Comissoes e Base de Calculo.xlsx' (aba 'Planilha1').
    Os ENCARGOS de vendedores (linha 6 do DRE) vem da aba 'Comissao' dos HUB:
      Linha 6 DRE = Comissao + Provisao 13o(8,33% x Comissao) + G9 + Ferias
                    + INSS + FGTS.  A Provisao 13o e medida DAX."""
    encargos = _le_encargos_vendedor()
    linhas = []
    wb, ws = carregar("Comissões e Base de Cálculo.xlsx", "Planilha1")
    for r in range(5, ws.max_row + 1):
        rot = ws.cell(r, 2).value  # B = Equipe
        if not isinstance(rot, str) or not rot.strip():
            continue
        rot_l = rot.strip().lower()
        if rot_l.startswith("total") or "comissionad" in rot_l:
            continue
        id_unidade = 2 if "juazeiro" in rot_l else 1
        base_nome = rot_l.replace("- juazeiro", "").strip()
        id_equipe = EQUIPE_POR_NOME.get(base_nome)
        if id_equipe is None:
            for chave, ide in EQUIPE_POR_NOME.items():
                if base_nome.startswith(chave):
                    id_equipe = ide
                    break
        if id_equipe is None:
            alerta("fComissao: equipe nao reconhecida no rotulo '%s'." % rot)
            continue
        g9, ferias, inss, fgts = encargos.get((id_equipe, id_unidade),
                                              (None, None, None, None))
        linhas.append([
            id_equipe, id_unidade, DATA_MENSAL,
            num(ws.cell(r, 3).value),  # VlrBaseComissao (C)
            num(ws.cell(r, 4).value),  # VlrComissao (D)
            num(ws.cell(r, 6).value),  # VlrCMV (F)
            g9, ferias, inss, fgts,
        ])
    wb.close()
    return escrever_csv("fComissao.csv",
                        ["IdEquipe", "IdUnidade", "DtReferencia",
                         "VlrBaseComissao", "VlrComissao", "VlrCMV",
                         "VlrG9", "VlrFeriasRescisao", "VlrINSS", "VlrFGTS"],
                        linhas)


def fato_beneficio():
    """fBeneficio — grao: Beneficio x Centro de custo x Unidade x Mes.
    Fonte: 'Beneficios.xlsx' (Matriz) e 'Beneficios filial.xlsx' (Filial).
    Liga-se a dCentroCusto (nao a dEquipe) para capturar tambem os buckets
    Equipe 10 e estruturais."""
    id_ben = {}
    with open(os.path.join(DIR_SAIDA, "dBeneficio.csv"), encoding="utf-8-sig") as f:
        for row in csv.reader(f, delimiter=";"):
            if row and row[0] != "IdBeneficio":
                id_ben[row[1]] = int(row[0])

    re_eq = re.compile(r"EQUIPE\s+(\d+)", re.IGNORECASE)

    def header_para_cc(nome):
        if not isinstance(nome, str):
            return None
        u = nome.strip()
        m = re_eq.search(u)
        if m:
            return CC_NOME_PARA_ID.get("Equipe %s" % int(m.group(1)))
        ul = u.lower()
        if ul.startswith("adm"):
            return CC_NOME_PARA_ID["Adm"]
        if "log. int" in ul or "log int" in ul:
            return CC_NOME_PARA_ID["Log. Int."]
        if "log. ext" in ul or "log ext" in ul:
            return CC_NOME_PARA_ID["Log. Ext."]
        if ul.startswith("comercial"):
            return CC_NOME_PARA_ID["Comercial"]
        if ul.startswith("diretoria"):
            return CC_NOME_PARA_ID["Diretoria"]
        return None

    coletado = []
    for arq, id_unidade in [("Beneficios.xlsx", 1), ("Beneficios filial.xlsx", 2)]:
        real = arq.replace("Beneficios", "Benefícios")
        wb, ws = carregar(real)
        col_cc = {}
        for c in range(4, ws.max_column + 1):
            nome = ws.cell(3, c).value
            if isinstance(nome, str) and nome.strip().upper() == "TOTAL":
                continue
            idc = header_para_cc(nome)
            if idc:
                col_cc[c] = idc
        r = 5
        atual = None
        while r <= ws.max_row:
            bnome = ws.cell(r, 2).value
            rotulo = ws.cell(r, 3).value
            if isinstance(bnome, str) and bnome.strip():
                if bnome.strip().upper() != "CUSTO EMPRESA MENSAL" and bnome.strip() in id_ben:
                    atual = bnome.strip()
            if atual and isinstance(rotulo, str):
                idx = {"valor pago": 0, "valor descontado": 1,
                       "custo empresa": 2}.get(rotulo.strip().lower())
                if idx is not None:
                    for c, idc in col_cc.items():
                        val = num(ws.cell(r, c).value)
                        if val is not None:
                            coletado.append((atual, idc, id_unidade, idx, val))
            r += 1
        wb.close()

    agreg = OrderedDict()
    for (bnome, idc, uni, idx, val) in coletado:
        chave = (bnome, idc, uni)
        if chave not in agreg:
            agreg[chave] = [None, None, None]
        agreg[chave][idx] = (agreg[chave][idx] or 0) + val
    saida = []
    for (bnome, idc, uni), (pago, desc, custo) in agreg.items():
        saida.append([id_ben[bnome], idc, uni, DATA_MENSAL, pago, desc, custo])
    return escrever_csv("fBeneficio.csv",
                        ["IdBeneficio", "IdCentroCusto", "IdUnidade", "DtReferencia",
                         "VlrPago", "VlrDescontado", "VlrCustoEmpresa"],
                        saida)


def fato_despesa():
    """fDespesa — grão: Conta contábil x Centro de custo x Unidade x Mês.
    Fonte: 'Despesas 04.2026.xlsx' (Matriz) e 'Despesas 04.2026 filial.xlsx'
    (Filial), aba 'Despesas' (matriz cruzada). Faz UNPIVOT dos centros de custo;
    grava só células != 0. Alimenta o coletor global CONTAS (dConta)."""
    linhas = []
    for arq, id_unidade in [("Despesas 04.2026.xlsx", 1),
                            ("Despesas 04.2026 filial.xlsx", 2)]:
        wb, ws = carregar(arq, "Despesas")
        col_cc = {}
        for c in range(4, ws.max_column + 1):
            nome = ws.cell(3, c).value
            if isinstance(nome, str):
                idc = CC_NOME_PARA_ID.get(nome.strip())
                if idc:
                    col_cc[c] = idc
        for r in range(4, ws.max_row + 1):
            cod = ws.cell(r, 2).value
            desc = ws.cell(r, 3).value
            if cod is None:
                continue
            cod_s = str(cod).strip()
            if not re.match(r"^\d", cod_s):
                continue
            registra_conta(cod_s, desc)
            for c, idc in col_cc.items():
                val = num(ws.cell(r, c).value)
                if val:
                    linhas.append([cod_s, idc, id_unidade, DATA_MENSAL, val])
        wb.close()
    return escrever_csv("fDespesa.csv",
                        ["IdConta", "IdCentroCusto", "IdUnidade",
                         "DtReferencia", "VlrDespesa"],
                        linhas)


def fato_financeiro():
    """fFinanceiro — grão: Entidade x Unidade x Data.
    Fonte: 'Juros {matriz|filial} {lutiner|lanandele}.xlsx', aba 'Report'."""
    linhas = []
    for caminho in sorted(glob.glob(os.path.join(DIR_ORIGEM, "Juros *.xlsx"))):
        arq = os.path.basename(caminho)
        low = arq.lower()
        id_unidade = 2 if "filial" in low else 1
        id_ent = 4 if "lutiner" in low else (5 if "lanandele" in low else None)
        if id_ent is None:
            alerta("fFinanceiro: entidade não reconhecida em '%s'." % arq)
            continue
        wb, ws = carregar(arq, "Report")
        for r in range(1, ws.max_row + 1):
            a = ws.cell(r, 1).value
            if not isinstance(a, (dt.date, dt.datetime)):
                continue
            data = a.date() if isinstance(a, dt.datetime) else a
            if not (DIA_INICIO <= data <= DIA_FIM):
                alerta("fFinanceiro: data %s fora de abril/2026 em '%s'." % (data, arq))
                continue
            linhas.append([
                id_ent, id_unidade, data.strftime("%Y-%m-%d"),
                num(ws.cell(r, 4).value),  # QtdTitulos (D)
                num(ws.cell(r, 6).value),  # VlrTitulo (F)
                num(ws.cell(r, 9).value),  # VlrDescFin (I)
            ])
        wb.close()
    return escrever_csv("fFinanceiro.csv",
                        ["IdEntidade", "IdUnidade", "DtReferencia",
                         "QtdTitulos", "VlrTitulo", "VlrDescFin"],
                        linhas)


def fato_imposto_pago():
    """fImpostoPago — grão: Entidade x Conta imposto x Lançamento (data).
    Fonte: 'Impostos {SADILE|LUREPRE|CLAUDIROSE}.xlsx', aba 'Report'."""
    linhas = []
    ent = {"SADILE": 1, "LUREPRE": 2, "CLAUDIROSE": 3}
    for nome_ent, id_ent in ent.items():
        arq = "Impostos %s.xlsx" % nome_ent
        wb, ws = carregar(arq, "Report")
        conta_cod = conta_nome = None
        for r in range(1, ws.max_row + 1):
            a = ws.cell(r, 1).value
            if isinstance(a, str) and a.strip().upper() == "CONTA:":
                conta_cod = ws.cell(r, 2).value
                conta_nome = ws.cell(r, 4).value
                registra_conta(conta_cod, conta_nome)
                continue
            valor = num(ws.cell(r, 18).value)
            if isinstance(a, (int, float)) and not isinstance(a, bool) and valor is not None:
                p = ws.cell(r, 16).value
                if isinstance(p, dt.datetime):
                    p = p.date()
                if isinstance(p, dt.date):
                    if not (DIA_INICIO <= p <= DIA_FIM):
                        alerta("fImpostoPago: Dt.Pgto %s fora de abril em '%s'." % (p, arq))
                    data = p.strftime("%Y-%m-%d")
                else:
                    data = DATA_MENSAL
                ck = str(int(conta_cod)) if isinstance(conta_cod, (int, float)) else str(conta_cod)
                linhas.append([id_ent, ck, data, valor])
        wb.close()
    return escrever_csv("fImpostoPago.csv",
                        ["IdEntidade", "IdConta", "DtReferencia", "VlrPago"],
                        linhas)


# ============================================================================
# FATOS TEMÁTICAS DAS LINHAS DE APOIO DO DRE (8, 9, 10, 13, 14, 16)
# ----------------------------------------------------------------------------
# Substituem a antiga fato "catch-all" fDRELinha. Cada linha do DRE agora vive
# numa fato coesa, com dimensões reais (dEquipe/dUnidade/dCalendario/dConta) e,
# quando cabe, discriminadores/descritores DEGENERADOS (colunas de texto de
# baixa cardinalidade intrínsecas ao próprio processo — padrão Kimball).
#
# FONTES:
#   MATRIZ (IdUnidade=1): arquivos CURADOS/validados pelo usuário em DIR_CURADOS,
#       que já trazem o valor final por Equipe (com o detalhe por Cargo/
#       Componente/Conta de cada linha). Correções já embutidas e validadas na
#       aba 'Conferência' de cada arquivo: L14 exclui a Equipe 7 (Canal Flex),
#       não a Equipe 1; L16 aplica taxa única a TODAS as equipes; "Taxa Trale
#       Master" (=Trademaster) compõe a L16, não a L9.
#   FILIAL (IdUnidade=2): aba 'Resultado' do HUB 'Resultado 04.2026 filial.xlsx'
#       (DRE gerencial final por equipe da Filial). Essa fonte só fornece o TOTAL
#       por equipe de cada linha — NÃO há detalhe por Cargo/Componente/Conta na
#       Filial. LIMITAÇÃO REAL DA FONTE (não inventamos detalhe): as linhas da
#       Filial entram com 1 linha por Equipe e descritor "Total da linha
#       (Filial)" / conta sentinela. Isso NÃO afeta o DRE — as medidas somam por
#       fato/discriminador, e Matriz+Filial=Grupo continua exato, sem dupla
#       contagem. Validação em 6 caminhos independentes: ver 03_modelo_estrela.md.
# ============================================================================

# HUB filial aba 'Resultado' (DRE final por equipe): ordem do DRE -> linha da aba.
FILIAL_DRE_ROW = {8: 12, 9: 13, 10: 14, 13: 17, 14: 18, 16: 20}
# Colunas por equipe (C,E,G,I,K,M = Equipe 1..6). A Filial nao tem Equipe 7.
FILIAL_COL_EQUIPE = {3: 1, 5: 2, 7: 3, 9: 4, 11: 5, 13: 6}
DESCR_FILIAL = "Total da linha (Filial)"  # descritor degenerado das linhas Filial

_FILIAL_CACHE = None


def filial_dre_por_equipe():
    """Le UMA vez a aba 'Resultado' do HUB filial e devolve
    dict[ordem] -> lista de (id_equipe, valor) com valor != 0. Os valores sao
    os TOTAIS FINAIS por equipe da Filial (sem detalhe de componente/conta)."""
    global _FILIAL_CACHE
    if _FILIAL_CACHE is not None:
        return _FILIAL_CACHE
    wb, ws = carregar("Resultado 04.2026 filial.xlsx", "Resultado")
    out = {o: [] for o in FILIAL_DRE_ROW}
    for ordem, row in FILIAL_DRE_ROW.items():
        for col, id_eq in FILIAL_COL_EQUIPE.items():
            val = num(ws.cell(row, col).value)
            if val:  # ignora vazio/zero (ex.: L10 Filial e 0 em todas as equipes)
                out[ordem].append((id_eq, val))
    wb.close()
    _FILIAL_CACHE = out
    return out


def _iter_curado(arquivo, ordens_aceitas=None):
    """Iterador sobre as linhas de um arquivo curado. Devolve, por linha valida,
    um dict com as chaves de cabecalho -> valor + id_equipe resolvido. Filtra por
    'ordens_aceitas' (set de Ordem) quando informado."""
    wb, ws, col = carregar_curado(arquivo)
    if ws is None:
        return
    for r in range(2, ws.max_row + 1):
        grupo = ws.cell(r, col["Grupo"]).value if "Grupo" in col else None
        valor = num(ws.cell(r, col["Valor"]).value) if "Valor" in col else None
        if not isinstance(grupo, str) or valor is None:
            continue
        id_eq = EQUIPE_POR_NOME.get(grupo.strip().lower())
        if id_eq is None:
            alerta("%s: equipe nao reconhecida '%s'." % (arquivo, grupo))
            continue
        ordem = ws.cell(r, col["Ordem"]).value if "Ordem" in col else None
        if ordens_aceitas is not None and ordem not in ordens_aceitas:
            if ordem is not None:
                continue
        reg = {"IdEquipe": id_eq, "Valor": valor, "Ordem": ordem}
        for nome, c in col.items():
            reg.setdefault(nome, ws.cell(r, c).value)
        yield reg
    wb.close()


def fato_remuneracao_gestao():
    """fRemuneracaoGestao - LINHA 8 do DRE (Remuneracao Promotores e Gestao).
    Grao: 1 linha por Equipe x Unidade x Bloco x Cargo x Componente x Mes (Matriz);
          1 linha por Equipe x Unidade x Mes (Filial - sem detalhe na fonte).

    SUBSTITUI a fato fFolhaPromotor (RETIRADA) e a parte L8 da antiga fDRELinha.
    Por que retirar fFolhaPromotor: seu total (Matriz R$ 617.001,21) NAO e a
    linha 8 do DRE (R$ 619.066,21) - falta o rateio da 'Equipe 10 (Compartilhados)'
    e o beneficio Combustivel, que os arquivos curados ja distribuem por equipe.
    Manter duas fatos para a mesma linha com totais diferentes seria a
    inconsistencia que este redesenho elimina. O detalhe por Cargo (Gestores de
    Vendas / Promotores) permanece disponivel aqui (coluna degenerada Cargo).

    Fonte Matriz: 'Linha8_Rem_Promotores_Gestao_04_2026.xlsx' (Bloco/Cargo/Componente).
    Fonte Filial: aba 'Resultado' do HUB filial (row 12), total por equipe."""
    linhas = []
    # MATRIZ (detalhe por Cargo/Componente)
    for reg in _iter_curado("Linha8_Rem_Promotores_Gestao_04_2026.xlsx"):
        bloco = txt(reg.get("Bloco"), "(nao informado)")
        cargo = txt(reg.get("Cargo"))
        # cargo so faz sentido nos blocos de folha; nos rateios/beneficios fica N/A
        if cargo not in ("Gestores de Vendas", "Promotores"):
            cargo = "(nao aplicavel)"
        comp = txt(reg.get("Componente"), "(nao informado)")
        linhas.append([reg["IdEquipe"], 1, DATA_MENSAL, bloco, cargo, comp, reg["Valor"]])
    # FILIAL (sem detalhe -> 1 linha por equipe)
    for id_eq, val in filial_dre_por_equipe()[8]:
        linhas.append([id_eq, 2, DATA_MENSAL, DESCR_FILIAL, "(nao aplicavel)",
                       DESCR_FILIAL, val])
    return escrever_csv("fRemuneracaoGestao.csv",
                        ["IdEquipe", "IdUnidade", "DtReferencia",
                         "Bloco", "Cargo", "Componente", "Valor"],
                        linhas)


def fato_despesa_equipe():
    """fDespesaEquipe - LINHAS 9 e 10 do DRE (Despesas Diretas / Reembolsaveis
    das equipes). Grao: 1 linha por Equipe x Unidade x Conta x TipoDespesa x Mes.

    Reaproveita a dimensao real dConta (mesmo padrao maduro de fDespesa) em vez
    de texto solto - o arquivo curado traz ContaCod + Conta por linha. O
    discriminador TipoDespesa (degenerado) separa a linha 9 ('Direta') da 10
    ('Reembolsavel'), evitando uma coluna 'Ordem'/numero-de-linha generica.

    Contas especiais registradas em dConta:
      '0'          -> 'Rateio Equipe 10 (despesa compartilhada)' (bloco de rateio
                       da Matriz, sem codigo contabil proprio na fonte);
      'SEM_DETALHE'-> conta sentinela das linhas da FILIAL, que NAO tem detalhe de
                       conta na fonte (limitacao real; membro N/A padrao Kimball).

    Fonte Matriz: 'Linhas9e10_Despesas_Equipes_04_2026.xlsx' (Ordem 9/10, ContaCod,
                  Conta). Agregado por Equipe x Conta x TipoDespesa (soma dos
                  itens G1/G9 da fonte -> grao analitico do modelo; totais intactos).
    Fonte Filial: aba 'Resultado' do HUB filial (row 13 = L9; row 14 = L10, que e 0)."""
    TIPO_POR_ORDEM = {9: "Direta", 10: "Reembolsável"}
    registra_conta(CONTA_RATEIO_EQ10, "Rateio Equipe 10 (despesa compartilhada)")
    registra_conta(CONTA_SEM_DETALHE, "Sem detalhe (total por equipe - Filial)")

    # MATRIZ: agrega por (Equipe, Conta, Tipo)
    agreg = OrderedDict()
    for reg in _iter_curado("Linhas9e10_Despesas_Equipes_04_2026.xlsx", {9, 10}):
        tipo = TIPO_POR_ORDEM.get(reg["Ordem"])
        if tipo is None:
            alerta("fDespesaEquipe: ordem inesperada %r (ignorada)." % reg["Ordem"])
            continue
        conta_cod = reg.get("ContaCod")
        conta_nome = reg.get("Conta")
        if conta_cod in (None, 0, "0", "") or (isinstance(conta_cod, str) and not conta_cod.strip()):
            ck = registra_conta(CONTA_RATEIO_EQ10, "Rateio Equipe 10 (despesa compartilhada)")
        else:
            ck = registra_conta(conta_cod, conta_nome)
        chave = (reg["IdEquipe"], 1, ck, tipo)
        agreg[chave] = agreg.get(chave, 0.0) + reg["Valor"]

    # FILIAL: L9 (Direta) tem valor por equipe sem conta -> conta sentinela.
    #         L10 (Reembolsavel) e 0 na Filial -> nenhuma linha (esperado).
    for id_eq, val in filial_dre_por_equipe()[9]:
        chave = (id_eq, 2, CONTA_SEM_DETALHE, "Direta")
        agreg[chave] = agreg.get(chave, 0.0) + val

    linhas = [[e, u, c, t, DATA_MENSAL, v] for (e, u, c, t), v in agreg.items()]
    return escrever_csv("fDespesaEquipe.csv",
                        ["IdEquipe", "IdUnidade", "IdConta", "TipoDespesa",
                         "DtReferencia", "Valor"],
                        linhas)


def fato_logistica_rateio():
    """fLogisticaRateio - LINHAS 13 e 14 do DRE (Custo Logistica Interna/Externa).
    Grao: 1 linha por Equipe x Unidade x TipoLogistica x Componente x Mes.

    TipoLogistica (degenerado) separa a linha 13 ('Interna') da 14 ('Externa').
    Componente (degenerado, 3 valores: Remuneracao/Beneficios/Despesa) descreve a
    composicao de cada custo - descritor de baixa cardinalidade intrinseco a esta
    fato (degenerate dimension, nao texto solto de catch-all).

    Fonte Matriz: 'Linhas13e14_Logistica_04_2026.xlsx' (Ordem 13/14, Componente).
    Fonte Filial: aba 'Resultado' do HUB filial (row 17 = L13; row 18 = L14).
      A Filial nao tem quebra por Componente -> Componente = 'Total da linha (Filial)'.
      A L14 Filial ja exclui a Equipe 7 (Canal Flex nao existe na Filial)."""
    TIPO_POR_ORDEM = {13: "Interna", 14: "Externa"}
    linhas = []
    for reg in _iter_curado("Linhas13e14_Logistica_04_2026.xlsx", {13, 14}):
        tipo = TIPO_POR_ORDEM.get(reg["Ordem"])
        if tipo is None:
            alerta("fLogisticaRateio: ordem inesperada %r (ignorada)." % reg["Ordem"])
            continue
        comp = txt(reg.get("Componente"), "(nao informado)")
        linhas.append([reg["IdEquipe"], 1, tipo, comp, DATA_MENSAL, reg["Valor"]])
    for ordem, tipo in TIPO_POR_ORDEM.items():
        for id_eq, val in filial_dre_por_equipe()[ordem]:
            linhas.append([id_eq, 2, tipo, DESCR_FILIAL, DATA_MENSAL, val])
    return escrever_csv("fLogisticaRateio.csv",
                        ["IdEquipe", "IdUnidade", "TipoLogistica", "Componente",
                         "DtReferencia", "Valor"],
                        linhas)


def fato_rateio_comercial():
    """fRateioComercial - LINHA 16 do DRE (Rateio Comercial, Adm e Financeiro).
    Grao: 1 linha por Equipe x Unidade x Componente x Mes (1:1 com a linha 16,
    logo dispensa discriminador de tipo).

    Componente (degenerado, 4 valores: Despesas comerciais e reembolsaveis /
    Despesas administracao geral / Receitas e despesas financeiras / Taxa Trale
    Master) descreve o numerador do rateio. Sem exclusao de equipe (taxa unica
    aplicada a venda de cada equipe, inclusive Canal Flex).

    Fonte Matriz: 'Linha16_Rateio_Comercial_04_2026.xlsx' (Ordem 16, Componente).
    Fonte Filial: aba 'Resultado' do HUB filial (row 20) - total por equipe."""
    linhas = []
    for reg in _iter_curado("Linha16_Rateio_Comercial_04_2026.xlsx", {16}):
        comp = txt(reg.get("Componente"), "(nao informado)")
        linhas.append([reg["IdEquipe"], 1, comp, DATA_MENSAL, reg["Valor"]])
    for id_eq, val in filial_dre_por_equipe()[16]:
        linhas.append([id_eq, 2, DESCR_FILIAL, DATA_MENSAL, val])
    return escrever_csv("fRateioComercial.csv",
                        ["IdEquipe", "IdUnidade", "Componente",
                         "DtReferencia", "Valor"],
                        linhas)


# ------------------------- dimensões dependentes de coletores globais --------
def dim_departamento():
    """dDepartamento — chave natural = CÓDIGO (dúvida 5). Nomes podem repetir
    entre códigos; guardamos o primeiro nome visto como rótulo de exibição."""
    linhas = [[cod, DEPARTAMENTOS[cod]] for cod in sorted(DEPARTAMENTOS)]
    return escrever_csv("dDepartamento.csv",
                        ["IdDepartamento", "NomeDepartamento"], linhas)


def dim_conta():
    """dConta — plano de contas gerenciais (Despesas + Impostos + linhas 9/10 do
    DRE, incluindo a conta de rateio '0' e a sentinela 'SEM_DETALHE' da Filial)."""
    linhas = [[cod, CONTAS[cod]] for cod in CONTAS]
    return escrever_csv("dConta.csv", ["IdConta", "DescricaoConta"], linhas)


# ============================================================================
# VALIDAÇÃO
# ============================================================================
def ler_csv(nome):
    if not nome.endswith(".csv"):
        nome = nome + ".csv"
    with open(os.path.join(DIR_SAIDA, nome), encoding="utf-8-sig") as f:
        rows = list(csv.reader(f, delimiter=";"))
    return rows[0], rows[1:]


def _f2(s):
    return float(s.replace(".", "").replace(",", ".")) if s else 0.0


def orfaos(fato, col_fk, dim, col_pk):
    """Lista chaves da fato ausentes na dimensão."""
    hd, dl = ler_csv(dim)
    idx_pk = hd.index(col_pk)
    chaves = set(r[idx_pk] for r in dl)
    hf, fl = ler_csv(fato)
    idx_fk = hf.index(col_fk)
    return sorted(set(r[idx_fk] for r in fl if r[idx_fk] not in chaves))


def soma_por_unidade(fato, col_tipo=None, valor_tipo=None, col_valor="Valor"):
    """Soma a coluna de valor de um CSV por IdUnidade (opcionalmente filtrando
    por um discriminador de tipo). Devolve {IdUnidade: soma}."""
    h, l = ler_csv(fato)
    iu, iv = h.index("IdUnidade"), h.index(col_valor)
    it = h.index(col_tipo) if col_tipo else None
    out = {}
    for r in l:
        if it is not None and r[it] != valor_tipo:
            continue
        out[int(r[iu])] = out.get(int(r[iu]), 0.0) + _f2(r[iv])
    return out


# Invariantes de negocio das 6 linhas de apoio do DRE (totais confirmados pelo
# usuario/coordenador). Matriz = arquivos curados (aba 'Conferencia'); Filial =
# HUB 'Resultado 04.2026 filial.xlsx'. Estes numeros NAO podem regredir.
INVARIANTES_DRE = [
    # (rotulo, csv_fato, col_tipo, valor_tipo, esperado_matriz, esperado_filial)
    ("L8  Rem.Promotores/Gestao", "fRemuneracaoGestao", None, None, 619066.21, 64497.99),
    ("L9  Despesas Diretas",      "fDespesaEquipe", "TipoDespesa", "Direta", 113613.70, 3772.92),
    ("L10 Despesas Reembolsaveis","fDespesaEquipe", "TipoDespesa", "Reembolsável", 929265.83, 0.00),
    ("L13 Logistica Interna",     "fLogisticaRateio", "TipoLogistica", "Interna", 709986.10, 116942.66),
    ("L14 Logistica Externa",     "fLogisticaRateio", "TipoLogistica", "Externa", 1004425.48, 224392.84),
    ("L16 Rateio Comercial/Adm/Fin","fRateioComercial", None, None, 1447116.14, 294149.52),
]

# Ancoras por equipe (Equipe 1 / Lutiner, Matriz) confirmadas pelo coordenador.
ANCORAS_EQUIPE1_MATRIZ = [
    ("L14 Logistica Externa (Eq1 Matriz)", "fLogisticaRateio", "TipoLogistica", "Externa", 123035.99),
    ("L16 Rateio Comercial   (Eq1 Matriz)", "fRateioComercial", None, None, 175744.36),
]


def conferir_dre():
    """Confere as 4 fatos temáticas contra os totais-fonte confirmados, por
    Unidade (Matriz e Filial) e nas âncoras por equipe. Adiciona alerta se
    qualquer valor divergir mais de 1 centavo."""
    print("  Conferencia das linhas de apoio do DRE (fatos temáticas):")
    print("    %-30s %14s %14s %14s %14s" %
          ("Linha", "Matriz(CSV)", "Matriz(esp)", "Filial(CSV)", "Filial(esp)"))
    for rot, fato, ct, vt, esp_m, esp_f in INVARIANTES_DRE:
        s = soma_por_unidade(fato, ct, vt)
        m, fi = s.get(1, 0.0), s.get(2, 0.0)
        ok = abs(m - esp_m) < 0.01 and abs(fi - esp_f) < 0.01
        if not ok:
            alerta("%s: Matriz CSV=%.2f esp=%.2f | Filial CSV=%.2f esp=%.2f"
                   % (rot, m, esp_m, fi, esp_f))
        print("    %-30s %14.2f %14.2f %14.2f %14.2f  [%s]" %
              (rot, m, esp_m, fi, esp_f, "ok" if ok else "DIVERGE"))

    # ancoras por equipe (Equipe 1, Matriz)
    for rot, fato, ct, vt, esp in ANCORAS_EQUIPE1_MATRIZ:
        h, l = ler_csv(fato)
        ie, iu, iv = h.index("IdEquipe"), h.index("IdUnidade"), h.index("Valor")
        it = h.index(ct) if ct else None
        v = sum(_f2(r[iv]) for r in l
                if r[ie] == "1" and r[iu] == "1" and (it is None or r[it] == vt))
        ok = abs(v - esp) < 0.01
        if not ok:
            alerta("%s: CSV=%.2f esp=%.2f" % (rot, v, esp))
        print("    %-30s CSV=%12.2f  esp=%12.2f  [%s]" %
              (rot, v, esp, "ok" if ok else "DIVERGE"))

    # autovalidacao AO VIVO da Filial contra o HUB (garante que os numeros da
    # Filial vieram mesmo da fonte, nao de um valor fixo no codigo)
    wb, ws = carregar("Resultado 04.2026 filial.xlsx", "Resultado")
    print("  Filial ao vivo (HUB 'Resultado', coluna Q=17=total da linha):")
    for rot, fato, ct, vt, esp_m, esp_f in INVARIANTES_DRE:
        ordem = int(re.search(r"L(\d+)", rot).group(1))
        fonte = num(ws.cell(FILIAL_DRE_ROW[ordem], 17).value) or 0.0
        s = soma_por_unidade(fato, ct, vt)
        csvv = s.get(2, 0.0)
        # L9/L10 dividem a mesma linha-fonte agregada? Nao: L9 e L10 sao linhas
        # distintas do HUB (rows 13 e 14), entao a comparacao direta vale.
        ok = abs(csvv - fonte) < 0.01
        if not ok:
            alerta("Filial %s: CSV=%.2f != HUB=%.2f" % (rot, csvv, fonte))
        print("    %-30s CSV=%12.2f  HUB=%12.2f  [%s]" %
              (rot, csvv, fonte, "ok" if ok else "DIVERGE"))
    wb.close()


def validar():
    print("\n== VALIDAÇÃO ==")
    checagens = [
        ("fMargem", "IdDepartamento", "dDepartamento", "IdDepartamento"),
        ("fMargem", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fMargem", "IdUnidade", "dUnidade", "IdUnidade"),
        ("fVerba", "IdDepartamento", "dDepartamento", "IdDepartamento"),
        ("fVerba", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fComissao", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fBeneficio", "IdBeneficio", "dBeneficio", "IdBeneficio"),
        ("fBeneficio", "IdCentroCusto", "dCentroCusto", "IdCentroCusto"),
        ("fDespesa", "IdConta", "dConta", "IdConta"),
        ("fDespesa", "IdCentroCusto", "dCentroCusto", "IdCentroCusto"),
        ("fFinanceiro", "IdEntidade", "dEntidadeJuridica", "IdEntidade"),
        ("fImpostoPago", "IdEntidade", "dEntidadeJuridica", "IdEntidade"),
        ("fImpostoPago", "IdConta", "dConta", "IdConta"),
        # fatos temáticas do DRE
        ("fRemuneracaoGestao", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fRemuneracaoGestao", "IdUnidade", "dUnidade", "IdUnidade"),
        ("fDespesaEquipe", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fDespesaEquipe", "IdUnidade", "dUnidade", "IdUnidade"),
        ("fDespesaEquipe", "IdConta", "dConta", "IdConta"),
        ("fLogisticaRateio", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fLogisticaRateio", "IdUnidade", "dUnidade", "IdUnidade"),
        ("fRateioComercial", "IdEquipe", "dEquipe", "IdEquipe"),
        ("fRateioComercial", "IdUnidade", "dUnidade", "IdUnidade"),
    ]
    for fato, fk, dim, pk in checagens:
        faltam = orfaos(fato, fk, dim, pk)
        if faltam:
            alerta("ÓRFÃOS %s.%s ausentes em %s: %s" %
                   (fato, fk, dim, ", ".join(faltam[:20])))
    # datas fora do período (fatos com data real)
    for fato in ["fFinanceiro", "fImpostoPago"]:
        h, l = ler_csv(fato)
        idx = h.index("DtReferencia")
        for r in l:
            try:
                d = dt.datetime.strptime(r[idx], "%Y-%m-%d").date()
                if not (DIA_INICIO <= d <= DIA_FIM):
                    alerta("%s: data fora do período -> %s" % (fato, r[idx]))
            except ValueError:
                pass

    conferir_dre()

    if ALERTAS:
        print("  %d alerta(s):" % len(ALERTAS))
        for a in ALERTAS:
            print("   - " + a)
    else:
        print("  Sem alertas: nenhuma chave órfã, nenhuma data fora do período, "
              "todos os totais do DRE batem com a fonte.")


# ============================================================================
def main():
    os.makedirs(DIR_SAIDA, exist_ok=True)
    # AUTO-LIMPEZA: remove todos os CSVs antigos (todos sao regenerados). Isso
    # elimina automaticamente tabelas obsoletas do redesenho (fDRELinha.csv,
    # dLinhaDRE.csv, fFolhaPromotor.csv) - basta nao serem mais escritas.
    for antigo in glob.glob(os.path.join(DIR_SAIDA, "*.csv")):
        os.remove(antigo)

    print("== DIMENSÕES (parte 1) ==")
    dim_calendario()
    dim_equipe()
    dim_unidade()
    dim_entidade_juridica()
    dim_centro_custo()
    dim_beneficio()

    print("== FATOS (processos maduros) ==")
    fato_margem()
    fato_verba()
    fato_comissao()
    fato_beneficio()
    fato_despesa()
    fato_financeiro()
    fato_imposto_pago()

    print("== FATOS TEMÁTICAS DO DRE (linhas 8,9,10,13,14,16) ==")
    fato_remuneracao_gestao()
    fato_despesa_equipe()
    fato_logistica_rateio()
    fato_rateio_comercial()

    print("== DIMENSÕES (parte 2 - derivadas dos fatos) ==")
    dim_departamento()
    dim_conta()

    validar()
    print("\nConcluído. CSVs em: %s" % DIR_SAIDA)


if __name__ == "__main__":
    main()
