"""Contexto do comentario: escopo por visual, canonicalizacao e hash.

Um comentario nunca vale "para o dashboard inteiro" — vale para um visual sob um
recorte de filtros. Mas nem todo visual depende de todos os filtros:

- a serie mensal de vendas ignora ano e mes (`series.vendas_mensal` monta a serie
  historica inteira);
- o comparativo por unidade ignora a unidade (a unidade e a propria abertura, ver
  `series.unidades_vendas_margem`);
- as despesas administrativas ignoram a equipe (fDespesa nao tem IdEquipe, entao
  o filtro de equipe e no-op).

Reduzir o filtro ao que de fato afeta cada visual evita que um comentario "suma"
quando o usuario troca uma dimensao que aquele grafico nem enxerga.

O escopo vive SO aqui. O front manda o `visualId` e os mesmos query params que ja
manda para as rotas de dados; o servidor deriva contexto e hash. Uma segunda
implementacao do hash no TypeScript divergiria no primeiro ajuste de escopo, e
comentarios sumiriam em silencio.
"""
import hashlib
import json
import re

from app import config
from app.core.data.filters import Filtro
from app.core.datas import NOMES_MES

TODAS = ("ano", "mes", "unidade", "equipes")
_RE_DRE = re.compile(r"^dre-linha-(\d{1,2})$")


class VisualDesconhecido(ValueError):
    """visual_id fora do registro — nunca aceitar contexto que nao sabemos ancorar."""


# visual_id -> (pagina, escopo, titulo legivel)
VISUAIS: dict[str, tuple[str, tuple[str, ...], str]] = {
    # ---------------------------------------------------------- visao executiva
    "kpi-vendas":            ("visao-executiva", TODAS, "Vendas"),
    "kpi-margem":            ("visao-executiva", TODAS, "Margem"),
    "kpi-margem-pct":        ("visao-executiva", TODAS, "% Margem"),
    "kpi-resultado-ir":      ("visao-executiva", TODAS, "Resultado antes IR/CSLL"),
    "grafico-waterfall-dre": ("visao-executiva", TODAS, "Cascata do resultado (DRE)"),
    "grafico-resultado-equipe": ("visao-executiva", TODAS, "Resultado por equipe"),
    # serie historica: independe do ano/mes selecionado
    "grafico-serie-vendas":  ("visao-executiva", ("unidade", "equipes"),
                              "Evolucao de vendas e margem"),
    # abertura por unidade: a unidade e o eixo, nao o filtro
    "grafico-unidades":      ("visao-executiva", ("ano", "mes", "equipes"),
                              "Vendas e margem por unidade"),
    # ----------------------------------------------------------------- equipes
    "tabela-equipes":        ("equipes", TODAS, "Indicadores por equipe"),
    "grafico-custos-equipe": ("equipes", TODAS, "Composicao de custos por equipe"),
    "grafico-vendas-margem-equipe": ("equipes", TODAS, "Vendas e margem por equipe"),
    # --------------------------------------------------------------------- dre
    "tabela-dre":            ("dre", TODAS, "Demonstracao do resultado"),
    "grafico-departamentos": ("dre", TODAS, "Margem por departamento"),
    # ------------------------------------------------------------------ custos
    # fDespesa nao tem IdEquipe -> o filtro de equipe nao muda o numero exibido
    "grafico-treemap-despesas-adm": ("custos", ("ano", "mes", "unidade"),
                                     "Mapa de despesas por conta (administrativas)"),
    "tabela-despesas-conta-adm":    ("custos", ("ano", "mes", "unidade"),
                                     "Detalhe por conta (administrativas)"),
    "grafico-centro-custo":         ("custos", ("ano", "mes", "unidade"),
                                     "Despesas por centro de custo"),
    # fDespesaEquipe tem IdEquipe -> escopo completo
    "grafico-treemap-despesas-equipe": ("custos", TODAS,
                                        "Mapa de despesas por conta (equipes)"),
    "tabela-despesas-conta-equipe":    ("custos", TODAS,
                                        "Detalhe por conta (equipes)"),
}

PAGINAS = {"visao-executiva", "equipes", "dre", "custos"}

_NOMES_LINHA_DRE = {num: nome for num, _id, nome, _tipo in config.LINHAS_DRE}


def descrever(visual_id: str) -> tuple[str, tuple[str, ...], str]:
    """(pagina, escopo, titulo). Levanta VisualDesconhecido se nao registrado."""
    registrado = VISUAIS.get(visual_id)
    if registrado is not None:
        return registrado
    m = _RE_DRE.match(visual_id)
    if m and int(m.group(1)) in _NOMES_LINHA_DRE:
        # as 17 linhas da DRE sao ancoras validas sem enumerar 17 entradas
        return ("dre", TODAS, f"DRE · {_NOMES_LINHA_DRE[int(m.group(1))]}")
    raise VisualDesconhecido(f"Visual desconhecido: '{visual_id}'.")


def visuais_da_pagina(pagina: str) -> list[str]:
    ids = [vid for vid, (pag, _e, _t) in VISUAIS.items() if pag == pagina]
    if pagina == "dre":
        ids += [f"dre-linha-{num}" for num in sorted(_NOMES_LINHA_DRE)]
    return ids


def reduzir(visual_id: str, filtro: Filtro) -> dict:
    """Mantem so as dimensoes que afetam este visual; omite as ausentes.

    Omitir (em vez de gravar null) mantem o JSON canonico curto e faz
    "Grupo" e "sem filtro de unidade" colapsarem no mesmo contexto — que e
    exatamente o que o usuario ve na tela.
    """
    _pagina, escopo, _titulo = descrever(visual_id)
    ctx: dict = {}
    if "ano" in escopo and filtro.ano is not None:
        ctx["ano"] = int(filtro.ano)
    if "mes" in escopo and filtro.mes is not None:
        ctx["mes"] = int(filtro.mes)
    if "unidade" in escopo and filtro.unidade is not None:
        ctx["unidade"] = int(filtro.unidade)
    if "equipes" in escopo and filtro.equipes:
        ctx["equipes"] = sorted(int(e) for e in filtro.equipes)
    return ctx


def hash_contexto(visual_id: str, ctx: dict) -> str:
    """sha256 dos 16 primeiros hex do par (visual, contexto) canonicalizado.

    O visual_id entra no payload: o mesmo recorte de filtros em dois visuais
    diferentes precisa gerar hashes diferentes.
    """
    payload = json.dumps(
        {"v": visual_id, "c": ctx}, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def rotular(
    visual_id: str,
    ctx: dict,
    nomes_unidade: dict[int, str] | None = None,
    nomes_equipe: dict[int, str] | None = None,
) -> str:
    """Contexto em portugues, para o cabecalho do drawer e a ata da reuniao.

    Ex.: "Julho/2026 · Matriz · Todas as equipes".
    """
    nomes_unidade = nomes_unidade or {}
    nomes_equipe = nomes_equipe or {}
    _pagina, escopo, _titulo = descrever(visual_id)
    partes: list[str] = []

    if "ano" in escopo or "mes" in escopo:
        ano, mes = ctx.get("ano"), ctx.get("mes")
        if ano and mes:
            partes.append(f"{NOMES_MES[mes]}/{ano}")
        elif ano:
            partes.append(str(ano))
        elif mes:
            partes.append(NOMES_MES[mes])
        else:
            partes.append("Todo o periodo")

    if "unidade" in escopo:
        uid = ctx.get("unidade")
        partes.append(
            nomes_unidade.get(uid, f"Unidade {uid}") if uid
            else "Grupo (Matriz + Filial)"
        )

    if "equipes" in escopo:
        equipes = ctx.get("equipes") or []
        partes.append(
            " + ".join(nomes_equipe.get(e, f"Equipe {e}") for e in equipes)
            if equipes else "Todas as equipes"
        )

    return " · ".join(partes)
