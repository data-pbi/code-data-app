#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
extrai_formulas.py — Engenharia reversa de formulas de planilhas Lutiner.

Uso:
    python extrai_formulas.py <arquivo.xlsx> [aba]
    python extrai_formulas.py --resumo <arquivo.xlsx>      # 1 formula representativa por coluna/aba
    python extrai_formulas.py --refs <arquivo.xlsx>        # so referencias entre abas/arquivos
    python extrai_formulas.py --texto <arquivo.xlsx> [aba] # despeja rotulos (col A/B/C) + valores

Le formulas reais com data_only=False (openpyxl). Reutilizavel para qualquer
arquivo do projeto. Nao escreve nada; apenas imprime no stdout.
"""
import sys, re, os
from collections import defaultdict, OrderedDict
import openpyxl
from openpyxl.utils import get_column_letter

def norm_formula(f):
    """Normaliza uma formula substituindo numeros de linha por # para agrupar
    formulas 'iguais' que so diferem na linha (padrao linha-a-linha)."""
    if not isinstance(f, str):
        return None
    if not f.startswith('='):
        return None
    # remove numeros de linha nas referencias (A1 -> A#, Sheet!B12 -> Sheet!B#)
    return re.sub(r'(\$?[A-Z]{1,3}\$?)(\d+)', r'\1#', f)

def iter_formula_cells(ws):
    for row in ws.iter_rows():
        for c in row:
            v = c.value
            if isinstance(v, str) and v.startswith('='):
                yield c

def resumo(path):
    wb = openpyxl.load_workbook(path, data_only=False, read_only=True)
    for ws in wb.worksheets:
        # agrupa por (coluna, formula normalizada)
        buckets = OrderedDict()
        n = 0
        for c in iter_formula_cells(ws):
            n += 1
            key = (c.column_letter, norm_formula(c.value))
            if key not in buckets:
                buckets[key] = (c.coordinate, c.value, 1)
            else:
                coord, val, cnt = buckets[key]
                buckets[key] = (coord, val, cnt + 1)
        if n == 0:
            continue
        print(f"\n########## ABA: {ws.title}  ({n} formulas, {len(buckets)} padroes) ##########")
        for (col, _), (coord, val, cnt) in buckets.items():
            print(f"  col {col:<3} x{cnt:<4} [{coord}]  {val}")
    wb.close()

def refs(path):
    """Extrai apenas formulas que referenciam OUTRA aba ou OUTRO arquivo."""
    wb = openpyxl.load_workbook(path, data_only=False, read_only=True)
    inter = defaultdict(set)   # aba_origem -> {aba_destino}
    externo = set()            # referencias a outros arquivos [arquivo.xlsx]
    ex_form = []
    for ws in wb.worksheets:
        for c in iter_formula_cells(ws):
            v = c.value
            # ref a outro arquivo: '[nome.xlsx]Aba'!  ou  'C:\...\[..].
            for m in re.finditer(r"\[([^\]]+\.xlsx?)\]", v):
                externo.add(m.group(1))
                if len(ex_form) < 40:
                    ex_form.append((ws.title, c.coordinate, v))
            # ref a outra aba interna: 'Aba'!  ou Aba!
            for m in re.finditer(r"(?<![\[\w])'?([^'!\[\]]+)'?!", v):
                dest = m.group(1).strip()
                if dest and dest != ws.title and '.xls' not in dest:
                    inter[ws.title].add(dest)
    print(f"=== {os.path.basename(path)} ===")
    print("-- Referencias a OUTROS ARQUIVOS --")
    print("  ", sorted(externo) if externo else "(nenhuma)")
    for t, coord, v in ex_form[:20]:
        print(f"     {t}!{coord}: {v}")
    print("-- Fluxo aba -> aba (interno) --")
    for origem, dests in inter.items():
        print(f"   {origem}  ->  {sorted(dests)}")
    wb.close()

def texto(path, aba=None):
    """Despeja rotulos das colunas A-D e valores/formulas ao lado, para leitura."""
    wb = openpyxl.load_workbook(path, data_only=False)
    sheets = [wb[aba]] if aba else wb.worksheets
    for ws in sheets:
        print(f"\n########## ABA: {ws.title} ##########")
        for r in range(1, min(ws.max_row, 120) + 1):
            cells = []
            for col in range(1, min(ws.max_column, 16) + 1):
                v = ws.cell(row=r, column=col).value
                if v is not None and v != '':
                    cells.append(f"{get_column_letter(col)}{r}={v}")
            if cells:
                print("  " + " | ".join(str(x) for x in cells))
    wb.close()

def dump(path, aba=None):
    wb = openpyxl.load_workbook(path, data_only=False)
    sheets = [wb[aba]] if aba else wb.worksheets
    for ws in sheets:
        print(f"\n########## ABA: {ws.title} ##########")
        for c in iter_formula_cells(ws):
            print(f"  {c.coordinate}: {c.value}")
    wb.close()

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(1)
    mode = 'dump'
    if args[0].startswith('--'):
        mode = args[0][2:]; args = args[1:]
    path = args[0]
    aba = args[1] if len(args) > 1 else None
    if mode == 'resumo':
        resumo(path)
    elif mode == 'refs':
        refs(path)
    elif mode == 'texto':
        texto(path, aba)
    else:
        dump(path, aba)
