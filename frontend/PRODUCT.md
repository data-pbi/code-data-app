# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are **Lutiner executives and directors**. They open the dashboard
to review consolidated results — Grupo, Matriz, and Filial — and read the DRE
(income statement) to make business decisions. They are outcome-oriented
readers of financial results, not data analysts building queries; secondary
drill-down into equipes, unidades, and custos exists to support their
decisions, not as a separate analyst workflow.

## Product Purpose

A corporate web dashboard that replicates and expands the Lutiner Power BI
report (`pbip/projeto_lutiner.pbip`), reading the same 19-CSV star schema in
`planilhas_padrao/`. It surfaces KPIs (Vendas, Margem, Resultado antes IR),
the DRE waterfall and its 17 lines, results by equipe/unidade, and cost
breakdowns — and it can **regenerate the official Resultado** (ETL → Excel →
PDF) directly from the browser. Success is executives reaching trustworthy,
always-available results and producing the official Resultado output without
opening Power BI Desktop or running scripts by hand.

## Positioning

The differentiator is **one-click Resultado regeneration from the browser**.
The Power BI report can display the numbers but cannot run the pipeline; here
the `/relatorios` page triggers the full `gerar_resultado_matriz` automation
(`etl_planilhas_padrao.py` → `gerar_resultado_matriz.py` → PDF) as a
background job with progress, log, and Excel/PDF downloads. Viewing plus
generating the authoritative output in one place is the reason this exists
alongside the PBI report.

## Operating Context

- Two-tier local app: React/Vite frontend (`localhost:5173`, proxies `/api`)
  against a FastAPI backend (`localhost:8000`) that reads
  `planilhas_padrao/*.csv` with pandas (cached by mtime).
- The semantic layer computes the 17 DRE lines and the Verba rateio; results
  are validated against client-confirmed figures in `backend/tests/`.
- Regeneration runs as a background thread; while the ETL rewrites the CSVs,
  the API keeps serving the previous data snapshot until regeneration finishes.
- Global filters (Ano, Mês, Unidade, Equipe) and a light/dark toggle sit at
  the top of every page. UI language is pt-BR.

## Capabilities and Constraints

- Pages: Visão Executiva (`/`), Resultado por Equipe (`/equipes`), Custos
  (`/custos`), DRE Completa (`/dre`), Relatórios (`/relatorios`).
- Numbers must stay **1:1 faithful to the validated Power BI values** — this is
  the firm, non-negotiable invariant. Enforced invariants: Matriz + Filial ==
  Grupo across all 17 lines, the waterfall closing on L17, and
  Σ verba rateada == Σ fVerba.
- Known divergence: Verba (line 3) is split Matriz × Filial using the Power BI
  departmental rateio (`Verba Matriz` / `Verba Filial`), whereas the generated
  Excel assigns 100% of Verba to Matriz. Grupo totals match; the Matriz/Filial
  splits of lines 3, 5, 7, 11, 15, 17 differ by this documented premise.
- Empty CSV cells are read as 0 (same semantics as the generator).
- PDF fidelity depends on the host: with Microsoft Excel installed, the PDF is
  produced via COM automation (full fidelity, 3 Resultado tabs); without Excel,
  a reportlab fallback PDF of the DRE is produced with a logged warning.

## Brand Commitments

- Product/name identity: **Lutiner**. The visual identity mirrors the
  `projeto_lutiner.pbip` report — a validated categorical dataviz palette with
  distinct light and dark steps (teal primary `#45b8ac`, gold accent `#d4a24c`,
  good/bad semantic greens/reds), defined in `src/styles/globals.css`. Segoe UI
  is the type family, matching the Power BI look. Treat this palette and its
  chart-color mapping (Vendas → série 1, Margem → série 2) as a binding
  constraint carried over from the source report.

## Evidence on Hand

- Real client-confirmed figures (abril/2026, Grupo), asserted by
  `backend/tests/`: Vendas 24.986.500,36 · Margem 5.749.994,66 · Resultado
  antes IR e CSLL 160.299,02.
- Live semantic layer over the actual star-schema CSVs in `planilhas_padrao/`.
- No testimonials, marketing claims, pricing, or external references exist —
  future work must not fabricate any.

## Product Principles

1. **Fidelity first.** The dashboard is only as valuable as its agreement with
   the validated Power BI numbers; never trade correctness for presentation.
2. **Close the loop.** Viewing and regenerating the official Resultado belong
   together — the app's edge is doing both without leaving the browser.
3. **Executive readability.** Design for decision-makers reading results, not
   analysts constructing queries; make the headline result obvious first, with
   drill-down available underneath.
4. **Faithful to the source identity.** Carry the Lutiner/PBI visual language
   and vocabulary (DRE, Matriz/Filial/Grupo, equipe, verba) rather than
   inventing new terms or looks.
5. **Trust under regeneration.** Never show partial or broken data mid-job;
   serve the last good snapshot until the new one is validated.

## Deployment (open decision)

Deployment target is **not yet decided** — the app runs locally today
(`localhost`). Whether it stays local, moves to an internal/intranet host, or
goes cloud-hosted with auth is an open product decision. The only firm
constraint independent of that choice is PBI-value fidelity.
