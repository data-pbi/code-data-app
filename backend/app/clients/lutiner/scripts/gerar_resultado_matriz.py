# -*- coding: utf-8 -*-
"""
Gerador do Excel "Resultado Matriz" a partir das planilhas_padrao (star schema)
================================================================================

Recria as abas "Resultado Matriz", "Resultado filial" e "Resultado Grupo" do
relatorio gerencial (linhas 1 a 17 da DRE: Vendas ... Resultado antes IR e
CSLL), usando como fonte SOMENTE os CSVs ja materializados em planilhas_padrao/
pelo etl_planilhas_padrao.py. Nao le nenhuma planilha bruta.

COMO RODA (o "botao"):
    python gerar_resultado_matriz.py
(ou o atalho gerar_resultado_matriz.bat na raiz do pipeline)

O QUE FAZ:
  1) Le fMargem/fVerba/fComissao/fRemuneracaoGestao/fDespesaEquipe/
     fLogisticaRateio/fRateioComercial e calcula as 17 linhas da DRE por
     Equipe (1-7) x Unidade (1=Matriz, 2=Filial). Formulas replicadas 1:1 das
     formulas originais da planilha "Resultado Matriz" (ver mapeamento abaixo).
  2) Copia o arquivo-modelo (planilhas_origem/Resultado {MES}.{ANO} matriz.xlsx)
     SEM tocar nele, e grava a copia em planilhas_geradas/.
  3) Na copia, faz cirurgia XML (zip) SOMENTE nas 3 abas de resultado: troca a
     formula/link externo de cada celula de dado (colunas C,E,G,I,K,M,O =
     Equipe 1..7, linhas 5-21 Matriz/Filial e 5-19 Grupo) por um valor
     numerico estatico. TODO o resto do pacote .xlsx (as outras 52 abas,
     imagens, comentarios, printer settings) fica byte-a-byte identico ao
     modelo - nao usamos openpyxl para resalvar o arquivo inteiro porque ele
     descarta printerSettings/imagens/vmlDrawing em arquivos grandes como este
     (testado). Tambem NAO usamos xml.etree.ElementTree para editar as 3 abas
     nem o workbook.xml: testado e CORROMPE o arquivo, porque ao reserializar
     so preserva o namespace default e os demais (mc, x14, x15, xr...) saem
     com prefixos novos que nao batem mais com a lista declarada em
     mc:Ignorable="x15 xr xr6..." - o Excel recusa o arquivo como corrompido.
     A cirurgia e por substituicao de texto pura (ver patch_sheet_xml), que so
     troca a substring exata de cada celula-alvo.
  4) Forca fullCalcOnLoad=1 no workbook (mesma tecnica de texto puro), para o
     Excel recalcular sozinho as abas dependentes (Equipe 01-07, Total
     equipes, as abas "grp" de evolucao) ao abrir o arquivo - elas ja apontam
     para 'Resultado Matriz'/'Resultado filial' via formula interna, entao
     atualizam em cascata sem precisar editar 52 abas na mao.
  5) Remove o calcChain.xml (+ sua entrada em workbook.xml.rels e em
     [Content_Types].xml). TESTADO E OBRIGATORIO: sem isso o Excel recusa o
     arquivo como corrompido, porque o calcChain lista em ordem as celulas
     com formula, e ~120 delas deixam de ter formula (viram valor estatico) -
     ao contrario do que seria de se esperar, o Excel NAO reconstroi isso
     sozinho, ele rejeita o arquivo de cara. Confirmado isolando cada mudanca
     via automacao COM do Excel antes de fechar o script.

MAPEAMENTO DAS 17 LINHAS (replicado das formulas originais de "Resultado
Matriz", coluna C, confirmado por leitura direta do XML da planilha):
  L1  Vendas menos devolucoes          = SUM(fMargem.VlrVenda)
  L2  CMV a custo medio                = SUM(fMargem.VlrCMVCustoMedio)
  L3  Verbas a receber                 = SUM(fVerba.VlrVerba)  [so Matriz -
      fVerba nao tem IdUnidade na fonte; Filial fica 0, ver ALERTA no final]
  L4  Impostos sobre a venda           = SUM(fMargem.VlrICMS+VlrPIS+VlrCOFINS)
  L5  CMV com verbas e impostos        = L2 - L3 + L4
  L6  Remuneracoes c/ encargos vend.   = SUM(fComissao: VlrComissao +
                                          8,33%*VlrComissao + VlrG9 +
                                          VlrFeriasRescisao + VlrINSS + VlrFGTS)
  L7  Margem                           = L1 - L5 - L6
  L8  Remun. promotores/gestao         = SUM(fRemuneracaoGestao.Valor)
  L9  Despesas diretas das equipes     = SUM(fDespesaEquipe.Valor onde
                                          TipoDespesa=Direta)
  L10 Despesas reembolsaveis           = SUM(fDespesaEquipe.Valor onde
                                          TipoDespesa=Reembolsavel)
  L11 Resultado direto das equipes     = L7 - L8 - L9 - L10
  L12 Provisao de perdas/inadimplencia = 0,25% * L1
  L13 Custo logistica interna          = SUM(fLogisticaRateio.Valor onde
                                          TipoLogistica=Interna)
  L14 Custo logistica externa          = SUM(fLogisticaRateio.Valor onde
                                          TipoLogistica=Externa)
  L15 Resultado direto da operacao     = L11 - L12 - L13 - L14
  L16 Rateio comercial/adm/financeiro  = SUM(fRateioComercial.Valor)
  L17 Resultado antes IR e CSLL        = L15 - L16

FORA DE ESCOPO (nao mexido, preservado como estava no arquivo-modelo):
  - Linhas 18-29+ da DRE (EBITDA detalhado, IR/CSLL, Lucro liquido,
    Consorcios, Depreciacoes, Amortizacoes, Investimentos, Impostos
    parcelados) - confirmado FORA do escopo do modelo estrela pelo cliente
    (ver etl_planilhas_padrao.py, duvidas 13 e 14).
  - As 12 colunas de evolucao mensal (Jan-Dez) das abas "*grp" - so a coluna
    do mes corrente (Abril) e afetada, e so em cascata via formula, pois
    fVerba/planilhas_padrao cobrem apenas o mes de fechamento.
  - Todas as demais 52 abas do arquivo (Comissao, Beneficios, Fl adm/vendas,
    Equipe 01-07, Rateio etc.) - continuam com suas formulas/links originais;
    as que dependem de 'Resultado Matriz'/'Resultado filial' atualizam
    sozinhas ao abrir no Excel (recalculo automatico).

ALERTA CONHECIDO: A Filial nao tem fonte de Verba (L3) em planilhas_padrao
hoje (a planilha original pega de um total de um relatorio de CMV que nao
tem coluna equivalente no modelo estrela atual). Por seguranca, L3 Filial
sai como 0 aqui, o que reduz um pouco a Margem (L7) da Filial em relacao ao
arquivo original. Revisar com o cliente se isso importa antes de usar os
numeros da Filial para decisao.
"""

import os
import re
import csv
import glob
import shutil
import zipfile
import datetime as dt

# ------------------------------------------------------------------ CONFIG ---
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR_PADRAO = os.path.join(BASE, "planilhas_padrao")
DIR_ORIGEM = os.path.join(BASE, "planilhas_origem")
DIR_SAIDA = os.path.join(BASE, "planilhas_geradas")

ANO_REF = 2026
MES_REF = 4
NOME_ARQUIVO = "Resultado %02d.%d matriz.xlsx" % (MES_REF, ANO_REF)
TEMPLATE = os.path.join(DIR_ORIGEM, NOME_ARQUIVO)
SAIDA = os.path.join(DIR_SAIDA, NOME_ARQUIVO)

# coluna da planilha (letra) -> IdEquipe, nas abas Resultado Matriz/filial/Grupo
COL_EQUIPE = {"C": 1, "E": 2, "G": 3, "I": 4, "K": 5, "M": 6, "O": 7}
LINHAS_MATRIZ_FILIAL = range(5, 22)  # linhas 5..21 = L1..L17
LINHAS_GRUPO = range(5, 20)          # linhas 5..19 = L1..L15 (Grupo nao tem L16/L17 por equipe no arquivo-modelo)

ALERTAS = []


def alerta(msg):
    ALERTAS.append(msg)
    print("  [alerta] " + msg)


# --------------------------------------------------------------- LEITURA -----
def ler_padrao(nome):
    """Le um CSV de planilhas_padrao/ (UTF-8-SIG, ';', decimal ',') como lista
    de dicts com valores numericos ja convertidos."""
    caminho = os.path.join(DIR_PADRAO, nome)
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, delimiter=";")
        linhas = []
        for row in r:
            conv = {}
            for k, v in row.items():
                if v is None or v == "":
                    conv[k] = None
                    continue
                try:
                    conv[k] = float(v.replace(".", "").replace(",", "."))
                except ValueError:
                    conv[k] = v
            linhas.append(conv)
    return linhas


def soma(linhas, col, filtros=None):
    """Soma col em linhas que satisfazem filtros (dict campo->valor)."""
    filtros = filtros or {}
    total = 0.0
    for ln in linhas:
        if all(ln.get(k) == v for k, v in filtros.items()):
            total += ln.get(col) or 0.0
    return total


# ---------------------------------------------------------- CALCULO DA DRE ---
def calcular_dre():
    """Devolve dict[(id_equipe, id_unidade)] -> dict[linha 1..17] -> valor."""
    f_margem = ler_padrao("fMargem.csv")
    f_verba = ler_padrao("fVerba.csv")
    f_comissao = ler_padrao("fComissao.csv")
    f_remun = ler_padrao("fRemuneracaoGestao.csv")
    f_desp_eq = ler_padrao("fDespesaEquipe.csv")
    f_log = ler_padrao("fLogisticaRateio.csv")
    f_rateio = ler_padrao("fRateioComercial.csv")

    dre = {}
    for id_equipe in range(1, 8):
        for id_unidade in (1, 2):
            chave = (id_equipe, id_unidade)
            filtro = {"IdEquipe": float(id_equipe), "IdUnidade": float(id_unidade)}

            l1 = soma(f_margem, "VlrVenda", filtro)
            l2 = soma(f_margem, "VlrCMVCustoMedio", filtro)
            if id_unidade == 1:
                l3 = soma(f_verba, "VlrVerba", {"IdEquipe": float(id_equipe)})
            else:
                l3 = 0.0  # ver ALERTA no cabecalho do modulo
            l4 = (soma(f_margem, "VlrICMS", filtro)
                  + soma(f_margem, "VlrPIS", filtro)
                  + soma(f_margem, "VlrCOFINS", filtro))
            l5 = l2 - l3 + l4

            comissao_rows = [r for r in f_comissao
                              if r.get("IdEquipe") == float(id_equipe)
                              and r.get("IdUnidade") == float(id_unidade)]
            vlr_comissao = sum(r.get("VlrComissao") or 0.0 for r in comissao_rows)
            l6 = (vlr_comissao + 0.0833 * vlr_comissao
                  + sum(r.get("VlrG9") or 0.0 for r in comissao_rows)
                  + sum(r.get("VlrFeriasRescisao") or 0.0 for r in comissao_rows)
                  + sum(r.get("VlrINSS") or 0.0 for r in comissao_rows)
                  + sum(r.get("VlrFGTS") or 0.0 for r in comissao_rows))
            l7 = l1 - l5 - l6

            l8 = soma(f_remun, "Valor", filtro)
            l9 = soma(f_desp_eq, "Valor", dict(filtro, TipoDespesa="Direta"))
            l10 = soma(f_desp_eq, "Valor", dict(filtro, TipoDespesa="Reembolsável"))
            l11 = l7 - l8 - l9 - l10

            l12 = 0.0025 * l1
            l13 = soma(f_log, "Valor", dict(filtro, TipoLogistica="Interna"))
            l14 = soma(f_log, "Valor", dict(filtro, TipoLogistica="Externa"))
            l15 = l11 - l12 - l13 - l14

            l16 = soma(f_rateio, "Valor", filtro)
            l17 = l15 - l16

            dre[chave] = {1: l1, 2: l2, 3: l3, 4: l4, 5: l5, 6: l6, 7: l7,
                          8: l8, 9: l9, 10: l10, 11: l11, 12: l12, 13: l13,
                          14: l14, 15: l15, 16: l16, 17: l17}
    return dre


# ----------------------------------------------------------- CIRURGIA XML ----
# IMPORTANTE: NAO usamos xml.etree.ElementTree aqui. Testamos e ele CORROMPE
# o arquivo: ao reserializar, so registra o namespace default, e os demais
# (mc, x14, x15, xr...) saem com prefixos novos (ns0, ns1...) que nao batem
# mais com a lista de prefixos declarada em mc:Ignorable="x15 xr xr6..." no
# proprio XML - o Excel rejeita isso como arquivo corrompido. A cirurgia abaixo
# e feita por substituicao de texto pura: so a substring exata de cada
# <c r="REF">...</c> alvo e trocada; todo o resto do XML (namespaces,
# mc:Ignorable, extensoes x14/x15 etc.) fica byte-a-byte intacto.
def _cell_addr(col, row):
    return "%s%d" % (col, row)


_CELL_RE_CACHE = {}


def _cell_regex(ref):
    if ref not in _CELL_RE_CACHE:
        # casa tanto '<c r="C5" s="235">...</c>' quanto a forma self-closing
        # '<c r="C5" s="235"/>'. Nao ha aninhamento de <c> dentro de <c>, e
        # cada r="REF" e unico dentro da worksheet, entao e seguro.
        _CELL_RE_CACHE[ref] = re.compile(
            r'<c r="%s"((?:(?!/>|>).)*)(?:/>|>((?:(?!<c[ /]).)*?)</c>)'
            % re.escape(ref))
    return _CELL_RE_CACHE[ref]


def patch_sheet_xml(xml_bytes, valores_por_col, linhas):
    """valores_por_col: {col_letra: {linha_dre(1..17 ou 1..15): valor}}.
    linhas: range de linhas da PLANILHA (5..21 ou 5..19), na mesma ordem das
    17 (ou 15) linhas da DRE (linha_dre = linha_planilha - 4)."""
    texto = xml_bytes.decode("utf-8")

    for col, mapa_linha in valores_por_col.items():
        for linha_planilha in linhas:
            linha_dre = linha_planilha - 4
            if linha_dre not in mapa_linha:
                continue
            ref = _cell_addr(col, linha_planilha)
            m = _cell_regex(ref).search(texto)
            if m is None:
                continue  # celula nao existe no modelo (ex.: linha em branco) - preserva como esta
            valor = mapa_linha[linha_dre]
            attrs = m.group(1)
            attrs = re.sub(r'\s+t="[^"]*"', "", attrs)  # remove tipo (str/s) - agora e numero
            novo_valor = repr(round(valor, 6))
            nova_celula = '<c r="%s"%s><v>%s</v></c>' % (ref, attrs, novo_valor)
            texto = texto[:m.start()] + nova_celula + texto[m.end():]

    return texto.encode("utf-8")


def montar_valores_por_col(dre, id_unidade, linhas_incluidas):
    """Monta {col_letra: {linha_dre: valor}} para uma unidade (1=Matriz,
    2=Filial) usando o mapa COL_EQUIPE. Se id_unidade for None, soma
    Matriz+Filial (Grupo)."""
    out = {}
    for col, id_equipe in COL_EQUIPE.items():
        if id_unidade is None:
            m = dre[(id_equipe, 1)]
            f = dre[(id_equipe, 2)]
            out[col] = {ln: m[ln] + f[ln] for ln in linhas_incluidas}
        else:
            out[col] = {ln: dre[(id_equipe, id_unidade)][ln] for ln in linhas_incluidas}
    return out


def forcar_recalculo(workbook_xml_bytes):
    """Adiciona fullCalcOnLoad="1" ao <calcPr>, via troca de texto pura."""
    texto = workbook_xml_bytes.decode("utf-8")
    m = re.search(r"<calcPr\b([^/]*)/>", texto)
    if m is None:
        return workbook_xml_bytes  # nao achou calcPr - deixa como esta
    attrs = m.group(1)
    if "fullCalcOnLoad" in attrs:
        return workbook_xml_bytes  # ja tem
    novo = "<calcPr%s fullCalcOnLoad=\"1\"/>" % attrs
    texto = texto[:m.start()] + novo + texto[m.end():]
    return texto.encode("utf-8")


def remover_calc_chain(rels_bytes, content_types_bytes):
    """TESTADO E NECESSARIO: sem isso o Excel recusa o arquivo como
    corrompido. O calcChain.xml lista, em ordem, todas as celulas com formula
    e a ordem de recalculo; quando ~120 celulas (as que patch_sheet_xml troca
    por valor estatico) somem da lista de formulas mas o calcChain ainda as
    referencia, o Excel NAO reconstroi silenciosamente como seria de se
    esperar - ele rejeita o arquivo de cara. Confirmado isolando cada mudanca
    (calcPr sozinho abre bem; celulas sozinhas sem tirar o calcChain
    corrompem; celulas + remocao do calcChain abre bem)."""
    rels_novo = re.sub(
        r'<Relationship[^>]*Target="calcChain\.xml"[^>]*/>', "",
        rels_bytes.decode("utf-8")).encode("utf-8")
    ct_novo = re.sub(
        r'<Override[^>]*PartName="/xl/calcChain\.xml"[^>]*/>', "",
        content_types_bytes.decode("utf-8")).encode("utf-8")
    return rels_novo, ct_novo


def gerar():
    if not os.path.exists(TEMPLATE):
        raise SystemExit("Modelo nao encontrado: %s" % TEMPLATE)
    os.makedirs(DIR_SAIDA, exist_ok=True)

    print("== Calculando DRE (linhas 1-17) a partir de planilhas_padrao ==")
    dre = calcular_dre()

    valores = {
        "xl/worksheets/sheet14.xml": montar_valores_por_col(dre, 1, range(1, 18)),   # Resultado Matriz
        "xl/worksheets/sheet15.xml": montar_valores_por_col(dre, 2, range(1, 18)),   # Resultado filial
        "xl/worksheets/sheet16.xml": montar_valores_por_col(dre, None, range(1, 16)),  # Resultado Grupo (L1-L15)
    }
    linhas_por_sheet = {
        "xl/worksheets/sheet14.xml": LINHAS_MATRIZ_FILIAL,
        "xl/worksheets/sheet15.xml": LINHAS_MATRIZ_FILIAL,
        "xl/worksheets/sheet16.xml": LINHAS_GRUPO,
    }

    print("== Copiando modelo e aplicando cirurgia XML (so 3 abas tocadas) ==")
    with zipfile.ZipFile(TEMPLATE, "r") as zin:
        names = set(zin.namelist())
        rels_novo = ct_novo = None
        if "xl/calcChain.xml" in names:
            rels_novo, ct_novo = remover_calc_chain(
                zin.read("xl/_rels/workbook.xml.rels"),
                zin.read("[Content_Types].xml"))
        with zipfile.ZipFile(SAIDA, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "xl/calcChain.xml":
                    continue  # ver remover_calc_chain() - necessario, testado
                data = zin.read(item.filename)
                if item.filename in valores:
                    data = patch_sheet_xml(data, valores[item.filename],
                                            linhas_por_sheet[item.filename])
                elif item.filename == "xl/workbook.xml":
                    data = forcar_recalculo(data)
                elif item.filename == "xl/_rels/workbook.xml.rels" and rels_novo:
                    data = rels_novo
                elif item.filename == "[Content_Types].xml" and ct_novo:
                    data = ct_novo
                zout.writestr(item, data)

    print("Gerado: %s" % SAIDA)
    return dre


# ============================================================== VALIDACAO ---
# Mesmos totais ja validados pelo etl_planilhas_padrao.py (INVARIANTES_DRE),
# usados aqui so como conferencia cruzada das linhas de alta confianca.
CONFERENCIA = [
    (8, "L8  Rem.Promotores/Gestao", 619066.21, 64497.99),
    (9, "L9  Despesas Diretas", 113613.70, 3772.92),
    (10, "L10 Despesas Reembolsaveis", 929265.83, 0.00),
    (13, "L13 Logistica Interna", 709986.10, 116942.66),
    (14, "L14 Logistica Externa", 1004425.48, 224392.84),
    (16, "L16 Rateio Comercial/Adm/Fin", 1447116.14, 294149.52),
]


def conferir(dre):
    print("\n== CONFERENCIA (linhas ja validadas pelo etl_planilhas_padrao.py) ==")
    print("  %-32s %14s %14s %14s %14s" %
          ("Linha", "Matriz(calc)", "Matriz(esp)", "Filial(calc)", "Filial(esp)"))
    for ln, rot, esp_m, esp_f in CONFERENCIA:
        m = sum(dre[(eq, 1)][ln] for eq in range(1, 8))
        f = sum(dre[(eq, 2)][ln] for eq in range(1, 8))
        ok = abs(m - esp_m) < 0.01 and abs(f - esp_f) < 0.01
        print("  %-32s %14.2f %14.2f %14.2f %14.2f  [%s]" %
              (rot, m, esp_m, f, esp_f, "ok" if ok else "DIVERGE"))
        if not ok:
            alerta("%s: Matriz calc=%.2f esp=%.2f | Filial calc=%.2f esp=%.2f"
                   % (rot, m, esp_m, f, esp_f))

    print("\n  Linhas 1-7, 11, 12, 15, 17 (derivadas/nao validadas por invariante"
          " externo - conferir com o cliente antes de usar para decisao):")
    for ln in (1, 5, 7, 11, 12, 15, 17):
        m = sum(dre[(eq, 1)][ln] for eq in range(1, 8))
        f = sum(dre[(eq, 2)][ln] for eq in range(1, 8))
        print("    L%-3d Matriz=%14.2f  Filial=%14.2f" % (ln, m, f))

    if ALERTAS:
        print("\n  %d alerta(s) acima." % len(ALERTAS))
    else:
        print("\n  Sem divergencias nas linhas de alta confianca (8,9,10,13,14,16).")


if __name__ == "__main__":
    dre = gerar()
    conferir(dre)
    print("\nConcluido.")
