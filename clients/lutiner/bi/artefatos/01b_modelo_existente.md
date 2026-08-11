# Auditoria — Lutiner — 2026-07-05

Fonte: MCP powerbi-modeling (conectado ao Power BI Desktop, processo `PBIDesktop`,
projeto `projeto_lutiner`, porta 51888) + leitura direta dos arquivos TMDL em
`pbip/projeto_lutiner.SemanticModel/definition/` e PBIR em
`pbip/projeto_lutiner.Report/definition/`. Nenhum objeto foi criado, alterado
ou excluído — auditoria somente leitura.

Modo do projeto: **alterar** (objetivo: nova página de custos).

## Convenção de nomes em uso

- Prefixo `d` para dimensões (`dCalendario`, `dUnidade`, `dEquipe`, `dConta`,
  `dCentroCusto`, `dDepartamento`, `dEntidadeJuridica`, `dBeneficio`), prefixo
  `f` para fatos (`fMargem`, `fVerba`, `fComissao`, `fDespesa`, `fFinanceiro`,
  `fImpostoPago`, `fBeneficio`, `fDespesaEquipe`, `fLogisticaRateio`,
  `fRateioComercial`, `fRemuneracaoGestao`). Star schema é respeitado.
- Tabela de medidas central `_Medidas` (prefixo `_`), mais uma segunda tabela
  de medidas `_LinhasDRE` dedicada ao DRE dinâmico (linha selecionável via
  SWITCH). Duas tabelas de medida é uma particularidade a preservar — não
  consolidar sem aprovação.
- Colunas de chave em PascalCase com prefixo `Id` (`IdUnidade`, `IdEquipe`,
  `IdCentroCusto`, `IdConta`, `IdDepartamento`, `IdEntidade`, `IdBeneficio`).
- Colunas de valor com prefixo `Vlr` (`VlrVenda`, `VlrComissao`,
  `VlrCMVCustoMedio`, `VlrDespesa`, `VlrTitulo`, `VlrVerba`, `VlrPago`...) ou,
  em fatos "linha a linha" mais novos (`fDespesaEquipe`, `fLogisticaRateio`,
  `fRateioComercial`, `fRemuneracaoGestao`), coluna genérica `Valor` com uma
  coluna de tipo/categoria ao lado (`TipoDespesa`, `TipoLogistica`,
  `Componente`, `Bloco`, `Cargo`).
- Coluna de data sempre `DtReferencia` (fatos) / `DtCompleta` (dCalendario).
- Medidas em **português de negócio**, com espaços e acentos (`'CMV a Custo
  Médio'`, `'Verbas a Receber'`, `'Remunerações c/ Encargos Vendedores'`),
  organizadas em `displayFolder` temáticas: `Receita`, `Custos`, `Despesas`,
  `Despesas\Logística`, `Despesas\Rateio`, `Remunerações`, `Margens`, `Apoio`,
  `DRE Dinâmico`, `DRE Dinâmico\Cascata`.
- Idioma do modelo: `pt-BR` (culture e sourceQueryCulture), com tradução em
  `cultures/pt-BR.tmdl`.
- Fonte de dados: import via CSV de `planilhas_padrao/` (conector de arquivo
  único por tabela, não pasta) — caminho absoluto
  `C:\Users\Lucas\Documents\Code Consultoria\projetos\planilhas_padrao\*.csv`.
- Compatibility level 1600.

## Tabelas e colunas

### Dimensões
| Tabela | Colunas | Chave | Observação |
|---|---|---|---|
| dBeneficio | IdBeneficio (int64, PK), NomeBeneficio (string) | IdBeneficio | |
| dCalendario | DtCompleta (dateTime, isUnique, PK), Ano (int64), Mes (int64), NomeMes (string), AnoMes (dateTime), Trimestre (string) | DtCompleta | `dataCategory: Time`; marcada como tabela de data |
| dCentroCusto | IdCentroCusto (int64, PK), NomeCentroCusto (string) | IdCentroCusto | |
| dConta | IdConta (**string**, PK), DescricaoConta (string) | IdConta | ver diagnóstico (tipo do lado fato diverge) |
| dDepartamento | IdDepartamento (int64, PK), NomeDepartamento (string) | IdDepartamento | |
| dEntidadeJuridica | IdEntidade (int64, PK), NomeEntidade (string) | IdEntidade | |
| dEquipe | IdEquipe (int64, PK), NomeEquipe (string, sortByColumn=IdEquipe), Canal (string) | IdEquipe | |
| dUnidade | IdUnidade (int64, PK), NomeUnidade (string) | IdUnidade | valores usados em DAX: "Matriz", "Filial" |
| dCascataDRE | Ordem (int64, oculta), Passo (string, sortBy Ordem) | — (desconectada) | tabela calculada (DATATABLE), driver do waterfall `[Valor Cascata DRE]` |

### Fatos
| Tabela | Colunas (além de chaves/data) | Grão |
|---|---|---|
| fBeneficio | VlrPago, VlrDescontado, VlrCustoEmpresa | Benefício x CentroCusto x Unidade x Data |
| fComissao | VlrBaseComissao, VlrComissao, VlrCMV, VlrG9, VlrFeriasRescisao, VlrINSS, VlrFGTS | Equipe x Unidade x Data |
| fDespesa | VlrDespesa | Conta x CentroCusto x Unidade x Data |
| fFinanceiro | QtdTitulos, VlrTitulo, VlrDescFin | Entidade x Unidade x Data |
| fImpostoPago | VlrPago | Entidade x Conta x Data |
| fMargem | VlrVenda, VlrCMVCustoMedio, VlrCMVBonificacao, VlrLucroCustoMedio, VlrCustoUltimaEntrada, VlrICMS, VlrPIS, VlrCOFINS | Equipe x Departamento x Unidade x Data |
| fVerba | VlrVerba | Equipe x Departamento x Data |
| fDespesaEquipe | IdConta (string), TipoDespesa, Valor | Equipe x Unidade x Conta x TipoDespesa x Data — linha 9/10 do DRE |
| fLogisticaRateio | TipoLogistica, Componente, Valor | Equipe x Unidade x TipoLogística x Componente x Data — linhas 13/14 do DRE |
| fRateioComercial | Componente, Valor | Equipe x Unidade x Componente x Data — linha 16 do DRE |
| fRemuneracaoGestao | Bloco, Cargo, Componente, Valor | Equipe x Unidade x Cargo x Componente x Data (sem `DtReferencia` — ver diagnóstico) — linha 8 do DRE |

### Tabelas de medidas / apoio
| Tabela | Conteúdo |
|---|---|
| _Medidas | 34 medidas de negócio (Vendas, Margem, DRE, Cascata, Verbas por unidade etc.) |
| _LinhasDRE | tabela calculada com 17 linhas do DRE (Ordem, NomeLinha) + 6 medidas (`Valor DRE`, `Valor DRE Matriz/Filial/Grupo`, `% S/V`, `Cor Linha`) |

Total: **22 tabelas** (8 dimensões incl. dCascataDRE, 11 fatos, 2 tabelas de
medida, 1 tabela de linhas DRE já contada acima como dimensão de apoio).

## Relacionamentos

Todos os relacionamentos são **muitos-para-um, filtro único (fato→dimensão),
ativos** — nenhum bidirecional e nenhum inativo foi encontrado em
`relationships.tmdl`.

- Cada fato (`fBeneficio`, `fComissao`, `fDespesa`, `fFinanceiro`,
  `fImpostoPago`, `fMargem`, `fVerba`, `fDespesaEquipe`, `fLogisticaRateio`,
  `fRateioComercial`, `fRemuneracaoGestao`) relaciona-se com `dUnidade` (exceto
  `fVerba`, `fRemuneracaoGestao`? — conferir: `fVerba` não tem IdUnidade,
  relaciona-se só via `dDepartamento`/`dEquipe`) e com `dCalendario` via
  `DtReferencia → DtCompleta` (todas as tabelas com `DtReferencia` **exceto
  fRemuneracaoGestao**, que não tem coluna de data — ver diagnóstico).
- `fDespesa`, `fImpostoPago`, `fDespesaEquipe` → `dConta` (IdConta).
- `fBeneficio`, `fDespesa` → `dCentroCusto`.
- `fMargem`, `fVerba` → `dDepartamento`.
- `fComissao`, `fMargem`, `fVerba`, `fDespesaEquipe`, `fLogisticaRateio`,
  `fRateioComercial`, `fRemuneracaoGestao` → `dEquipe`.
- `fFinanceiro`, `fImpostoPago` → `dEntidadeJuridica`.
- `dCascataDRE` e `_LinhasDRE` **não têm relacionamento físico** — são usadas
  como eixo desconectado, resolvido via `SELECTEDVALUE(...[Ordem])` dentro das
  medidas de cascata/DRE dinâmico.

## Medidas existentes (nome | pasta | DAX resumido)

### Tabela `_Medidas` (34 medidas)
| Medida | Pasta | Resumo |
|---|---|---|
| Vendas | Receita | `SUM(fMargem[VlrVenda])` |
| CMV a Custo Médio | Custos | `SUM(fMargem[VlrCMVCustoMedio])` |
| Verbas a Receber | Custos | SWITCH por Unidade selecionada → [Verba Matriz]/[Verba Filial]/SUM direto |
| Impostos sobre Vendas | Custos | soma ICMS+PIS+COFINS de fMargem |
| Remunerações c/ Encargos Vendedores | Remunerações | Comissão + 8,33% provisão 13º + G9 + Férias/Rescisão + INSS + FGTS |
| Despesas Diretas das Equipes | Despesas | `CALCULATE(SUM(fDespesaEquipe[Valor]), TipoDespesa="Direta")` — linha 9 DRE |
| Despesas Reembolsáveis Equipes | Despesas | idem, `TipoDespesa="Reembolsável"` — linha 10 DRE |
| Impostos Pagos | Apoio | `SUM(fImpostoPago[VlrPago])` |
| Juros e Descontos Financeiros | Apoio | `SUM(fFinanceiro[VlrTitulo])` |
| Benefício Custo Empresa | Apoio | `SUM(fBeneficio[VlrCustoEmpresa])` |
| CMV com Verbas e Impostos | Custos | `[CMV a Custo Médio] - [Verbas a Receber] + [Impostos sobre Vendas]` |
| Provisão de Perdas e Inadimplências | Despesas | `0,25% * [Vendas]` (regra fixa) |
| Vendas Matriz | Receita | `CALCULATE([Vendas], dUnidade[NomeUnidade]="Matriz")` |
| Vendas Filial | Receita | idem, "Filial" |
| Vendas Total (Grupo) | Receita | `CALCULATE([Vendas], ALL(dUnidade))` |
| Margem | Margens | `[Vendas] - [CMV com Verbas e Impostos] - [Remunerações c/ Encargos Vendedores]` |
| % Margem | Margens | `DIVIDE([Margem], [Vendas])` |
| Remuneração Promotores e Gestão | Remunerações | `SUM(fRemuneracaoGestao[Valor])` — linha 8 DRE |
| Custo Logística Interna | Despesas\Logística | `CALCULATE(SUM(fLogisticaRateio[Valor]), TipoLogistica="Interna")` — linha 13 |
| Custo Logística Externa | Despesas\Logística | idem "Externa" — linha 14 |
| Rateio Comercial, Adm e Financeiro | Despesas\Rateio | `SUM(fRateioComercial[Valor])` — linha 16 |
| Resultado Direto das Equipes | Margens | `[Margem] - [Remuneração Promotores e Gestão] - [Despesas Diretas] - [Despesas Reembolsáveis]` |
| Resultado Direto da Operação | Margens | `[Resultado Direto das Equipes] - [Provisão de Perdas] - [Custo Log. Interna] - [Custo Log. Externa]` |
| Resultado antes IR e CSLL | Margens | `[Resultado Direto da Operação] - [Rateio Comercial, Adm e Financeiro]` |
| Valor DRE 2 | DRE Dinâmico | SWITCH por `_LinhasDRE[Ordem]` 1..17, com sinal invertido nas deduções — variante de `Valor DRE` |
| Valor DRE Cascata 2 | DRE Dinâmico | SWITCH por `_LinhasDRE[Ordem]`, retorna só linhas 1/3/5/7/15/17 com sinal — variante de `Valor Cascata DRE` |
| CMV Total | Custos | `[CMV a Custo Médio] - [Verbas a Receber] + [Impostos sobre Vendas] + [Remunerações c/ Encargos Vendedores]` |
| Ded. Custos até a Margem | DRE Dinâmico\Cascata | `-1 * ([CMV com Verbas e Impostos] + [Remunerações c/ Encargos Vendedores])` |
| Ded. Custos das Equipes | DRE Dinâmico\Cascata | `-1 * ([Remuneração Promotores e Gestão] + [Despesas Diretas] + [Despesas Reembolsáveis])` |
| Ded. Custos da Operação | DRE Dinâmico\Cascata | `-1 * ([Provisão de Perdas] + [Custo Log. Interna] + [Custo Log. Externa])` |
| Ded. Rateio | DRE Dinâmico\Cascata | `-1 * [Rateio Comercial, Adm e Financeiro]` |
| Valor Cascata DRE | DRE Dinâmico\Cascata | SWITCH por `dCascataDRE[Ordem]` 1..5 → Vendas + 4 blocos "Ded." — driver do waterfall em uso na página Visão Executiva |
| Verba Filial | Custos | SUMX por Departamento x Equipe, rateio proporcional de fVerba pela venda da Filial |
| Verba Matriz | Custos | `SUM(fVerba[VlrVerba]) - [Verba Filial]` (resto, aditivo) |

### Tabela `_LinhasDRE` (6 medidas)
| Medida | Resumo |
|---|---|
| Valor DRE | SWITCH por `_LinhasDRE[Ordem]` 1..17, valores diretos (sem sinal) |
| Valor DRE Matriz | `CALCULATE([Valor DRE], dUnidade[NomeUnidade]="Matriz")` |
| Valor DRE Filial | idem "Filial" |
| Valor DRE Grupo | `CALCULATE([Valor DRE], REMOVEFILTERS(dUnidade))` |
| % S/V (DRE Dinâmico) | `DIVIDE([Valor DRE Grupo], CALCULATE([Valor DRE Grupo], REMOVEFILTERS(_LinhasDRE), Ordem=1))` — % sobre vendas |
| Cor Linha | SWITCH por `NomeLinha` → cor condicional para totalizadores do DRE |

**Total: 40 medidas** (34 + 6). Nenhuma medida usada nos visuais atuais ficou
sem correspondência na tabela — todas as referenciadas em `queryRef` acima
existem.

## Páginas e visuais

Ordem no relatório (`pageOrder`), 5 páginas ao todo — **3 ocultas
(`visibility: HiddenInViewMode`, versões "v1" supersedidas) e 2 visíveis**:

| # | Nome | Visível? | Visuais | Tema/bg |
|---|---|---|---|---|
| 1 | Visão Executiva v1 | Oculta | cards/slicers similares à v2 (draft anterior) | cor sólida |
| 2 | Resultado por Equipe v1 | Oculta | idem, draft anterior | cor sólida |
| 3 | DRE Completo v1 | Oculta | ver abaixo — **inclui 1 visual incompleto** | cor sólida |
| 4 | **Visão Executiva** | Visível (página ativa) | 12 visuais | imagem de fundo `background_lutiner_latest.jpg` |
| 5 | **Resultado por Equipe** | Visível | 7 visuais | imagem de fundo `background_lutiner_latest_page2.jpg` |

Tema: base `CY26SU05` (SharedResources) + tema customizado `Tema_Lutiner`
(paleta iniciando em `#45B8AC`, `#3A3A3C`, `#D4A24C`, `#8A8A8E`, `#1F6B63`...).
Sem bookmarks (nenhuma pasta `bookmarks/` no projeto).

### Página "Visão Executiva" (ativa, visível) — 12 visuais
- textbox: título "Resultados Gerenciais - Abril/2026 / CODE CONSULTORIA |
  GRUPO LUTINER / Visão executiva · Grupo · valores realizados"
- slicer Ano (dCalendario.Ano, dropdown, syncGroup "Ano")
- slicer Mês (dCalendario.NomeMes, dropdown, syncGroup "NomeMes")
- slicer Unidade (dUnidade.NomeUnidade, básico, filtro padrão "Matriz",
  syncGroup "NomeUnidade")
- cardVisual "Vendas (Grupo)" = `[Vendas Total (Grupo)]`
- cardVisual "Margem" = `[Margem]`
- cardVisual "% Margem" = `[% Margem]`
- cardVisual "Resultado antes IR/CSLL" = `[Resultado antes IR e CSLL]`
- waterfallChart "Cascata do resultado (DRE)": Categoria `dCascataDRE.Passo`,
  Y = `[Valor Cascata DRE]`
- lineChart "Evolução de vendas (realizado)": Categoria `dCalendario.AnoMes`,
  Y = `[Vendas]`
- clusteredColumnChart "Vendas e margem por unidade": Categoria
  `dUnidade.NomeUnidade`, Y = `[Vendas]`, `[Margem]`
- barChart "Resultado por equipe": Categoria `dEquipe.NomeEquipe`, Y =
  `[Resultado Direto das Equipes]`, ordenado decrescente

### Página "Resultado por Equipe" (visível) — 7 visuais
- textbox: título "Resultado por Equipe - Abril/2026 / ... / Composição de
  resultado e custos por equipe e unidade"
- slicer Unidade, slicer Mês, slicer Ano (mesmos syncGroups da página anterior
  — filtros sincronizados entre páginas)
- clusteredBarChart "Vendas e margem por equipe": Categoria
  `dEquipe.NomeEquipe`, Y = `[Vendas]`, `[Margem]`
- pivotTable "Indicadores por equipe" (título oculto): Linhas
  `dEquipe.NomeEquipe`, Valores = `[Vendas]`, `[Margem]`, `[% Margem]`,
  `[Resultado Direto das Equipes]`, ordenado por Resultado Direto desc.
- **columnChart "Composição de custos por equipe"**: Categoria
  `dEquipe.NomeEquipe`, Y = `[Remuneração Promotores e Gestão]`,
  `[Despesas Diretas das Equipes]`, `[Despesas Reembolsáveis Equipes]`,
  `[Custo Logística Interna]`, `[Custo Logística Externa]`,
  `[Rateio Comercial, Adm e Financeiro]` — **já é essencialmente uma visão de
  custos**, hoje encaixada nesta página; candidata a ponto de partida/rebase
  para a nova página de custos pedida.

### Página "DRE Completo v1" (oculta, draft) — 4 visuais
- tableEx (`e6fc988bc4d01de9bd51`) **sem query definida** — visual vazio/
  incompleto, 280x280, canto superior esquerdo.
- tableEx principal: Valores = `[Vendas]`, `[Margem]`,
  `[Remuneração Promotores e Gestão]`, `[Resultado Direto das Equipes]`,
  `[Provisão de Perdas e Inadimplências]`, `[Custo Logística Interna]`,
  `[Custo Logística Externa]`, `[Resultado Direto da Operação]` — ordenado
  por Vendas desc.
- slicer Unidade (filtro padrão "Matriz")
- slicer Equipe (filtro padrão "Lutiner")

## Diagnóstico e oportunidades

Somente observação — nada foi corrigido.

1. **Não existe página "Custos" publicada** — a página mais próxima do
   objetivo já existe parcialmente dentro de "Resultado por Equipe"
   (visual "Composição de custos por equipe") e no draft oculto "DRE Completo
   v1" (tabela com linhas de custo/despesa do DRE). A nova página deve
   **reusar as medidas de despesa/custo já existentes** (Despesas Diretas,
   Despesas Reembolsáveis, Custo Logística Interna/Externa, Rateio Comercial,
   Remuneração Promotores e Gestão, CMV, Verbas, Impostos) em vez de recriar
   qualquer coisa — todas já cobrem 100% das linhas de custo do DRE (linhas
   2,3,4,6,8,9,10,13,14,16).
2. **3 páginas ocultas ("v1") são drafts supersedidos** pelas 2 páginas
   visíveis atuais — não fazem parte da experiência publicada, mas ocupam
   espaço no arquivo. Confirmar com o cliente se podem ser removidas (fora do
   escopo desta auditoria — só observação; não excluir sem aprovação, regra
   do delta).
3. **Página "DRE Completo v1" tem um visual `tableEx` incompleto** (sem
   `query`/`queryState`) — parece um objeto de trabalho abandonado. Se essa
   página vier a ser reaproveitada/publicada futuramente, esse visual precisa
   ser refeito.
4. **Medidas quase-duplicadas / nomenclatura confusa**: `Valor DRE` (tabela
   `_LinhasDRE`) vs `Valor DRE 2` (tabela `_Medidas`) fazem o mesmo SWITCH por
   `Ordem`, mas a "2" inverte o sinal das deduções para uso em cascata; da
   mesma forma `Valor DRE Cascata 2` (usa `_LinhasDRE[Ordem]`) coexiste com
   `Valor Cascata DRE` (usa `dCascataDRE[Ordem]`, esta em uso ativo no
   waterfall da Visão Executiva). Os sufixos "2" sugerem iteração/rascunho —
   confirmar com o time se `Valor DRE 2` / `Valor DRE Cascata 2` ainda são
   necessários ou podem ser aposentados (não fazer sem aprovação).
5. **Duas tabelas de medida** (`_Medidas` com 34 e `_LinhasDRE` com 6) —
   arquitetura intencional (DRE dinâmico usa tabela de linhas própria como
   eixo), mas aumenta a superfície para colisão de nomes; novas medidas de
   custo devem ser adicionadas em `_Medidas`, mantendo a pasta `Despesas` ou
   `Custos` já em uso.
6. **Possível mismatch de tipo em relacionamento**: `dConta.IdConta` é
   `string`, mas `fDespesa.IdConta` e `fImpostoPago.IdConta` são `int64` — o
   relacionamento funciona (Power BI converte), porém é uma inconsistência de
   tipo entre fato e dimensão que vale documentar; `fDespesaEquipe.IdConta` já
   é `string` (consistente com a dimensão). Não corrigir sem aprovação — pode
   quebrar refresh se os dados de origem mudarem de formato.
7. **`fVerba.IdEquipe`** está com `summarizeBy: sum` (deveria ser `none`,
   como as demais colunas de chave) — resíduo de detecção automática; se um
   usuário arrastar essa coluna crua para um visual, o Power BI vai somar o
   ID por padrão. Baixo risco, mas é uma pequena inconsistência de modelagem.
8. ~~**`fRemuneracaoGestao` não tem coluna `DtReferencia`**~~ — **CORREÇÃO
   (2026-07-05, verificado no briefing): este achado estava ERRADO.** A
   tabela tem sim a coluna `DtReferencia` (tipo `date`, carregada do CSV
   `fRemuneracaoGestao.csv` com valor `2026-04-01` em todas as linhas) e o
   relacionamento `fRemuneracaoGestao_DtReferencia_dCalendario` já existe e
   está ativo em `relationships.tmdl`. A medida `[Remuneração Promotores e
   Gestão]` responde normalmente aos slicers de Ano/Mês. Não há ação
   necessária — item mantido riscado apenas para rastreabilidade do erro.
9. **Sem "Auto date/time" residual detectado** — não há tabelas ocultas
   `LocalDateTable_*` no modelo; `dCalendario` cobre todas as tabelas fato com
   `DtReferencia` (exceto a exceção do item 8). Boa prática já em uso.
10. **Sem relacionamentos bidirecionais ou inativos** — todos os
    relacionamentos são fato→dimensão, filtro único, ativos. Nenhuma
    ambiguidade de caminho múltiplo detectada.
11. **Sem violação de star schema / snowflake** — todas as dimensões são
    folhas diretamente ligadas aos fatos; nenhuma dimensão liga a outra
    dimensão. `dCascataDRE` e `_LinhasDRE[Ordem]` são tabelas desconectadas
    por design (driver de eixo para SWITCH), não uma violação.
12. **Filtros de unidade "Matriz" como padrão** em várias páginas/slicers
    (`Resultado por Equipe`, `Resultado por Equipe v1`, `DRE Completo v1`) —
    ao construir a página de Custos, confirmar se o padrão "Matriz" deve ser
    mantido ou se custos devem abrir consolidado (Grupo).

## Inventário de nomes reservados

Lista plana de todos os nomes de tabelas, colunas e medidas já em uso —
consultar antes de criar qualquer objeto novo para evitar colisão.

### Tabelas (22)
dBeneficio, dCalendario, dCentroCusto, dConta, dDepartamento,
dEntidadeJuridica, dEquipe, dUnidade, dCascataDRE, fBeneficio, fComissao,
fDespesa, fFinanceiro, fImpostoPago, fMargem, fVerba, fDespesaEquipe,
fLogisticaRateio, fRateioComercial, fRemuneracaoGestao, _Medidas, _LinhasDRE

### Colunas (por tabela)
- dBeneficio: IdBeneficio, NomeBeneficio
- dCalendario: DtCompleta, Ano, Mes, NomeMes, AnoMes, Trimestre
- dCentroCusto: IdCentroCusto, NomeCentroCusto
- dConta: IdConta, DescricaoConta
- dDepartamento: IdDepartamento, NomeDepartamento
- dEntidadeJuridica: IdEntidade, NomeEntidade
- dEquipe: IdEquipe, NomeEquipe, Canal
- dUnidade: IdUnidade, NomeUnidade
- dCascataDRE: Ordem, Passo
- fBeneficio: IdBeneficio, IdCentroCusto, IdUnidade, DtReferencia, VlrPago,
  VlrDescontado, VlrCustoEmpresa
- fComissao: IdEquipe, IdUnidade, DtReferencia, VlrBaseComissao, VlrComissao,
  VlrCMV, VlrG9, VlrFeriasRescisao, VlrINSS, VlrFGTS
- fDespesa: IdConta, IdCentroCusto, IdUnidade, DtReferencia, VlrDespesa
- fFinanceiro: IdEntidade, IdUnidade, DtReferencia, QtdTitulos, VlrTitulo,
  VlrDescFin
- fImpostoPago: IdEntidade, IdConta, DtReferencia, VlrPago
- fMargem: IdEquipe, IdDepartamento, IdUnidade, DtReferencia, VlrVenda,
  VlrCMVCustoMedio, VlrCMVBonificacao, VlrLucroCustoMedio,
  VlrCustoUltimaEntrada, VlrICMS, VlrPIS, VlrCOFINS
- fVerba: IdEquipe, IdDepartamento, DtReferencia, VlrVerba
- fDespesaEquipe: IdEquipe, IdUnidade, IdConta, TipoDespesa, DtReferencia,
  Valor
- fLogisticaRateio: IdEquipe, IdUnidade, TipoLogistica, Componente,
  DtReferencia, Valor
- fRateioComercial: IdEquipe, IdUnidade, Componente, DtReferencia, Valor
- fRemuneracaoGestao: IdEquipe, IdUnidade, Bloco, Cargo, Componente, Valor
- _Medidas: Value (coluna técnica oculta)
- _LinhasDRE: Ordem, NomeLinha

### Medidas (40)
Vendas, CMV a Custo Médio, Verbas a Receber, Impostos sobre Vendas,
Remunerações c/ Encargos Vendedores, Despesas Diretas das Equipes, Despesas
Reembolsáveis Equipes, Impostos Pagos, Juros e Descontos Financeiros,
Benefício Custo Empresa, CMV com Verbas e Impostos, Provisão de Perdas e
Inadimplências, Vendas Matriz, Vendas Filial, Vendas Total (Grupo), Margem,
% Margem, Remuneração Promotores e Gestão, Custo Logística Interna, Custo
Logística Externa, Rateio Comercial, Adm e Financeiro, Resultado Direto das
Equipes, Resultado Direto da Operação, Resultado antes IR e CSLL, Valor DRE 2,
Valor DRE Cascata 2, CMV Total, Ded. Custos até a Margem, Ded. Custos das
Equipes, Ded. Custos da Operação, Ded. Rateio, Valor Cascata DRE, Verba
Filial, Verba Matriz, Valor DRE, Valor DRE Matriz, Valor DRE Filial, Valor DRE
Grupo, % S/V (DRE Dinâmico), Cor Linha

### Páginas (5, por nome de exibição)
Visão Executiva v1 (oculta), Resultado por Equipe v1 (oculta), DRE Completo
v1 (oculta), Visão Executiva (visível, ativa), Resultado por Equipe (visível)
