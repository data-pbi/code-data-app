# Padrão Visual — Relatório Lutiner (extraído das páginas visíveis)

Fonte: leitura direta dos arquivos PBIR de `Visão Executiva`
(`d3d32404f00085cb711c`) e `Resultado por Equipe` (`b0fd594cef575b850691`) —
únicas páginas visíveis do relatório. Extraído em 2026-07-05 para orientar a
criação da página "Custos" (mesmo padrão, não o default do Power BI).

## Geral
- Tamanho de página: **1280 × 720**, `displayOption: FitToPage`.
- Tema: base `CY26SU05` (SharedResources) + custom `Tema_Lutiner...json`
  (RegisteredResources). `dataColors`: `#45B8AC`, `#3A3A3C`, `#D4A24C`,
  `#8A8A8E`, `#1F6B63`, `#C4C4C8`, `#6FC9BF`, `#5A5A5E`, `#3599B8`, `#DFBFBF`...
  (ciclo por ordem de série/medida no visual).
- Fonte padrão de título de visual: `Segoe UI Semibold`, `12D`, cor `#3A3A3C`.
- Todo visual (cartão, gráfico, tabela) tem `border.show: false`,
  `border.radius: 6D`, `border.color: #E4E4E7` (mesmo com show false, mantido
  para consistência), `background.show: false` (transparente),
  `subTitle.show: false`.
- Padding padrão de visuais (gráficos/tabelas): `top:6D, bottom:6D, left:8D,
  right:8D`. Padding de cards: `top:6D, bottom:4D, left:14D, right:12D`.
- `outspacePane.expanded: false` (painel de filtros fechado por padrão).

## Slicers (3 no topo: Ano, Mês, Unidade — mesmo padrão para Equipe)
- Ano: `mode: Dropdown`, `header.show: true`, texto do header = nome do campo
  (`'Ano'`), `header.fontColor`: `ThemeDataColor{ColorId:0, Percent:-0.1}`.
  `syncGroup.groupName: "Ano"`.
- Mês: igual ao Ano mas campo `dCalendario.NomeMes`, `syncGroup: "NomeMes"`.
- Unidade: `mode: Basic` (lista, não dropdown), `header.show: false`,
  `items.textSize: 15D`, `items.fontColor: ThemeDataColor{ColorId:0,
  Percent:0}`, filtro padrão aplicado via `general.filter` = `"Matriz"`,
  `syncGroup: "NomeUnidade"`.
- Todos os slicers: `visualContainerObjects.background.show: false`,
  `border.show: false`, `padding: 0/0/0/0`.
- Equipe (novo, a criar): seguir o padrão **Basic** como Unidade (lista, sem
  header, `items.textSize: 15D`), campo `dEquipe.NomeEquipe`, sem
  `syncGroup` predefinido (é novo — usar `syncGroup: "NomeEquipe"` para já
  deixar pronto caso outras páginas queiram sincronizar no futuro, mas isso
  não afeta páginas existentes).

## Cards (KPI)
- `value.fontSize: 25D`, `fontFamily: 'Segoe UI Semibold'`,
  `fontColor: '#1F6B63'` (verde-escuro da marca), `horizontalAlignment: left`.
- `label.show: true`, `fontColor: '#8A8A8E'` (cinza), `fontSize: 11D`.
- `outline.show: false`, `accentBar.show: false` (mesmo tendo cor definida
  `#45B8AC`, fica desligada), `layout.backgroundShow: false`,
  `fillCustom.show: false`.
- `visualContainerObjects.title.show: false`.

## Gráficos (barChart, columnChart, clusteredColumnChart, clusteredBarChart, lineChart, waterfallChart)
- `categoryAxis.showAxisTitle: false`, `categoryAxis.fontSize: 9D`.
- `valueAxis.show: false` (eixo de valor OCULTO), `valueAxis.showAxisTitle:
  false`, `valueAxis.labelDisplayUnits` calibrado à escala do dado (`1D` para
  valores pequenos/waterfall, `1000D`/`1000000D` para vendas/margem em
  milhões).
- **Rótulos de dados (`labels`)**: nenhum gráfico define explicitamente o
  objeto `labels` para ligar/desligar — quando ausente, o Power BI Desktop
  usa o padrão da visualização (rótulo ligado por default em
  colunas/barras empilhadas, inclusive nas de 5–6 séries como "Composição de
  custos por equipe" — confirmado no screenshot). Só waterfallChart e
  barChart/clusteredBarChart de 1–2 medidas DEFINEM `labels` explicitamente
  (`show: true`, `fontSize: 9D`, `labelPrecision`/`labelDisplayUnits`
  calibrados por medida via `selector.metadata`) — nesses casos é para
  ajustar a escala, não para ligar o rótulo (que já vem ligado por padrão).
- `legend.show`: `true` com `position: 'Top'` quando há 2 medidas
  (clusteredColumnChart); `false` quando há muitas séries e o título já
  explica o conteúdo (columnChart de composição de custos).
- Cores de série: **sem `dataPoint.fill` explícito** na maioria — usa o ciclo
  padrão do tema (`dataColors[0..n]`) na ordem em que as medidas aparecem no
  `Y`/`Values`. Só o gráfico "Vendas e margem por unidade" define cores fixas
  por medida (`dataPoint.fill` com `selector.metadata`) para garantir
  consistência entre visuais que repetem as mesmas medidas.
- `visualContainerObjects.title.show: true`, texto = nome de negócio do
  visual, mesma fonte/cor/tamanho do padrão geral (`Segoe UI Semibold`,
  `12D`, `#3A3A3C`), `background: null`.

## Tabelas (`pivotTable`)
- `columnHeaders.columnAdjustment: growToFit`, `autoSizeColumnWidth: true`.
- `columnHeaders`: fundo `#1F6B63` (verde-escuro), fonte branca `#FFFFFF`,
  `fontSize: 12D`, `alignment: Center`, `wordWrap: true`.
- `rowHeaders`: fonte `#3A3A3C`, `fontSize: 12D`, `bold: true`.
- `values`: zebra `backColorPrimary #FFFFFF` / `backColorSecondary #F4F6F6`,
  fonte `#3A3A3C` `fontSize: 12D`.
- `total`: fundo `#3A3A3C`, fonte branca, `applyToHeaders: true`.
- `general.layout: Compact`.
- `visualContainerObjects.stylePreset.name: 'None'` (obrigatório para as
  cores customizadas acima não serem sobrescritas pelo preset default).
- `title.show: false` quando o contexto já é óbvio pela página.

## Textbox de título de página
- Página com fundo de imagem (Visão Executiva/Resultado por Equipe): 3
  parágrafos — título `Segoe UI Semibold 22px`, cor `#ffffff` (branco, por
  causa do fundo escuro da imagem); subtítulo `bold`, cor `#ffffff`; linha de
  contexto `Segoe UI 11px`, cor `#ffffff`.
  **Decisão confirmada com o usuário (2026-07-05)**: manter texto BRANCO
  igual ao padrão das outras páginas, mesmo sem imagem de fundo por enquanto
  — o usuário vai aplicar o background por fora depois, então o texto branco
  ficará correto assim que isso acontecer. Não adaptar a cor.
- `visualContainerObjects.background.show: false`, `border.show: false`,
  `padding: 0/0/0/0`.

## Página (background)
- Páginas existentes: `background.color: '#F4F6F6'` + imagem de fundo
  registrada. **Página Custos: SEM objeto `background`** no `page.json`
  (canvas transparente/default) — conforme pedido explícito do usuário; o
  background será aplicado por fora depois.

## Convenções de nomenclatura de medidas/campos usadas nos visuais
- Categoria de equipe: `dEquipe.NomeEquipe`. Categoria de unidade:
  `dUnidade.NomeUnidade`. Categoria de tempo: `dCalendario.AnoMes` (linhas) /
  `dCalendario.Ano` + `dCalendario.NomeMes` (slicers).
- Medidas sempre da tabela `_Medidas` (não `_LinhasDRE`) para visuais de
  composição/detalhe por dimensão de negócio.
