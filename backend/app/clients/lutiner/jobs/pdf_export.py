"""Exporta o Excel de resultado em PDF.

Via preferida: automação COM do Excel (fidelidade total das 3 abas de
Resultado, com fórmulas recalculadas). Fallback: PDF próprio em reportlab com
a DRE (17 linhas × Matriz/Filial/Grupo) da camada semântica — nesse caso a
linha 3 usa o rateio do Power BI, não o 100%-Matriz do Excel.
"""
from pathlib import Path

from app.core.data.filters import Filtro
from app.core.data.loader import DataStore


def exportar(xlsx: Path, pdf: Path, store: DataStore) -> str:
    """Gera o PDF e retorna um rótulo da via usada."""
    try:
        _via_com(xlsx, pdf)
        return "excel-com"
    except Exception as exc:  # sem Excel instalado, COM ocupado, etc.
        _via_reportlab(pdf, store)
        return f"reportlab (COM indisponível: {exc})"


def _via_com(xlsx: Path, pdf: Path) -> None:
    import pythoncom
    from win32com.client import DispatchEx

    pythoncom.CoInitialize()
    excel = None
    wb = None
    try:
        excel = DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        wb = excel.Workbooks.Open(str(xlsx), UpdateLinks=0, ReadOnly=True)
        nomes = [ws.Name for ws in wb.Worksheets
                 if ws.Name.lower().startswith("resultado")]
        if not nomes:
            raise RuntimeError("nenhuma aba 'Resultado*' encontrada no Excel")
        wb.Worksheets(nomes).Select()
        wb.ActiveSheet.ExportAsFixedFormat(0, str(pdf))  # 0 = xlTypePDF
    finally:
        if wb is not None:
            wb.Close(False)
        if excel is not None:
            excel.Quit()
        wb = None
        excel = None
        pythoncom.CoUninitialize()


def _fmt_brl(v: float) -> str:
    s = f"{v:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return f"R$ {s}"


def _via_reportlab(pdf: Path, store: DataStore) -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet

    from app.clients.lutiner.semantic.dre import dre_completa
    from app.clients.lutiner.semantic.measures import grao_dre

    g = grao_dre(store)
    ultimo = g[["Ano", "Mes"]].drop_duplicates().sort_values(["Ano", "Mes"]).iloc[-1]
    ano, mes = int(ultimo["Ano"]), int(ultimo["Mes"])
    dados = dre_completa(store, Filtro(ano=ano, mes=mes))

    corpo = [["#", "Linha", "Matriz", "Filial", "Grupo", "% s/ Vendas"]]
    for linha in dados["linhas"]:
        v = linha["valores"]
        pct = linha["pctVendasGrupo"]
        corpo.append([
            str(linha["num"]), linha["nome"],
            _fmt_brl(v["matriz"]), _fmt_brl(v["filial"]), _fmt_brl(v["grupo"]),
            f"{pct * 100:.1f}%".replace(".", ",") if pct is not None else "—",
        ])

    doc = SimpleDocTemplate(str(pdf), pagesize=landscape(A4),
                            leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm)
    estilos = getSampleStyleSheet()
    titulo = Paragraph(
        f"<b>DRE Gerencial — Grupo Lutiner — {mes:02d}/{ano}</b>", estilos["Title"])
    nota = Paragraph(
        "Gerado pelo dashboard (fallback sem Excel). Linha 3 com rateio "
        "Matriz/Filial por departamento (regra do Power BI).", estilos["Normal"])

    tabela = Table(corpo, colWidths=[10 * mm, 92 * mm, 40 * mm, 40 * mm, 40 * mm, 25 * mm],
                   repeatRows=1)
    subtotais = [i for i, l in enumerate(dados["linhas"], start=1) if l["tipo"] == "subtotal"]
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F6B63")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E4E4E7")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F6")]),
    ]
    for i in subtotais:
        estilo += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#DDEBF7")),
                   ("FONTNAME", (0, i), (-1, i), "Helvetica-Bold")]
    tabela.setStyle(TableStyle(estilo))
    doc.build([titulo, Spacer(1, 4 * mm), tabela, Spacer(1, 4 * mm), nota])
