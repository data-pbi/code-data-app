#!/usr/bin/env python3
"""
Catalogador de Estrutura de Planilhas
Varredura mecânica: dimensões, cabeçalhos, tipos de dados, fórmulas, links externos, etc.
Sem interpretação de negócio.
"""

import os
import json
import csv
from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


def detect_cell_type(cell):
    """
    Detecta o tipo de célula: formula, numero, data, texto, vazio
    """
    if cell.value is None:
        return "vazio"
    if isinstance(cell.value, bool):
        return "numero"  # Excel trata bool como número
    if cell.data_type == 'f':  # Formula
        return "formula"
    if cell.data_type == 'd':  # Date
        return "data"
    if isinstance(cell.value, (int, float)):
        return "numero"
    if isinstance(cell.value, str):
        # Verificar se é uma data formatada como texto
        if any(c in cell.value for c in ['/', '-']) and len(cell.value) < 20:
            return "data"  # Possível data como texto
        return "texto"
    return "desconhecido"


def get_external_links(wb):
    """Extrai referências externas (links a outros arquivos)"""
    links = []
    try:
        # Verificar external links da workbook
        if hasattr(wb, 'external_links'):
            for link in wb.external_links:
                if link:
                    links.append(str(link))
    except Exception:
        pass
    return links


def get_named_ranges(wb):
    """Extrai nomes definidos (named ranges)"""
    ranges = []
    try:
        if hasattr(wb, 'named_ranges'):
            for name, item in wb.named_ranges.items():
                ranges.append({
                    "nome": str(name),
                    "referencia": str(item)
                })
    except Exception:
        pass
    return ranges


def get_tables(ws):
    """Extrai tabelas estruturadas (Calc Tables/ListObjects)"""
    tables = []
    try:
        if hasattr(ws, 'tables'):
            for table_name, table_obj in ws.tables.items():
                tables.append({
                    "nome": table_name,
                    "intervalo": str(table_obj.ref)
                })
    except Exception:
        pass
    return tables


def analyze_sheet(ws, sheet_name):
    """
    Analisa uma aba de planilha e extrai informações estruturais.
    Retorna dict com: dimensões, cabeçalho, tipos de colunas, qtd formulas, etc.
    """
    info = {
        "nome": sheet_name,
        "oculta": ws.sheet_state == 'hidden' if hasattr(ws, 'sheet_state') else False,
        "linhas": 0,
        "colunas": 0,
        "linha_cabecalho": None,
        "cabecalhos": [],
        "tipos_colunas": {},
        "qtd_formulas": 0,
        "links_externos": [],
        "named_ranges": [],
        "tabelas": []
    }

    # Determinar dimensões (última célula com dados)
    max_row = ws.max_row if ws.max_row else 0
    max_col = ws.max_column if ws.max_column else 0

    info["linhas"] = max_row
    info["colunas"] = max_col

    if max_row == 0 or max_col == 0:
        return info

    # Identificar linha de cabeçalho (primeira linha não vazia)
    header_row = 1
    for row_idx in range(1, min(max_row + 1, 20)):  # Procurar nas primeiras 20 linhas
        row_cells = [cell for cell in ws[row_idx]]
        non_empty = [c for c in row_cells if c.value is not None]
        if len(non_empty) > 0:
            header_row = row_idx
            break

    info["linha_cabecalho"] = header_row

    # Extrair cabeçalhos
    headers = {}
    for col_idx in range(1, max_col + 1):
        col_letter = get_column_letter(col_idx)
        cell = ws.cell(row=header_row, column=col_idx)
        header_val = str(cell.value) if cell.value is not None else f"coluna_{col_letter}"
        headers[col_letter] = header_val
        info["cabecalhos"].append(header_val)

    # Amostrar até 20 linhas de dados para determinar tipos de colunas
    data_start = header_row + 1
    data_end = min(header_row + 21, max_row + 1)

    col_types = defaultdict(lambda: Counter())
    formula_count = 0

    for row_idx in range(data_start, data_end):
        for col_idx in range(1, max_col + 1):
            col_letter = get_column_letter(col_idx)
            cell = ws.cell(row=row_idx, column=col_idx)
            cell_type = detect_cell_type(cell)
            col_types[col_letter][cell_type] += 1

            if cell_type == "formula":
                formula_count += 1

    # Determinar tipo predominante por coluna
    for col_letter in sorted(col_types.keys()):
        type_counts = col_types[col_letter]
        if type_counts:
            predominant = type_counts.most_common(1)[0][0]
            info["tipos_colunas"][col_letter] = predominant

    # Contar TODAS as fórmulas na aba (não apenas na amostra)
    all_formula_count = 0
    for row in ws.iter_rows(min_row=data_start, max_row=max_row,
                              min_col=1, max_col=max_col):
        for cell in row:
            if cell.data_type == 'f':
                all_formula_count += 1

    info["qtd_formulas"] = all_formula_count

    # Extrair tabelas estruturadas
    info["tabelas"] = get_tables(ws)

    return info


def process_xlsx_file(file_path):
    """
    Processa arquivo XLSX/XLSM
    Retorna dict com informações de todas as abas ou None se erro
    """
    file_info = {
        "caminho": str(file_path),
        "tipo": "xlsx",
        "abas": [],
        "links_externos": [],
        "named_ranges": [],
        "erro": None
    }

    try:
        # Abrir com data_only=False para preservar fórmulas
        wb = load_workbook(file_path, data_only=False)

        # Extrair links externos globais
        file_info["links_externos"] = get_external_links(wb)

        # Extrair named ranges globais
        file_info["named_ranges"] = get_named_ranges(wb)

        # Processar cada aba
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            sheet_info = analyze_sheet(ws, sheet_name)
            file_info["abas"].append(sheet_info)

        wb.close()

    except Exception as e:
        file_info["erro"] = f"Erro ao processar: {str(e)}"

    return file_info


def process_csv_file(file_path):
    """
    Processa arquivo CSV (leitura básica)
    """
    file_info = {
        "caminho": str(file_path),
        "tipo": "csv",
        "abas": [],
        "links_externos": [],
        "named_ranges": [],
        "erro": None
    }

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            return file_info

        # CSV é tratado como uma única "aba"
        aba_info = {
            "nome": "dados",
            "oculta": False,
            "linhas": len(rows),
            "colunas": len(rows[0]) if rows else 0,
            "linha_cabecalho": 1,
            "cabecalhos": rows[0] if rows else [],
            "tipos_colunas": {},  # CSV: não temos tipo de célula
            "qtd_formulas": 0,  # CSV não tem fórmulas
            "links_externos": [],
            "named_ranges": [],
            "tabelas": []
        }

        file_info["abas"].append(aba_info)

    except Exception as e:
        file_info["erro"] = f"Erro ao processar CSV: {str(e)}"

    return file_info


def group_similar_files(files_info):
    """
    Agrupa arquivos com estrutura similar (>=80% de abas e cabeçalhos idênticos)
    Retorna lista de grupos descritivos
    """
    grupos = []
    processed = set()

    for i, file1 in enumerate(files_info):
        if i in processed or file1.get("erro"):
            continue

        # Criar assinatura: set de (nome_aba, cabeçalhos)
        sig1 = frozenset(
            (aba["nome"], tuple(aba["cabecalhos"]))
            for aba in file1.get("abas", [])
        )

        grupo = [file1["caminho"]]

        # Procurar matches
        for j, file2 in enumerate(files_info):
            if j <= i or j in processed or file2.get("erro"):
                continue

            sig2 = frozenset(
                (aba["nome"], tuple(aba["cabecalhos"]))
                for aba in file2.get("abas", [])
            )

            # Calcular similaridade
            if sig1 and sig2:
                intersect = len(sig1 & sig2)
                union = len(sig1 | sig2)
                similarity = intersect / union if union > 0 else 0

                if similarity >= 0.8:
                    grupo.append(file2["caminho"])
                    processed.add(j)

        if len(grupo) > 1:
            processed.add(i)
            grupos.append(f"Grupo: {len(grupo)} arquivos com estrutura idêntica/similar")

    return grupos


def main():
    """Função principal: varrer planilhas e gerar inventário"""

    # Diretório de origem - usar caminhos relativos
    planilhas_dir = Path('planilhas_origem')
    artefatos_dir = Path('artefatos')

    if not planilhas_dir.exists():
        print(f"Erro: {planilhas_dir} não existe")
        print(f"Diretório atual: {os.getcwd()}")
        return

    artefatos_dir.mkdir(parents=True, exist_ok=True)

    # Varrer arquivos
    arquivos_processados = []
    nao_lidos = []

    for file_path in sorted(planilhas_dir.glob("**/*.xlsx")) + \
                     sorted(planilhas_dir.glob("**/*.xlsm")) + \
                     sorted(planilhas_dir.glob("**/*.csv")):

        rel_path = file_path.relative_to(planilhas_dir)

        print(f"Processando: {rel_path}")

        try:
            if file_path.suffix.lower() in ['.xlsx', '.xlsm']:
                if not OPENPYXL_AVAILABLE:
                    nao_lidos.append({
                        "arquivo": str(rel_path),
                        "motivo": "openpyxl não disponível"
                    })
                    continue

                file_info = process_xlsx_file(file_path)
            elif file_path.suffix.lower() == '.csv':
                file_info = process_csv_file(file_path)
            else:
                continue

            if file_info.get("erro"):
                nao_lidos.append({
                    "arquivo": str(rel_path),
                    "motivo": file_info["erro"]
                })
            else:
                # Converter caminho relativo para formato consistente
                file_info["caminho"] = str(rel_path).replace("\\", "/")
                arquivos_processados.append(file_info)

        except Exception as e:
            nao_lidos.append({
                "arquivo": str(rel_path),
                "motivo": str(e)
            })

    # Construir resultado JSON
    grupos_aparentes = group_similar_files(arquivos_processados)

    total_abas = sum(len(f.get("abas", [])) for f in arquivos_processados)

    resultado = {
        "gerado_em": datetime.now().strftime("%Y-%m-%d"),
        "total_arquivos": len(arquivos_processados),
        "total_abas": total_abas,
        "arquivos": arquivos_processados,
        "grupos_aparentes": grupos_aparentes,
        "nao_lidos": nao_lidos
    }

    # Salvar JSON
    output_path = artefatos_dir / "01_inventario.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    print(f"\nInventario salvo em: {output_path}")
    print(f"\nResumo:")
    print(f"  - Arquivos processados: {len(arquivos_processados)}")
    print(f"  - Total de abas: {total_abas}")
    print(f"  - Grupos aparentes: {len(grupos_aparentes)}")
    print(f"  - Arquivos nao lidos: {len(nao_lidos)}")


if __name__ == "__main__":
    main()
