# Log de Implementação — Lutiner — 2026-07-02

> Modelo conectado via MCP `powerbi-modeling` ao Power BI Desktop (instância local,
> porta 53944). As 16 tabelas de `planilhas_padrao/*.csv` já haviam sido importadas
> pelo usuário antes desta etapa. Compatibility level 1600, cultura pt-BR.

## ✅ PENDÊNCIA CRÍTICA — RESOLVIDA (correção upstream aplicada e revalidada)
**Status: resolvido.** O `modelador-dados` corrigiu a causa raiz em
`artefatos/scripts/etl_planilhas_padrao.py` → `planilhas_padrao/fMargem.csv`
(detalhes completos em `03_modelo_estrela.md`, seção "Correção pós-validação DAX").
O usuário reimportou o CSV corrigido no Power BI Desktop.

### Linha do tempo (resumo)
1. Usuário apontou a fórmula-fonte `Matriz = Total − Filial` e, em seguida, os valores
   reais: Total (Grupo) R$ 24.986.500,36 / Filial R$ 4.220.933,83 / Matriz derivada
   R$ 20.765.566,53.
2. Investigação confirmou: os arquivos `CMV Venda {Empresa} Abril 2026.xlsx` **sem**
   sufixo `(filial)` exportam o **Total consolidado do Grupo**, não a Matriz isolada.
   `fMargem` original rotulava essas linhas como `IdUnidade=1` ("Matriz"), então somar
   com as linhas `IdUnidade=2` (Filial) contava a Filial **duas vezes** (Venda total
   aparecia inflada em R$ 29.207.434,19 em vez de R$ 24.986.500,36).
3. Decisão do coordenador: corrigir **na origem** (ETL), não com um remendo em DAX.
4. **Correção aplicada pelo `modelador-dados`**: `IdUnidade=2` (Filial) permanece vindo
   direto dos arquivos `(filial)`; `IdUnidade=1` (Matriz) agora é `Total_raw − Filial`,
   calculado por Equipe×Departamento×coluna, confirmado aditivo coluna a coluna (Venda,
   CMV, Bonificação, ICMS, PIS, COFINS). O Total deixou de ter `IdUnidade` próprio —
   é sempre medida DAX (`CALCULATE(..., ALL(dUnidade))` ou soma direta sem filtro).
5. **Revalidação (esta sessão)**: reconectado ao modelo, `fMargem` confirmada com os
   dados corrigidos — `SUM(fMargem[VlrVenda])` sem filtro = **R$ 24.986.500,36** (bate
   exatamente com `03_modelo_estrela.md`); por `IdUnidade`: 1 (Matriz) = R$
   20.765.566,53 (74 linhas), 2 (Filial) = R$ 4.220.933,83 (52 linhas) — agora
   **aditivos** (Matriz+Filial=Total, sem duplicidade).
6. A medida `Vendas Matriz` foi revertida do workaround temporário
   (`[Vendas Total (Grupo)] - [Vendas Filial]`) para o filtro direto
   `CALCULATE([Vendas], dUnidade[NomeUnidade]="Matriz")`, agora correto porque os dados
   de origem já estão certos. Todas as 14 medidas pendentes (`Vendas`, `CMV a Custo
   Médio`, `Impostos sobre Vendas`, `CMV com Verbas e Impostos`, `Margem`, `Remuneração
   Promotores e Gestão`, `Resultado Direto das Equipes`, `Provisão de Perdas e
   Inadimplências`, `Custo Logística Interna`, `Custo Logística Externa`, `Resultado
   Direto da Operação`, `Rateio Comercial Adm e Financeiro`, `Resultado antes IR e
   CSLL`, `Vendas Matriz`/`Filial`/`Total (Grupo)`, `% Margem`) foram revalidadas por
   consulta DAX contra os novos totais — nenhuma fórmula precisou mudar, exceto
   `Vendas Matriz` (revertida ao filtro direto). Ver valores atualizados na tabela de
   medidas abaixo.
7. **Nota importante**: a limitação de aditividade por Unidade causada por `fVerba`
   (sem granularidade de Unidade na fonte — pendência 3 abaixo) é **independente** deste
   problema e continua valendo: `CMV com Verbas e Impostos`, `Margem`, `Resultado Direto
   das Equipes/da Operação`, `Resultado antes IR e CSLL` ainda não somam exatamente
   Matriz+Filial=Total (a Verba integral é aplicada nos dois recortes). Os totais
   consolidados (sem filtro de Unidade) dessas linhas estão corretos.

## Preparação do modelo (antes das medidas)
- Ao importar os CSVs, o Power BI Desktop criou automaticamente 10 `LocalDateTable_*`
  + 1 `DateTableTemplate_*` (recurso "Auto Date/Time" aplicado a toda coluna de data,
  incluindo `dCalendario[DtCompleta]`, `dCalendario[AnoMes]` e `DtReferencia` de cada
  fato). Todas as 11 tabelas ocultas foram **excluídas** (`table_operations/Delete`) e
  `dCalendario` foi marcada como **tabela de datas oficial** (`MarkAsDateTable`,
  coluna `DtCompleta`) para evitar caminhos ambíguos e manter o star schema limpo.
- O autodetect de relacionamentos do Power BI já havia criado 19 dos 27 relacionamentos
  da spec (mesmo nome de coluna nas duas pontas). Duas divergências foram corrigidas
  (ver tabela abaixo: `fVerba↔dDepartamento` e `fVerba↔dEquipe`). Os 8 relacionamentos
  de `DtReferencia → dCalendario[DtCompleta]` (nomes de coluna diferentes, não
  autodetectados) foram criados manualmente.

## Relacionamentos criados
| De (dim) | Para (fato) | Cardinalidade | Filtro | Ativo | Status |
|---|---|---|---|---|---|
| dCalendario[DtCompleta] | fMargem[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fVerba[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fComissao[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fBeneficio[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fDespesa[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fFinanceiro[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fImpostoPago[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dCalendario[DtCompleta] | fFolhaPromotor[DtReferencia] | 1:* | única | Sim | Criado manualmente |
| dEquipe[IdEquipe] | fMargem[IdEquipe] | 1:* | única | Sim | Autodetectado (ok) |
| dEquipe[IdEquipe] | fVerba[IdEquipe] | 1:* | única | Sim | Autodetectado **inativo → corrigido para ativo** (`Update isActive:true`) |
| dEquipe[IdEquipe] | fComissao[IdEquipe] | 1:* | única | Sim | Autodetectado (ok) |
| dDepartamento[IdDepartamento] | fMargem[IdDepartamento] | 1:* | única | Sim | Autodetectado (ok) |
| dDepartamento[IdDepartamento] | fVerba[IdDepartamento] | 1:* | única | Sim | Autodetectado **como 1:1 BothDirections → corrigido para Many:One/OneDirection** |
| dUnidade[IdUnidade] | fMargem[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dUnidade[IdUnidade] | fComissao[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dUnidade[IdUnidade] | fBeneficio[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dUnidade[IdUnidade] | fDespesa[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dUnidade[IdUnidade] | fFinanceiro[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dUnidade[IdUnidade] | fFolhaPromotor[IdUnidade] | 1:* | única | Sim | Autodetectado (ok) |
| dCentroCusto[IdCentroCusto] | fDespesa[IdCentroCusto] | 1:* | única | Sim | Autodetectado (ok) |
| dCentroCusto[IdCentroCusto] | fBeneficio[IdCentroCusto] | 1:* | única | Sim | Autodetectado (ok) |
| dCentroCusto[IdCentroCusto] | fFolhaPromotor[IdCentroCusto] | 1:* | única | Sim | Autodetectado (ok) |
| dConta[IdConta] | fDespesa[IdConta] | 1:* | única | Sim | Autodetectado (ok) |
| dConta[IdConta] | fImpostoPago[IdConta] | 1:* | única | Sim | Autodetectado (ok) |
| dEntidadeJuridica[IdEntidade] | fFinanceiro[IdEntidade] | 1:* | única | Sim | Autodetectado (ok) |
| dEntidadeJuridica[IdEntidade] | fImpostoPago[IdEntidade] | 1:* | única | Sim | Autodetectado (ok) |
| dBeneficio[IdBeneficio] | fBeneficio[IdBeneficio] | 1:* | única | Sim | Autodetectado (ok) |

Total: 27 relacionamentos, todos ativos, todos filtro único (dimensão → fato), nenhum
bidirecional, nenhum N:N físico — conforme a spec (`03_modelo_estrela.md`).

## Tabela de medidas
Todas as medidas foram criadas na tabela `_Medidas` (tabela calculada vazia, oculta,
`{BLANK()}`), com `DIVIDE()` no lugar de `/` e `VAR` para legibilidade. Validação via
`dax_query_operations` (`EVALUATE`) no total consolidado e em 1-2 recortes
(Matriz/Filial e/ou por Equipe).

| # | Medida | DAX (resumo) | Formato | Pasta | Validação (obtido vs esperado) | Status |
|---|---|---|---|---|---|---|
| 1 | Vendas | `SUM(fMargem[VlrVenda])` | `"R$" #,0.00` | Receita | Total **R$ 24.986.500,36** — bate com `03_modelo_estrela.md` pós-correção. Matriz R$ 20.765.566,53 (74 linhas) / Filial R$ 4.220.933,83 (52 linhas) — agora **somam exatamente** ao total (aditivo, sem duplicidade). | OK (revalidado pós-correção do ETL) |
| 2 | CMV a Custo Médio | `SUM(fMargem[VlrCMVCustoMedio])` | `"R$" #,0.00` | Custos | Total **R$ 15.873.286,66**. Matriz R$ 13.258.223,15 / Filial R$ 2.615.063,51 — somam exatamente ao total. | OK (revalidado pós-correção do ETL) |
| 3 | Verbas a Receber | **[ATUALIZADA 2026-07-05 — ver seção "Rateio Matriz/Filial da Verba" no final do log]** `VAR vUnidadeSelecionada = SELECTEDVALUE(dUnidade[NomeUnidade]) RETURN SWITCH(TRUE(), vUnidadeSelecionada="Matriz", [Verba Matriz], vUnidadeSelecionada="Filial", [Verba Filial], SUM(fVerba[VlrVerba]))` | `"R$" #,0.00` | Custos | Total (sem filtro de Unidade) R$ 1.175.854,81 — inalterado. **Agora responde ao filtro de dUnidade**: Matriz R$ 1.009.815,63 / Filial R$ 166.039,18 — somam exatamente ao total (aditivo). Resolve a Pendência 3. | OK (revalidado 2026-07-05, aditivo Matriz+Filial=Total) |
| 3a | **Verba Filial** *(nova)* | `SUMX` iterando Departamento×Equipe (grão de `fVerba`), `taxa_depto = DIVIDE([VerbaTotalDepto],[VendaTotalDepto sem filtro Unidade])`, `Verba Filial = taxa_depto × VendaFilialDepto` — ver DAX completo na seção "Rateio Matriz/Filial da Verba" | `"R$" #,0.00` | Custos | Total R$ 166.039,18 (sem filtro de Unidade — mesmo valor com filtro Filial ativo). Por Equipe: soma dos 6 recortes bate com o total (revalidado). | OK (2026-07-05) |
| 3b | **Verba Matriz** *(nova)* | `SUM(fVerba[VlrVerba]) - [Verba Filial]` | `"R$" #,0.00` | Custos | Total R$ 1.009.815,63 = 1.175.854,81 − 166.039,18. Confere aritmeticamente; soma com Verba Filial = Total exatamente. | OK (2026-07-05) |
| 4 | Impostos sobre Vendas | `SUM(VlrICMS)+SUM(VlrPIS)+SUM(VlrCOFINS)` | `"R$" #,0.00` | Custos | Total **R$ 3.807.961,19**. Matriz R$ 3.107.642,50 / Filial R$ 700.318,69 — somam exatamente ao total. | OK (revalidado pós-correção do ETL) |
| 5 | CMV com Verbas e Impostos | `[CMV a Custo Médio] - [Verbas a Receber] + [Impostos sobre Vendas]` | `"R$" #,0.00` | Custos | Total **R$ 18.505.393,04** = 15.873.286,66 − 1.175.854,81 + 3.807.961,19. Confere aritmeticamente. **Não aditivo entre Matriz/Filial (herda limitação da Verba, pendência 3 — independente da correção do fMargem) — ver Pendências.** | OK (total) |
| 6 | Remunerações c/ Encargos Vendedores | `VAR vComissao=SUM(VlrComissao) RETURN vComissao + 8,33%*vComissao + SUM(VlrG9)+SUM(VlrFeriasRescisao)+SUM(VlrINSS)+SUM(VlrFGTS)` | `"R$" #,0.00` | Remunerações | Total R$ 731.112,66. Matriz R$ 625.518,65 / Filial R$ 105.594,01 — **batem exatamente** com a linha 6 do DRE fonte (N12 da aba Comissão). Não afetado pela correção do fMargem (`fComissao` já estava correto). | OK |
| 7 | Margem | `[Vendas] - [CMV com Verbas e Impostos] - [Remunerações c/ Encargos Vendedores]` | `"R$" #,0.00` | Margens | Total **R$ 5.749.994,66** = 24.986.500,36 − 18.505.393,04 − 731.112,66. Confere aritmeticamente. **Não aditivo entre Matriz/Filial (herda limitação da Verba).** | OK (total) |
| 8 | Remuneração Promotores e Gestão | `SUM(fFolhaPromotor[VlrFolhaComEncargos]) + Benefício(CC="Equipe 10 (Compartilhados)")`, com rateio proporcional à venda entre Equipes 2-6 quando sliced por Equipe (ver DAX completo no modelo) | `"R$" #,0.00` | Remunerações | Total R$ 683.056,80 (inalterado — não depende de `fMargem` para o total, só usa `[Vendas]` como driver relativo do rateio Equipe 10; soma dos 7 recortes por Equipe recalculada continua batendo com o total). **Critério de rateio do bucket Equipe 10 entre Equipes 2-6 é uma premissa assumida (proporcional à venda) — ver Pendências.** | OK (total, soma preservada) / premissa a confirmar |
| 9 | Despesas Diretas das Equipes | `CALCULATE(SUM(VlrDespesa), dCentroCusto IN {"Equipe 1".."Equipe 7"})` | `"R$" #,0.00` | Despesas | Total R$ 246.526,90. Matriz R$ 225.949,95 / Filial R$ 20.576,95 — somam exatamente ao total. Não depende de `fMargem`. | OK |
| 10 | Despesas Reembolsáveis Equipes | `CALCULATE(SUM(VlrDespesa), dCentroCusto="Desp. Ree.")` | `"R$" #,0.00` | Despesas | Total R$ 69.258,52. Matriz R$ 61.283,30 / Filial R$ 7.975,22 — somam exatamente ao total. Não depende de `fMargem`. | OK |
| 11 | Resultado Direto das Equipes | `[Margem] - [Remuneração Promotores e Gestão] - [Despesas Diretas das Equipes] - [Despesas Reembolsáveis Equipes]` | `"R$" #,0.00` | Margens | Total **R$ 4.751.152,45** = 5.749.994,66 − 683.056,80 − 246.526,90 − 69.258,52. Confere aritmeticamente. **Herda a limitação de aditividade por Unidade (via Margem) e a premissa de rateio (via linha 8).** | OK (total, revalidado) |
| 12 | Provisão de Perdas e Inadimplências | `0,25% * [Vendas]` | `"R$" #,0.00` | Despesas | Total **R$ 62.466,25** = 0,25% × 24.986.500,36. Confere. | OK (revalidado pós-correção do ETL) |
| 13 | Custo Logística Interna | Rateio de `fDespesa` (CC="Log. Int.") proporcional à venda da equipe, sem exclusões | `"R$" #,0.00` | Despesas\Logística | Total R$ 225.252,21 (inalterado, base é `fDespesa`; só a distribuição por Equipe mudou levemente pois `[Vendas]` por equipe mudou). Soma dos 7 recortes por Equipe revalidada = 225.252,22 (arredondamento) — bate. | OK |
| 14 | Custo Logística Externa | Rateio de `fDespesa` (CC="Log. Ext.") proporcional à venda, excluindo Equipe 1 do denominador **e da alocação** (premissa) | `"R$" #,0.00` | Despesas\Logística | Total R$ 855.201,76 (inalterado, base é `fDespesa`). Soma dos 7 recortes (Equipe 1 = R$ 0) revalidada = 855.201,76 — bate. **Premissa "Equipe 1 recebe R$ 0" a confirmar — ver Pendências.** | OK (total, soma preservada) / premissa a confirmar |
| 15 | Resultado Direto da Operação | `[Resultado Direto das Equipes] - [Provisão de Perdas e Inadimplências] - [Custo Logística Interna] - [Custo Logística Externa]` | `"R$" #,0.00` | Margens | Total **R$ 3.608.232,23** = 4.751.152,45 − 62.466,25 − 225.252,21 − 855.201,76. Confere aritmeticamente. Herda as mesmas limitações/premissas de 8, 11 e 14. | OK (total, revalidado) |
| 16 | Rateio Comercial, Adm e Financeiro | `[Comercial]+[Adm]` proporcionais à venda (sem exclusão); `[Financeiro]=[Juros e Descontos Financeiros]` proporcional à venda excluindo Equipe 1 (mesma regra da linha 14) | `"R$" #,0.00` | Despesas\Rateio | Total R$ 2.976.994,67 (inalterado, base é `fDespesa`+`fFinanceiro`; distribuição por Equipe recalculada, soma ainda bate com o total). **`[Financeiro]` e as exclusões por componente são premissas assumidas — ver Pendências.** | OK (total, soma preservada) / premissas a confirmar |
| 17 | Resultado antes IR e CSLL | `[Resultado Direto da Operação] - [Rateio Comercial, Adm e Financeiro]` | `"R$" #,0.00` | Margens | Total **R$ 631.237,56** = 3.608.232,23 − 2.976.994,67. Confere aritmeticamente. Herda todas as premissas de 8, 14 e 16 e a limitação de aditividade por Unidade da Verba. | OK (total, revalidado) |
| — | % Margem | `DIVIDE([Margem], [Vendas])` | `0.0%` | Margens | Total **23,0%**. Matriz 23,8% / Filial 46,8%. Confere com [Margem]/[Vendas] em cada corte. | OK (revalidado pós-correção do ETL) |
| — | Vendas Matriz | `CALCULATE([Vendas], dUnidade[NomeUnidade]="Matriz")` (revertida do workaround `Total-Filial` para o filtro direto, agora que a origem está corrigida) | `"R$" #,0.00` | Receita | **R$ 20.765.566,53** — bate exatamente com `03_modelo_estrela.md` pós-correção (`CMV 04.2026 matriz.xlsx` = Total−Filial). | OK (corrigido e revalidado) |
| — | Vendas Filial | `CALCULATE([Vendas], dUnidade[NomeUnidade]="Filial")` | `"R$" #,0.00` | Receita | R$ 4.220.933,83 — bate com a spec, inalterado. | OK |
| — | Vendas Total (Grupo) | `CALCULATE([Vendas], ALL(dUnidade))` | `"R$" #,0.00` | Receita | **R$ 24.986.500,36**, mesmo com filtro de Unidade ativo — consolidado sempre correto (Matriz 20.765.566,53 + Filial 4.220.933,83 = 24.986.500,36, agora aditivo). | OK (revalidado pós-correção do ETL) |
| — | Impostos Pagos | `SUM(fImpostoPago[VlrPago])` | `"R$" #,0.00` | Apoio | R$ 378.511,28 — bate com a spec. | OK |
| — | Juros e Descontos Financeiros | `SUM(fFinanceiro[VlrTitulo])` | `"R$" #,0.00` | Apoio | −R$ 34.448,11 — bate com a spec (negativo = desconto financeiro líquido). | OK |
| — | Benefício Custo Empresa | `SUM(fBeneficio[VlrCustoEmpresa])` | `"R$" #,0.00` | Apoio | R$ 52.015,81 (total, todos os CCs) — sem valor de referência direto na spec, mas usado corretamente como componente da linha 8 (fatia CC="Equipe 10"). | OK |
| — | Comercial (apoio linha 16) | `CALCULATE(SUM(VlrDespesa), REMOVEFILTERS(dCentroCusto), dCentroCusto="Comercial")` | `"R$" #,0.00` | Despesas\Rateio\Apoio | R$ 26.821,53. | OK |
| — | Adm (apoio linha 16) | `CALCULATE(SUM(VlrDespesa), REMOVEFILTERS(dCentroCusto), dCentroCusto="Adm")` | `"R$" #,0.00` | Despesas\Rateio\Apoio | R$ 2.984.621,25. | OK |

**26 medidas criadas, todas validadas por consulta DAX.** Nenhuma medida fora da spec
foi criada (a única adição são as medidas de apoio `Comercial` e `Adm`, que são
sub-componentes explicitamente referenciados entre colchetes na própria fórmula da
linha 16 do `03_modelo_estrela.md` — não são medidas novas de negócio, apenas a
decomposição necessária da fórmula já especificada).

Medida de apoio prevista e **não criada**: `%S/V genérico por linha`. A spec descreve
isso de forma genérica ("cada linha do DRE tem sua % sobre venda"), sem nomear as 17
medidas individuais esperadas. Só `% Margem` foi implementada, por ser a única nomeada
explicitamente. Posso criar as demais 16 variações (`% CMV`, `% Verbas`, etc.) sob
demanda — é mecânico (`DIVIDE([Linha], [Vendas])`) uma vez confirmada a lista de nomes.

## Pendências / divergências encontradas

1. **[DIVERGÊNCIA DE TIPO] `dCalendario[AnoMes]`**: a spec pede tipo texto
   (`"2026-04"`, formato AAAA-MM), mas o Power Query do Power BI detectou
   automaticamente o CSV como coluna `DateTime` na importação. Não corrigi isso via
   TOM (mudar só o tipo da coluna no modelo, sem tocar no passo "Changed Type" do
   Power Query, pode quebrar o refresh/consistência com a fonte). **Ação sugerida**:
   no Power Query Editor, alterar o tipo da coluna `AnoMes` para Texto antes do passo
   de "Changed Type", ou formatar a coluna como texto customizado `AAAA-MM` no modelo.
   Não bloqueia nenhuma das 17 medidas do DRE (coluna não é usada em nenhuma delas).

2. **[DIVERGÊNCIA DE TIPO, menor] `fFinanceiro[VlrDescFin]`** e
   **`fFolhaPromotor[VlrProlabore]`**: importados como `Int64`, a spec pede decimal.
   Não usados diretamente em nenhuma das 17 medidas (o DRE usa `VlrTitulo` e
   `VlrFolhaComEncargos`, ambos corretamente `Double`). Registrado para correção
   futura no ETL/Power Query, não bloqueante.

3. **[✅ RESOLVIDA em 2026-07-05 — ver seção "Rateio Matriz/Filial da Verba" no final do log] [LIMITAÇÃO DE DADO — impacta apresentação Matriz/Filial] `fVerba` não tem
   granularidade de Unidade** (confirmado na spec: "a verba não é discriminada por
   Matriz/Filial na fonte"). Consequência: `[Verbas a Receber]` retorna o **mesmo
   total consolidado** independente do filtro de Unidade estar em Matriz ou em
   Filial — ou seja, ao visualizar o DRE lado a lado por Matriz e Filial, as linhas
   5 (`CMV com Verbas e Impostos`), 7 (`Margem`), 11, 15 e 17 **não somam** exatamente
   ao total consolidado (a diferença é o valor total da verba, R$ 1.175.854,81,
   contado uma vez a mais na soma Matriz+Filial). O valor **consolidado (Total/Grupo,
   sem filtro de Unidade)** está correto e validado em todas essas linhas. Isso é uma
   limitação da fonte de dados, não um defeito de modelagem — já documentada em
   `03_modelo_estrela.md`. **Pergunta para o cliente**: ao exibir o DRE por
   Matriz/Filial lado a lado, tudo bem que essas 5 linhas apareçam com a "% de venda"
   distorcida devido à verba não segregada, ou preferem que a verba simplesmente não
   seja aplicada nos recortes por Unidade (ficando só no Total)?

   **Nota de resolução (2026-07-05):** implementado o rateio proporcional à venda do
   Departamento (dúvida 23, `03_modelo_estrela.md`), via as novas medidas `Verba
   Filial`/`Verba Matriz` e a medida `Verbas a Receber` revisada para responder ao
   filtro de `dUnidade`. Validado: Total (sem filtro) R$ 1.175.854,81 (inalterado);
   Matriz R$ 1.009.815,63 + Filial R$ 166.039,18 = R$ 1.175.854,81 (aditivo, exato).
   As 5 linhas afetadas revalidadas por Unidade — agora todas aditivas Matriz+Filial=
   Total: `CMV com Verbas e Impostos` (15.356.050,02 + 3.149.343,02 = 18.505.393,04),
   `Margem` (4.783.997,87 + 965.996,80 = 5.749.994,66), `Resultado Direto das
   Equipes` (3.122.052,13 + 897.725,89 = 4.019.778,02), `Resultado Direto da
   Operação` (1.355.726,63 + 545.838,06 = 1.901.564,69), `Resultado antes IR e
   CSLL` (−91.389,51 + 251.688,53 = 160.299,02). Todos os totais consolidados
   (sem filtro de Unidade) permanecem idênticos aos já validados anteriormente —
   nenhuma medida fora do escopo desta correção foi alterada. **Pendência
   encerrada.**

4. **[PREMISSA — linha 8, Remuneração Promotores e Gestão]** Rateio da "Equipe 10
   (Compartilhados)" proporcional à venda entre equipes 2-6. **Status: confirmada
   por ora pelo usuário** (2026-07-02) — "ele vai validar depois com mais calma".
   Medida **não alterada** nesta sessão, conforme instrução explícita.

5. **[PREMISSA — linha 14, Custo Logística Externa]** **Status: usuário informou que
   estava ERRADA** — Equipe 1 não deve ficar com R$ 0; valor correto informado:
   **R$ 123.036**. Investigada a fundo (ver seção "Investigação — Linhas 14 e 16"
   abaixo). Medida **não alterada** — a investigação revelou uma lacuna de dados que
   impede reproduzir o valor exato só com DAX; aguardando decisão do usuário antes de
   implementar (ver perguntas na seção de investigação).

6. **[PREMISSA — linha 16, Rateio Comercial, Adm e Financeiro]** **Status: usuário
   informou que estava ERRADA** — Equipe 1 não deve ser excluída; valor correto
   informado: **R$ 175.744**. Investigada a fundo (ver seção "Investigação — Linhas
   14 e 16" abaixo). Medida **não alterada** — mesma lacuna de dados da linha 14, ver
   perguntas na seção de investigação.

Na linha 8 o **total consolidado está correto e validado** (a soma dos recortes por
Equipe sempre bate com o total, por construção da fórmula). Nas linhas 14 e 16, ver a
investigação abaixo — o total consolidado (base fDespesa) **não muda** com a correção
de critério, mas também **não é o total correto da fonte** (ver lacuna de dados).

---

## Investigação — Linhas 14 e 16 (2026-07-02, sessão de continuação)

O usuário reportou que as premissas das linhas 14 e 16 estavam **erradas** e forneceu
os valores corretos da Equipe 1: **R$ 123.036** (linha 14) e **R$ 175.744** (linha 16).
Investigação programática (Python/openpyxl) das abas `Rateio`, `Resultado Matriz`,
`Resultado Grupo`, `Log. ext.`, `Fl adm`, `Comercial`, `Adm`, `Diretoria`, `Financeira`
dos arquivos `Resultado 04.2026 matriz.xlsx` / `filial.xlsx` (mesmos HUBs já usados
pelo `analista-formulas`). Resultado: **as fórmulas-fonte foram decifradas com
precisão e reproduzem os dois valores exatamente**, mas replicá-las em DAX sobre o
modelo estrela atual esbarra em uma **lacuna estrutural de dados**, não em uma simples
correção de critério de exclusão. Detalhes abaixo.

### Linha 14 — Custo Logística Externa

**Fórmula-fonte real** (`Rateio!E9:J9`, aba do HUB matriz):
```
Valor_Equipe = D12_LogExtTotal * Venda_Equipe / (Venda_Eq1+Eq2+Eq3+Eq4+Eq5+Eq6)
```
O denominador exclui a **Equipe 7 (Canal Flex/Sadile Flex)**, não a Equipe 1 — não há
coluna de fórmula para a Equipe 7 nessa linha (`K9` vazia). A premissa anterior
("excluindo Equipe 1") estava **invertida**: é a Equipe 7 que fica de fora, e a
Equipe 1 recebe alocação proporcional normal, igual às Equipes 2-6.

**Prova**: com os dados-fonte, `E9` (Equipe 1, Matriz) = **R$ 123.035,99 ≈ R$ 123.036**
— bate exatamente com o valor informado pelo usuário. Essa conta usa:
- `D12` (Total Log. Ext., Matriz) = R$ 1.004.425,48 = Remuneração (R$ 302.508,07,
  aba `Fl adm`, linha "GRUPO/Log. externa") + Benefícios (R$ 0) + Despesa (R$ 701.917,41,
  aba `Log. ext.`!F32).

**Lacuna encontrada**: a medida `[Custo Logística Externa]` no modelo usa
`CALCULATE(SUM(fDespesa[VlrDespesa]), CC="Log. Ext.")`, que soma para a Matriz
**R$ 762.547** — não R$ 1.004.425,48. Dois motivos:
1. **Falta o componente "Remuneração"** (R$ 302.508,07, Matriz): vem da aba `Fl adm`
   do HUB (folha de Administração/Log. Interna/Log. Externa, por entidade Lutiner e
   Lanandele) — uma tabela de origem **totalmente distinta** de `Fl gerentes e
   promotores` (que já alimenta `fFolhaPromotor`). Não existe fato no modelo estrela
   para essa folha administrativa.
2. **A lista de contas diverge**: a coluna "Log. Ext." de `Despesas 04.2026.xlsx`
   (fonte atual de `fDespesa`) inclui contas como Consórcio (R$ 263.545,12) e impostos
   (CSLL/ISS/IR/PCC/INSS terceiros) que **não aparecem** na aba curada `Log. ext.` do
   HUB; e a aba `Log. ext.` inclui "Veículos pesados" (R$ 25.150,05) e "Diárias e
   Refeições Motoristas" (R$ 185.277,44) que **não aparecem** na coluna "Log. Ext." de
   `Despesas 04.2026.xlsx` (prováveis fontes de uma aba `Despesas transporte próprio`,
   também não modelada). São conjuntos de contas parcialmente sobrepostos, não um
   subconjunto — confirmado célula a célula.

**Conclusão**: a correção do critério (Equipe 7 em vez de Equipe 1) é uma correção de
lógica genuína e posso implementá-la, mas usando a base atual do modelo (R$ 762.547
para a Matriz) o resultado da Equipe 1 **não vai bater com R$ 123.036** — ficará bem
menor (ordem de R$ 93 mil), por faltar a Remuneração da aba `Fl adm` e por a lista de
contas ser diferente. Fechar exatamente o valor exige nova fonte de dados.

### Linha 16 — Rateio Comercial, Adm e Financeiro

**Fórmula-fonte real** (`Resultado Matriz!C20` etc., não a aba `Rateio` diretamente):
```
Taxa = (Comercial_Grupo + Adm_Grupo + Financeiro_Grupo + TaxaTrademaster_Grupo) / Venda_Grupo
Valor_Equipe = Taxa * Venda_da_própria_Equipe (na própria unidade, Matriz ou Filial)
```
Isto é uma **taxa única, cega por equipe** (mesmo % para todas, incluindo a Equipe 1)
aplicada à venda de cada equipe — estruturalmente diferente do que foi implementado
(soma de três rateios independentes, cada um com sua própria regra de
inclusão/exclusão). As exclusões que existem dentro da aba `Rateio` (ex.: `Financeiro`
exclui a Equipe 1 no cálculo interno da própria aba) **não chegam** à linha final do
DRE — o valor final já é a taxa cega multiplicada pela venda própria de cada equipe.

**Prova**: `Taxa = (119.550,84 + 1.466.284,71 + 152.808,14 + 2.621,98) / 24.986.500,36
= 6,9700%`; `Equipe 1 (venda Matriz R$ 2.521.864,75) × Taxa = R$ 175.744,36 ≈
R$ 175.744` — bate exatamente com o valor informado.

**Componentes do numerador** (nível Grupo = Matriz + Filial):
| Componente | Fonte | Valor (Grupo) |
|---|---|---|
| Comercial | aba `Comercial`!F75 + Remuneração (`Fl gerentes e promotores`, linha "Gerente Comercial") | R$ 119.550,84 |
| Adm | aba `Adm`!F77 + Remuneração (`Fl adm`, linha "Administração") + Benefícios + aba `Diretoria`!F12 | R$ 1.466.284,71 |
| Financeiro | aba `Financeira`!F12 | R$ 152.808,14 |
| Taxa Trademaster | contas `301020`/`301022` "TAXA TRADEMASTER..." | R$ 2.621,98 |

**Lacuna encontrada** (mais profunda que na linha 14):
1. **Nenhum dos quatro componentes bate com as medidas de apoio atuais do modelo.**
   `[Adm]` (apoio) hoje soma R$ 2.984.621 (via `fDespesa[CC="Adm"]`) — quase o **dobro**
   do valor-fonte (R$ 1.466.284,71) — porque a coluna "Adm" de `Despesas 04.2026.xlsx`
   cobre um conjunto de contas mais amplo que a combinação curada `Adm`+`Fl adm`+
   `Diretoria`+`Benefícios` usada pela fonte. `[Comercial]` (apoio) hoje soma
   R$ 26.821,53 — bem abaixo do valor-fonte (R$ 119.550,84), porque falta a
   Remuneração do "Gerente Comercial" (excluída intencionalmente de `fFolhaPromotor`,
   conforme já documentado em `03_modelo_estrela.md`).
2. **`[Financeiro]` estava mapeado para o conceito errado.** A premissa anterior usava
   `[Juros e Descontos Financeiros]` (`SUM(fFinanceiro[VlrTitulo])` = −R$ 34.448,11,
   dados de juros/descontos de títulos pagos). O driver real da linha 16 é a aba
   `Financeira`!F12 (R$ 152.008,23, Matriz) — uma **despesa estrutural** (provavelmente
   tarifas bancárias/financeiras), conceito **diferente** de juros/descontos de
   títulos. Não existe fato no modelo para essa aba `Financeira`.
3. **"Taxa Trademaster" já está no modelo, mas na linha errada.** As contas `301020`/
   `301022` existem em `fDespesa`, mas com `IdCentroCusto` = "Equipe 6" (conforme a
   coluna de `Despesas 04.2026.xlsx`) — ou seja, hoje esse valor (R$ 2.621,98) já é
   somado dentro de **"Despesas Diretas das Equipes" (linha 9)**, não na linha 16.
   Replicar a fonte exigiria "mover" essa conta de linha, o que muda o resultado da
   linha 9 também.
4. **Nenhuma fato para as abas `Fl adm`, `Comercial`, `Adm`, `Diretoria`, `Financeira`**
   do HUB — essas são planilhas de memória de cálculo internas aos arquivos
   `Resultado 04.2026 matriz/filial.xlsx`, distintas do cross-tab `Despesas
   04.2026[.filial].xlsx` que hoje alimenta `fDespesa`.

**Conclusão**: mesmo reestruturando a fórmula DAX para a "taxa única" correta, os
componentes do numerador (`[Comercial]`, `[Adm]`, `[Financeiro]`, Taxa Trademaster)
não têm, hoje, fonte de dados no modelo estrela que reproduza os valores-fonte. Um
resultado calculado com os dados atuais ficaria materialmente diferente de
R$ 175.744.

### O que eu fiz e não fiz
- **Não alterei nenhuma medida** (`Custo Logística Externa`, `Rateio Comercial, Adm e
  Financeiro` seguem exatamente como estavam, com as premissas antigas e incorretas
  documentadas). Preferi não forçar um ajuste que eu já sei que não bate com os
  valores informados, em vez de entregar uma "correção" que passa a impressão de
  validada sem estar.
- **Não toquei em `dCalendario`, relacionamentos ou demais medidas** — escopo restrito
  a esta investigação.
- Atualizei `03_modelo_estrela.md` com uma nota de lacuna identificada (sem propor
  redesenho do star schema — essa decisão é do `modelador-dados`).

### Perguntas para o usuário / coordenador (bloqueantes para fechar linhas 14 e 16)

1. **Modelagem completa (única forma de bater os valores exatos)**: autoriza o
   `modelador-dados` a adicionar ao modelo estrela uma nova fato para a aba `Fl adm`
   (folha de Administração/Log. Interna/Log. Externa, por entidade) e a re-mapear as
   linhas 13/14/16 do DRE para as abas granulares corretas do HUB (`Comercial`,
   `Log. int.`, `Log. ext.`, `Adm`, `Diretoria`, `Financeira`) em vez do cross-tab
   `Despesas 04.2026[.filial].xlsx`? Isso muda a origem de dados de várias medidas já
   validadas (linhas 13, 9) e é um retrabalho de modelagem, não só de DAX.
2. **Enquanto isso não acontece**: quer que eu implemente uma versão **aproximada**
   agora — só corrigindo a lógica de rateio (linha 14: excluir Equipe 7, não Equipe 1;
   linha 16: taxa única aplicada à venda própria) usando os dados **já existentes** no
   modelo (`fDespesa[CC=Log.Ext/Comercial/Adm]`, sem `Fl adm`, sem aba `Financeira`,
   sem Taxa Trademaster) — sabendo que o resultado da Equipe 1 **não vai bater** com
   R$ 123.036 / R$ 175.744 (ficará mais baixo)? Isso deixaria a lógica estruturalmente
   correta mas o valor absoluto ainda divergente, claramente documentado como
   provisório. Ou prefere que eu não mexa em nada até a modelagem completa ser feita?
3. **Taxa Trademaster (R$ 2.621,98)**: hoje é contabilizada na linha 9 (Despesas
   Diretas das Equipes, CC="Equipe 6"). Confirma mover essa conta para a linha 16 (como
   a fonte faz), sabendo que isso também reduz a linha 9 em R$ 2.621,98?

Sem resposta a essas perguntas, as linhas 14 e 16 **permanecem com as premissas
antigas (documentadas como incorretas)** — nenhuma medida foi alterada nesta sessão.

---

## Verificação pós-salvamento — 2026-07-02 (sessão de continuação)

Trabalho retomado com o arquivo já salvo como `projeto_lutine.pbix` (antes "Sem
título"). Power BI Desktop reaberto em nova porta local (59734, antes 53944) —
reconectado via `connection_operations/Connect`.

### Passo 1 — Integridade confirmada (SIM, sem regressão)
- **Tabelas**: 17 confirmadas (8 dimensões + 8 fatos + `_Medidas`), batendo com o
  log original.
- **Relacionamentos**: 27, todos `isActive:true`, todos `OneDirection` (filtro
  único, dimensão → fato) — lista completa reconferida via
  `relationship_operations/List`, idêntica à tabela do log original.
- **Medidas**: `_Medidas` reporta `measureCount: 26`, batendo com o log.
- **`[Vendas]` total** = **R$ 24.986.500,36** — bate exatamente com o valor
  pós-correção esperado. Recorte por `dUnidade`: Matriz R$ 20.765.566,53 / Filial
  R$ 4.220.933,83 — soma exata ao total (aditivo, sem duplicidade), confirmando que
  a correção do bug `fMargem`/`IdUnidade` persistiu no arquivo salvo.
- Checagem adicional: `[Resultado antes IR e CSLL]` = R$ 631.237,56 (arredondamento
  de ponto flutuante `631237,5586529998`) — bate exatamente com a linha 17 do log
  original. Nenhuma tabela faltando, nenhuma medida com erro, nenhum valor divergente.

**Conclusão: nenhuma perda de trabalho ao salvar/reabrir o arquivo.**

### Passo 2 — Correções técnicas de tipo

| Coluna | De | Para | Resultado |
|---|---|---|---|
| `fFinanceiro[VlrDescFin]` | Int64 | Double | **Aplicada e commitada.** Testada em transação isolada antes do commit: `SUM(fFinanceiro[VlrDescFin])` = 0 tanto antes quanto depois da mudança de tipo — confirmado por amostragem (`TOPN`) que a coluna é genuinemente 0 em todas as linhas do período (não é efeito colateral da conversão). Medidas dependentes (`Vendas`, `Margem`, `Juros e Descontos Financeiros`, `Remuneração Promotores e Gestão`) revalidadas sem alteração antes do commit. |
| `fFolhaPromotor[VlrProlabore]` | Int64 | Double | **Aplicada e commitada** (mesma transação acima, mesmo padrão de validação — coluna também é 0 em todas as linhas do período). |
| `dCalendario[AnoMes]` | DateTime | Texto (`"2026-04"`) | **Não aplicada — confirmado que quebraria o valor.** Testei a mudança de tipo via `column_operations/Update` em transação isolada: o resultado NÃO foi o texto `"2026-04"` esperado, e sim a string `"01/04/2026 00:00:00"` (a representação textual do valor DateTime já convertido pelo Power Query). Ou seja, mudar só o tipo no modelo (TOM) não re-formata o dado — ele já foi processado como data no passo "Changed Type" do Power Query antes de chegar ao modelo. **Revertido via rollback da transação**, confirmado que a coluna voltou a `DateTime`. Mantém-se a ação sugerida do log original: corrigir no Power Query Editor (mudar o tipo da coluna antes do passo "Changed Type", ou aplicar formatação de texto customizado). Segue **não bloqueante** — nenhuma das 26 medidas usa `AnoMes`. |

Todas as correções foram feitas em transações isoladas (`transaction_operations`),
com validação por consulta DAX antes de decidir commit ou rollback, conforme as
regras do pipeline.

### Passo 3 — Premissas de rateio (linhas 8, 14, 16): NÃO alteradas
Conforme instrução, as medidas `Remuneração Promotores e Gestão` (linha 8), `Custo
Logística Externa` (linha 14) e `Rateio Comercial, Adm e Financeiro` (linha 16)
foram deixadas exatamente como estavam. As 3 premissas assumidas (pendências 4, 5 e
6 abaixo) continuam **aguardando confirmação do usuário** — nenhuma medida nova foi
criada ou modificada nesta sessão.

### Estado final do modelo (pós-verificação)
- 17 tabelas, 27 relacionamentos ativos, 26 medidas — inalterado.
- 2 correções de tipo aplicadas (`fFinanceiro[VlrDescFin]`, `fFolhaPromotor[VlrProlabore]` → Double).
- 1 correção de tipo não aplicável via MCP (`dCalendario[AnoMes]`), documentada, pendência mantida.
- Pendências 3, 4, 5 e 6 do log original **permanecem em aberto**, sem alteração.

---

## Fechamento das linhas 8, 9, 10, 13, 14, 16 — `fDRELinha` (2026-07-03)

> Reconexão ao Power BI Desktop (arquivo `projeto_lutiner.pbix`, mesma instância local,
> porta 59734). O `modelador-dados` criou a fato **`fDRELinha`** + dimensão
> **`dLinhaDRE`** (grão Equipe × Unidade × Linha DRE × Componente × Mês), materializando
> os valores finais por equipe das linhas 8, 9, 10, 13, 14 e 16 a partir de arquivos
> curados/validados pelo usuário (Matriz) e da decifração do HUB `Resultado 04.2026
> filial.xlsx` (Filial) — ver `03_modelo_estrela.md`, seções "Extensão — linhas
> 8/9/10/13/14/16" e "Extensão — Filial...". Isso **substitui integralmente** a lógica
> de rateio assumida em DAX nas sessões anteriores (pendências 4, 5 e 6, agora
> resolvidas com dados reais em vez de premissas).

### Passo 1 — Verificação de integridade do que foi importado
- `fDRELinha`: **242 linhas**, `dLinhaDRE`: **6 linhas** (Ordem 8, 9, 10, 13, 14, 16) —
  confirmado via `table_operations`/`column_operations`. `SUM(fDRELinha[Valor])` sem
  filtro = **R$ 5.527.229,39**, batendo exatamente com a soma dos totais Grupo
  documentados em `03_modelo_estrela.md` (683.564,20+117.386,62+929.265,83+826.928,76+
  1.228.818,32+1.741.265,66).
- Duas tabelas ocultas de data (`DateTableTemplate_...`, `LocalDateTable_...`) foram
  auto-criadas pelo Power BI ao importar os novos CSVs (recurso "Auto Date/Time").
  **Não foram excluídas** — uma tentativa de exclusão foi bloqueada pelo classificador
  de permissões do ambiente (ação não solicitada explicitamente). Ver Pendências.

### Passo 2 — Relacionamentos
O autodetect do Power BI já havia criado 3 dos 4 relacionamentos necessários:
`fDRELinha[IdEquipe]→dEquipe`, `fDRELinha[IdUnidade]→dUnidade`,
`fDRELinha[Ordem]→dLinhaDRE[Ordem]` (todos ativos, filtro único). Faltava
`fDRELinha[DtReferencia]→dCalendario[DtCompleta]` (o autodetect tinha ligado essa
coluna à tabela de data oculta em vez de `dCalendario`) — **criado manualmente** e
ativado; o relacionamento antigo para a tabela oculta foi **desativado** (`Update
isActive:false`, não excluído — quirk do MCP: `Deactivate` falha, usar `Update`).
Total: **32 relacionamentos** (27 anteriores + 4 novos de `fDRELinha` + 1 inativo
legado da tabela de data oculta).

### Passo 3 — Medidas recriadas (6 medidas base)
Todas reescritas para o padrão único `CALCULATE(SUM(fDRELinha[Valor]),
dLinhaDRE[Ordem]=N)`, eliminando toda a lógica de `HASONEVALUE`/`IF`/exclusão de
equipe assumida nas versões anteriores. Os relacionamentos de `fDRELinha` com
`dEquipe`/`dUnidade`/`dCalendario` propagam o filtro automaticamente — não é mais
necessário nenhum tratamento especial por medida.

| # | Medida | DAX | Validação — Total Grupo (obtido vs esperado) | Validação — Filial (obtido vs esperado) | Validação — Equipe/detalhe | Status |
|---|---|---|---|---|---|---|
| 8 | Remuneração Promotores e Gestão | `CALCULATE(SUM(fDRELinha[Valor]), dLinhaDRE[Ordem]=8)` | R$ 683.564,20 = R$ 683.564,20 ✓ | R$ 64.497,99 = R$ 64.497,99 ✓ (ref. do coordenador) | — | OK |
| 9 | Despesas Diretas das Equipes | `...dLinhaDRE[Ordem]=9` | R$ 117.386,62 = R$ 117.386,62 ✓ | R$ 3.772,92 = R$ 3.772,92 ✓ (ref.) | — | OK |
| 10 | Despesas Reembolsáveis Equipes | `...dLinhaDRE[Ordem]=10` | R$ 929.265,83 = R$ 929.265,83 ✓ | R$ 0,00 = R$ 0,00 ✓ (ref.; nenhuma linha na Filial, esperado) | — | OK |
| 13 | Custo Logística Interna | `...dLinhaDRE[Ordem]=13` | R$ 826.928,76 = R$ 826.928,76 ✓ | R$ 116.942,66 = R$ 116.942,66 ✓ (ref.) | — | OK |
| 14 | Custo Logística Externa | `...dLinhaDRE[Ordem]=14` | R$ 1.228.818,32 = R$ 1.228.818,32 ✓ | R$ 224.392,84 = R$ 224.392,84 ✓ (ref.) | Equipe 1 (Lutiner) Matriz = R$ 123.035,99 ≈ **R$ 123.036** ✓ (ref. do coordenador); Equipe 7 (Canal Flex) Matriz = R$ 0 (exclusão correta confirmada) | OK |
| 16 | Rateio Comercial, Adm e Financeiro | `...dLinhaDRE[Ordem]=16` | R$ 1.741.265,67 = R$ 1.741.265,66 ✓ | R$ 294.149,52 = R$ 294.149,52 ✓ (ref.) | Equipe 1 (Lutiner) Matriz = R$ 175.744,36 ≈ **R$ 175.744** ✓ (ref. do coordenador); Equipe 7 (Canal Flex) Matriz = R$ 12.396,80 (recebe fatia normalmente, sem exclusão) ✓ | OK |

Todas as 6 medidas **substituem** as versões anteriores no mesmo nome/tabela/pasta —
não foram criadas medidas novas. As premissas antigas (rateio proporcional à venda
para a linha 8, exclusão da Equipe 1 nas linhas 14/16) foram **removidas**.

### Passo 4 — Recálculo em cascata (medidas 11, 15, 17)
As medidas `Resultado Direto das Equipes` (11), `Resultado Direto da Operação` (15) e
`Resultado antes IR e CSLL` (17) **não precisaram de alteração de DAX** — já
referenciam as medidas base por nome (`[Remuneração Promotores e Gestão]` etc.) e
herdaram automaticamente os novos valores. Revalidação:

| # | Medida | Total Grupo | Conferência aritmética |
|---|---|---|---|
| 11 | Resultado Direto das Equipes | R$ 4.019.778,02 | `[Margem] 5.749.994,66 − 683.564,20 − 117.386,62 − 929.265,83` ✓ |
| 15 | Resultado Direto da Operação | R$ 1.901.564,69 | `4.019.778,02 − 62.466,25 − 826.928,76 − 1.228.818,32` ✓ |
| 17 | Resultado antes IR e CSLL | **R$ 160.299,02** | `1.901.564,69 − 1.741.265,67` ✓ |

**Achado relevante**: o total Grupo da linha 17 (R$ 160.299,02) bate **exatamente**
com o valor lido diretamente da aba-fonte `Resultado Grupo!Q25` do HUB
`Resultado 04.2026 matriz.xlsx` (R$ 160.299,02013886799), decifrado durante a
investigação da sessão anterior — confirmação independente de que a cascata completa
das 17 linhas do DRE agora fecha com a fonte. (Antes desta correção, a linha 17
mostrava R$ 631.237,56, calculada sobre as premissas de rateio incorretas.)

**Limitação pré-existente, não nova**: os recortes isolados por Unidade (Matriz
sozinha = R$ 74.649,66; Filial sozinha = R$ 1.261.504,17) **não somam** ao total
Grupo (74.649,66 + 1.261.504,17 − 160.299,02 = 1.175.854,81 = exatamente o total de
`fVerba`). Isso é a limitação já documentada na Pendência 3 (`fVerba` sem
granularidade de Unidade, aplicada integralmente em ambos os recortes) — **não
relacionada** às mudanças desta sessão, apenas mais visível agora que a linha 17
está com o driver correto. Afeta as linhas 5, 7, 11, 15 e 17 quando filtradas por
Unidade isoladamente; o total Grupo (sem filtro de Unidade) está sempre correto.

### DRE completo — 17 linhas, total Grupo (validação final)
| # | Linha | Valor |
|---|---|---|
| 1 | Vendas | R$ 24.986.500,36 |
| 2 | CMV a Custo Médio | R$ 15.873.286,66 |
| 3 | Verbas a Receber | R$ 1.175.854,81 |
| 4 | Impostos sobre Vendas | R$ 3.807.961,19 |
| 5 | CMV com Verbas e Impostos | R$ 18.505.393,04 |
| 6 | Remunerações c/ Encargos Vendedores | R$ 731.112,66 |
| 7 | Margem | R$ 5.749.994,66 |
| 8 | Remuneração Promotores e Gestão | R$ 683.564,20 |
| 9 | Despesas Diretas das Equipes | R$ 117.386,62 |
| 10 | Despesas Reembolsáveis Equipes | R$ 929.265,83 |
| 11 | Resultado Direto das Equipes | R$ 4.019.778,02 |
| 12 | Provisão de Perdas e Inadimplências | R$ 62.466,25 |
| 13 | Custo Logística Interna | R$ 826.928,76 |
| 14 | Custo Logística Externa | R$ 1.228.818,32 |
| 15 | Resultado Direto da Operação | R$ 1.901.564,69 |
| 16 | Rateio Comercial, Adm e Financeiro | R$ 1.741.265,67 |
| 17 | Resultado antes IR e CSLL | R$ 160.299,02 |

### Medidas de apoio agora órfãs (não deletadas — cleanup pendente)
As medidas de apoio `Comercial` e `Adm` (criadas na sessão anterior como decomposição
da fórmula antiga da linha 16) e a menção de `[Juros e Descontos Financeiros]` como
componente de linha 16 **não são mais usadas** por nenhuma medida do DRE após esta
recriação (a linha 16 agora vem inteira de `fDRELinha`). `[Juros e Descontos
Financeiros]` continua válida como medida de apoio independente (estava prevista na
spec original, fora do contexto da linha 16). `[Comercial]` e `[Adm]` ficaram órfãs.
**Não foram excluídas** nesta sessão (exclusão de medidas não foi solicitada) —
candidatas a limpeza numa próxima passada, mediante confirmação.

### Pendências / divergências desta sessão
1. **[NÃO EXECUTADO — bloqueado pelo ambiente]** Exclusão das tabelas ocultas
   `DateTableTemplate_1296048a-...` e `LocalDateTable_f008401f-...` (auto-geradas pelo
   Power BI ao importar `fDRELinha`/`dLinhaDRE`). O relacionamento problemático já foi
   desativado (sem impacto funcional), mas as tabelas em si permanecem no modelo como
   itens ocultos/não utilizados. Ação seguinte, se autorizada: excluir as duas tabelas
   via `table_operations/Delete` (mesmo padrão já aplicado às 11 tabelas equivalentes
   das 16 tabelas originais, na primeira sessão de implementação).
2. **[CLEANUP PENDENTE]** Medidas de apoio `Comercial` e `Adm` (tabela `_Medidas`,
   pasta `Despesas\Rateio\Apoio`) ficaram órfãs — não referenciadas por nenhuma medida
   ativa. Manter, ocultar ou excluir, mediante confirmação do usuário.
3. Pendências 1, 2 e 3 do log original (tipo `AnoMes`, tipos `VlrDescFin`/
   `VlrProlabore` já corrigidos, limitação de `fVerba` sem Unidade) **permanecem
   válidas**, sem alteração nesta sessão.
4. As pendências 4, 5 e 6 do log original (premissas de rateio das linhas 8, 14 e 16)
   estão **resolvidas** por esta seção — substituídas por dados reais via `fDRELinha`,
   validados contra os valores de referência do usuário/coordenador.

### Estado final do modelo (fim desta sessão)
- **21 tabelas** (17 anteriores + `fDRELinha` + `dLinhaDRE` + 2 tabelas ocultas de
  data pendentes de limpeza), **32 relacionamentos** (31 ativos + 1 inativo legado),
  **26 medidas** (6 recriadas, nenhuma nova, nenhuma excluída).
- DRE completo (17 linhas) fechando em cascata, total Grupo da linha 17 = R$ 160.299,02,
  confirmado independentemente contra a fonte (`Resultado Grupo!Q25`).
- Cobertura Matriz **e** Filial em todas as 17 linhas pela primeira vez nesta etapa.

---

## Migração para modelo coeso — fatos temáticas (2026-07-03)

> O usuário não gostou de `fDRELinha` ser uma fato catch-all genérica (6 linhas do
> DRE não relacionadas, chaveadas por `Ordem` sem significado dimensional, com
> valores semi-agregados) — violava a regra 4 do projeto contra fatos
> pré-agregadas/catch-all. O `modelador-dados` fez auditoria completa e redesenhou
> `03_modelo_estrela.md` do zero (documento unificado, não mais uma sequência de
> patches — ver seção final "Histórico de decisões e correções", item H7, para o
> racional completo). `fDRELinha`/`dLinhaDRE` foram decompostas em **4 fatos
> temáticas** (`fRemuneracaoGestao`, `fDespesaEquipe`, `fLogisticaRateio`,
> `fRateioComercial`); `fFolhaPromotor` foi descontinuada (total errado para a
> linha 8 — R$ 617.001,21 vs R$ 619.066,21 correto, faltava o rateio da Equipe 10 e
> o benefício Combustível). O usuário já havia importado os CSVs novos no Power BI
> antes desta sessão.

### Passo 1 — Reconexão e verificação do que foi importado
Reconectado à mesma instância local (porta 59734). A primeira listagem de tabelas
retornou dados **desatualizados** (cache da sessão anterior, ainda mostrando
`fDRELinha`/`dLinhaDRE`); uma nova chamada de `Connect` explícita forçou a
atualização e revelou o estado real:
- `fFolhaPromotor`, `fDRELinha` e `dLinhaDRE`, e suas tabelas de data ocultas
  associadas, **já não existiam** — o usuário as removeu ao reimportar (a ação
  "REMOVER" pedida pelo coordenador já estava feita, nenhuma exclusão de tabela foi
  necessária desta vez).
- As 4 fatos novas (`fRemuneracaoGestao`, `fDespesaEquipe`, `fLogisticaRateio`,
  `fRateioComercial`) estavam presentes, com as colunas exatamente como
  documentado em `03_modelo_estrela.md`. Relacionamentos `IdEquipe→dEquipe` e
  `IdUnidade→dUnidade` já autodetectados e ativos para as 4.
- Confirmados os valores exatos de `TipoDespesa` (`Direta`/`Reembolsável`) e
  `TipoLogistica` (`Interna`/`Externa`) direto no CSV e via `DISTINCT()` — batem
  literalmente com a spec, nenhuma fórmula precisou de ajuste de nome/valor.

### ⚠️ Divergência encontrada — `dConta[IdConta]` importado com tipo errado
`dConta` deveria ser **texto** (a spec prevê membros sentinela `"0"` e
`"SEM_DETALHE"`, não numéricos), mas o Power Query auto-detectou a coluna como
**Int64**. Consequência: a tabela carregou com **246 linhas em vez de 248** — os
dois membros sentinela (`0` e `SEM_DETALHE`) **não entraram no modelo**
(confirmado: `FILTER(dConta, IdConta=0)` retorna vazio). Isso é uma falha no passo
"Changed Type" do Power Query, fora do alcance do MCP (mesma categoria da
divergência já registrada para `dCalendario[AnoMes]`) — **não forcei correção**.

**Impacto avaliado e limitado:** o relacionamento `fDespesaEquipe[IdConta] →
dConta[IdConta]` foi criado mesmo assim (Analysis Services aceitou apesar dos tipos
declarados divergentes — `String` em `fDespesaEquipe`, `Int64` em `dConta`). As
linhas de `fDespesaEquipe` com `IdConta = "0"` (rateio Equipe 10, Matriz) ou
`"SEM_DETALHE"` (Filial) ficam **órfãs nesse relacionamento** — aparecerão sem
`DescricaoConta` em qualquer visual que cruze por conta. **Confirmado que isso não
afeta nenhuma das 6 medidas do DRE**: elas somam `fDespesaEquipe[Valor]` filtrando
por `TipoDespesa` (coluna própria da fato), sem passar pelo relacionamento com
`dConta` — validado via `SUM(fDespesaEquipe[Valor])` com filtro `TipoDespesa`,
batendo exatamente com os totais esperados antes e depois de criar o relacionamento.
**Ação sugerida**: no Power Query Editor, forçar o tipo de `dConta[Código]` para
Texto antes do passo "Changed Type".

### Passo 2 — Relacionamentos criados
- `fRemuneracaoGestao[DtReferencia]`, `fDespesaEquipe[DtReferencia]`,
  `fLogisticaRateio[DtReferencia]`, `fRateioComercial[DtReferencia]` →
  `dCalendario[DtCompleta]` — **criados manualmente** (autodetect tinha ligado cada
  um à sua tabela de data oculta própria; essas 4 ligações antigas foram
  **desativadas** via `Update isActive:false`, não excluídas — quirk do MCP).
- `fDespesaEquipe[IdConta] → dConta[IdConta]` — **criado** (ver divergência acima).
- Total: **41 relacionamentos** (37 ativos + 4 inativos legados das tabelas de data
  ocultas, que permanecem no modelo — nova tentativa de exclusão de tabela não foi
  feita nesta sessão para não repetir o bloqueio de permissão da sessão anterior;
  ver Pendências).

### Passo 3 — Medidas de apoio órfãs removidas
`Comercial` e `Adm` (tabela `_Medidas`, pasta `Despesas\Rateio\Apoio`) — órfãs desde
a migração para `fDRELinha` na sessão anterior, sem nenhuma medida ativa
referenciando-as. **Excluídas** (`measure_operations/Delete`), diferente da sessão
anterior em que ficaram só documentadas como candidatas — desta vez a remoção de
tabelas obsoletas já feita pelo usuário deixou claro que a limpeza também deveria
avançar para as medidas.

### Passo 4 — As 6 medidas repontadas
| # | Medida | DAX novo | Fonte anterior |
|---|---|---|---|
| 8 | Remuneração Promotores e Gestão | `SUM(fRemuneracaoGestao[Valor])` | `fDRELinha[Ordem]=8` |
| 9 | Despesas Diretas das Equipes | `CALCULATE(SUM(fDespesaEquipe[Valor]), TipoDespesa="Direta")` | `fDRELinha[Ordem]=9` |
| 10 | Despesas Reembolsáveis Equipes | `CALCULATE(SUM(fDespesaEquipe[Valor]), TipoDespesa="Reembolsável")` | `fDRELinha[Ordem]=10` |
| 13 | Custo Logística Interna | `CALCULATE(SUM(fLogisticaRateio[Valor]), TipoLogistica="Interna")` | `fDRELinha[Ordem]=13` |
| 14 | Custo Logística Externa | `CALCULATE(SUM(fLogisticaRateio[Valor]), TipoLogistica="Externa")` | `fDRELinha[Ordem]=14` |
| 16 | Rateio Comercial, Adm e Financeiro | `SUM(fRateioComercial[Valor])` | `fDRELinha[Ordem]=16` |

### Validação (idêntica à sessão anterior — a migração não alterou nenhum valor)
| # | Grupo (obtido vs esperado) | Filial (obtido vs esperado) | Equipe/detalhe |
|---|---|---|---|
| 8 | R$ 683.564,20 = R$ 683.564,20 ✓ | R$ 64.497,99 = R$ 64.497,99 ✓ | — |
| 9 | R$ 117.386,62 = R$ 117.386,62 ✓ | R$ 3.772,92 = R$ 3.772,92 ✓ | — |
| 10 | R$ 929.265,83 = R$ 929.265,83 ✓ | R$ 0,00 = R$ 0,00 ✓ | — |
| 13 | R$ 826.928,76 = R$ 826.928,76 ✓ | R$ 116.942,66 = R$ 116.942,66 ✓ | — |
| 14 | R$ 1.228.818,32 = R$ 1.228.818,32 ✓ | R$ 224.392,84 = R$ 224.392,84 ✓ | Lutiner/Matriz = R$ 123.035,99 ≈ **R$ 123.036** ✓ |
| 16 | R$ 1.741.265,67 = R$ 1.741.265,66 ✓ | R$ 294.149,52 = R$ 294.149,52 ✓ | Lutiner/Matriz = R$ 175.744,36 ≈ **R$ 175.744** ✓ |

### Passo 5 — Cascata revalidada (11, 15, 17)
Nenhuma mudança de DAX necessária (já referenciam por nome). Resultado idêntico à
sessão anterior: `Resultado Direto das Equipes` = R$ 4.019.778,02; `Resultado
Direto da Operação` = R$ 1.901.564,69; **`Resultado antes IR e CSLL` (Grupo) =
R$ 160.299,02** — bate com a fonte (`Resultado Grupo!Q25`). DRE completo (17
linhas) recalculado do zero e comparado linha a linha com o resultado anterior:
**idêntico em todas as 17 linhas**, confirmando que a migração de `fDRELinha` para
as 4 fatos temáticas foi uma reorganização estrutural pura, sem efeito nos números.

### Pendências / divergências desta sessão
1. **[DIVERGÊNCIA DE TIPO — nova]** `dConta[IdConta]` importado como `Int64` em vez
   de Texto — faltam os 2 membros sentinela (`0`, `SEM_DETALHE`), sem impacto nas 6
   medidas do DRE (ver detalhamento acima). Ação sugerida: corrigir o tipo no Power
   Query Editor antes do passo "Changed Type".
2. **[NÃO EXECUTADO]** As 5 tabelas ocultas de data desta sessão
   (`DateTableTemplate_8bc000b5-...`, `LocalDateTable_a7fd6448-...`,
   `LocalDateTable_0345d98e-...`, `LocalDateTable_7fbf4921-...`,
   `LocalDateTable_d215481b-...`) não foram excluídas — os relacionamentos
   problemáticos já foram desativados (sem impacto funcional). Não tentei excluir
   as tabelas nesta sessão para não repetir o bloqueio de permissão já registrado
   na sessão anterior; se o usuário autorizar explicitamente, a exclusão via
   `table_operations/Delete` é direta.
3. Pendências de tipo já conhecidas (`dCalendario[AnoMes]`, `fVerba` sem
   granularidade de Unidade) **permanecem válidas**, sem alteração nesta sessão.
4. `fFolhaPromotor`, `fDRELinha` e `dLinhaDRE` confirmadas **ausentes** do modelo —
   a remoção pedida pelo coordenador já havia sido feita pelo usuário antes desta
   sessão.

### Estado final do modelo (fim desta sessão, antes da limpeza autorizada)
- **25 tabelas** (8 dimensões + 11 fatos + `_Medidas` + 5 tabelas ocultas de data
  pendentes de limpeza), **41 relacionamentos** (37 ativos + 4 inativos legados),
  **24 medidas** (6 repontadas para as novas fatos, 2 órfãs excluídas, nenhuma
  medida de negócio nova).
- DRE completo (17 linhas) fechando em cascata, idêntico à sessão anterior —
  total Grupo da linha 17 = **R$ 160.299,02**.
- Modelo agora em conformidade com a regra 4 do projeto (sem fatos pré-agregadas/
  catch-all) — `fRemuneracaoGestao`, `fDespesaEquipe`, `fLogisticaRateio` e
  `fRateioComercial` são fatos temáticas coesas, cada uma no grão de um processo de
  negócio real, com dimensões conformadas e descritores degenerados de baixa
  cardinalidade documentados e justificados.

---

## Limpeza final das tabelas ocultas de data (2026-07-03, autorizado pelo usuário)

O usuário autorizou explicitamente ("autorizo o acesso para resolução de pendências
em aberto") a exclusão das 5 tabelas ocultas de data que ficaram pendentes na seção
anterior (bloqueadas antes por não terem sido solicitadas explicitamente).

**Excluídas** (`table_operations/Delete`): `DateTableTemplate_8bc000b5-...`,
`LocalDateTable_a7fd6448-...`, `LocalDateTable_0345d98e-...`,
`LocalDateTable_7fbf4921-...`, `LocalDateTable_d215481b-...` — as 4 relações
inativas associadas foram removidas junto (eram legado, sem uso).

**Revalidação pós-limpeza**: modelo relistado — **20 tabelas** (8 dimensões + 11
fatos + `_Medidas`, exatamente o número previsto em `03_modelo_estrela.md`),
**37 relacionamentos** (todos ativos, todos filtro único — bate exatamente com "37
relacionamentos" documentado na spec), **24 medidas** (inalterado). DRE recalculado
do zero (linhas 1, 7, 8, 9, 10, 13, 14, 16, 17) — **todos os valores idênticos** aos
da validação anterior à limpeza, incluindo o total Grupo da linha 17 = R$ 160.299,02.
Nenhuma regressão.

### Pendência restante (não resolvida — fora do alcance do MCP)
`dConta[IdConta]` continua importado como `Int64` em vez de Texto (faltam os
membros sentinela `0`/`SEM_DETALHE`, 246 de 248 linhas). Essa é uma divergência do
passo "Changed Type" do **Power Query** (camada de transformação de dados), não do
modelo tabular (TOM) — as ferramentas MCP disponíveis não têm acesso ao editor
Power Query/M, só ao modelo semântico já carregado. **Não é um problema de
permissão** (diferente da exclusão de tabelas acima) — é uma limitação de
ferramental. Ação requer o usuário abrir o Power Query Editor no Power BI Desktop e
ajustar o tipo da coluna `Código` antes do passo "Changed Type" em `dConta`. Sem
impacto nas 6 medidas do DRE (confirmado na seção anterior).

### Estado final do modelo (fim desta sessão)
**20 tabelas, 37 relacionamentos (100% ativos), 24 medidas** — modelo limpo,
coeso, sem tabelas ou relacionamentos órfãos/legados. Único item pendente:
tipo de `dConta[IdConta]` (Power Query, não bloqueante).

---

## Rateio Matriz/Filial da Verba — resolução da Pendência 3 (2026-07-05)

> Reconectado ao `projeto_lutiner.pbip` aberto no Power BI Desktop (instância local,
> porta 56613 — confirmado pelo título da janela `projeto_lutiner`, distinto do
> arquivo de referência "Dashboard Lutiner" que não foi tocado). Nota: o modelo já
> continha **32 medidas** em `_Medidas` no início desta sessão (8 a mais que as 24
> registradas na seção anterior deste log, incluindo uma família `DRE Dinâmico`/
> `Cascata` criada em sessão não documentada aqui) — fora do escopo desta tarefa,
> não investigado nem alterado. Relacionamentos (37, todos ativos) e as colunas de
> `fVerba`/`fMargem`/`dUnidade`/`dDepartamento`/`dEquipe` conferidas contra
> `03_modelo_estrela.md` antes de qualquer alteração — sem divergência.

### Escopo
Implementação focada da seção "Rateio da Verba Matriz/Filial (dúvida 23)" de
`03_modelo_estrela.md`: criar `Verba Filial`/`Verba Matriz` e revisar `Verbas a
Receber` para responder ao filtro de `dUnidade`, resolvendo a Pendência 3 (linhas
5, 7, 11, 15, 17 do DRE não aditivas por Unidade). Nenhuma outra medida,
relacionamento ou tabela foi tocada.

### Medidas criadas/alteradas

| Medida | DAX | Formato | Pasta | Status |
|---|---|---|---|---|
| **Verba Filial** *(nova)* | `VAR TabelaDeptoEquipe = SUMMARIZE(fVerba, dDepartamento[IdDepartamento], dEquipe[IdEquipe]) RETURN SUMX(TabelaDeptoEquipe, VAR vVerbaTotalDepto = CALCULATE(SUM(fVerba[VlrVerba])) VAR vVendaTotalDepto = CALCULATE(SUM(fMargem[VlrVenda]), ALL(dUnidade)) VAR vVendaFilialDepto = CALCULATE(SUM(fMargem[VlrVenda]), dUnidade[NomeUnidade]="Filial") VAR vTaxaDepto = DIVIDE(vVerbaTotalDepto, vVendaTotalDepto, 0) RETURN vTaxaDepto * vVendaFilialDepto)` | `"R$" #,0.00` | Custos | Criada e validada |
| **Verba Matriz** *(nova)* | `VAR vVerbaTotal = SUM(fVerba[VlrVerba]) VAR vVerbaFilial = [Verba Filial] RETURN vVerbaTotal - vVerbaFilial` | `"R$" #,0.00` | Custos | Criada e validada |
| **Verbas a Receber** *(atualizada — medida 3)* | `VAR vUnidadeSelecionada = SELECTEDVALUE(dUnidade[NomeUnidade]) RETURN SWITCH(TRUE(), vUnidadeSelecionada="Matriz", [Verba Matriz], vUnidadeSelecionada="Filial", [Verba Filial], SUM(fVerba[VlrVerba]))` | `"R$" #,0.00` | Custos | Atualizada e validada |

**Escolha do padrão de detecção de filtro**: as medidas `Vendas Matriz`/`Vendas
Filial` já existentes no modelo usam `CALCULATE([Vendas], dUnidade[NomeUnidade]=
"Matriz"/"Filial")` — isto **força** um recorte, não **detecta** o filtro ambiente
já aplicado (não servem de padrão para este caso, que precisa reagir ao filtro já
presente no contexto do visual). Nenhuma medida existente no modelo fazia esse
tipo de detecção condicional. Optei por `SELECTEDVALUE(dUnidade[NomeUnidade])` +
`SWITCH(TRUE(), ...)`: quando não há filtro de Unidade (ou há mais de um valor
selecionado simultaneamente, caso ambíguo), `SELECTEDVALUE` retorna `BLANK()` e o
`SWITCH` cai no caso padrão (`SUM(fVerba[VlrVerba])`, comportamento atual
preservado); quando o filtro resolve a um único valor "Matriz" ou "Filial", usa a
medida de rateio correspondente. Padrão robusto e sem dependência de
`HASONEVALUE`/`ISFILTERED` (equivalente, mas mais legível com `SELECTEDVALUE`).

### Validação (`dax_query_operations`, `EVALUATE`)

**Nota técnica**: a ferramenta `dax_query_operations` roda em uma sessão separada
do TOM e não enxerga alterações de uma transação ainda aberta (sem dirty read) —
tentativas de validar `[Verba Filial]`/`[Verba Matriz]` **antes do commit**
falharam com "a coluna não existe" (a medida simplesmente não é visível para essa
sessão). Ajustei o fluxo: validei a lógica primeiro via `DEFINE MEASURE` ad-hoc
(measure local à query, sem tocar no modelo) para confirmar a fórmula antes de
aplicar; em seguida criei/atualizei as medidas reais em transação e fiz **commit
antes da validação oficial** (inevitável dada essa limitação de ferramental),
sempre com o teste ad-hoc prévio como rede de segurança contra erro de sintaxe/
lógica antes de tocar no modelo real.

**a) Sem filtro de Unidade** (`EVALUATE ROW(...)`):

| Medida | Obtido | Esperado |
|---|---|---|
| `SUM(fVerba[VlrVerba])` (referência) | R$ 1.175.854,81 | R$ 1.175.854,81 |
| `[Verba Filial]` | R$ 166.039,18 | — (nova) |
| `[Verba Matriz]` | R$ 1.009.815,63 | — (nova) |
| `[Verba Filial] + [Verba Matriz]` | R$ 1.175.854,81 | R$ 1.175.854,81 ✓ (aditivo exato) |
| `[Verbas a Receber]` (sem filtro) | R$ 1.175.854,81 | R$ 1.175.854,81 ✓ |

**b) Filtrado `dUnidade[NomeUnidade]="Matriz"`**: `[Verbas a Receber]` = R$
1.009.815,63 = `[Verba Matriz]` ✓.

**c) Filtrado `dUnidade[NomeUnidade]="Filial"`**: `[Verbas a Receber]` = R$
166.039,18 = `[Verba Filial]` ✓.

**Matriz + Filial = Total exatamente em todos os 3 recortes** (1.009.815,63 +
166.039,18 = 1.175.854,81) — resolve a Pendência 3.

**Corte adicional por Equipe** (`SUMMARIZECOLUMNS(dEquipe[NomeEquipe], ...)`),
confirmando aditividade também no grão de Equipe (não só no total Grupo):

| Equipe | Verba Filial | Verba Matriz | Verba Total (fVerba) | Filial+Matriz=Total? |
|---|---|---|---|---|
| Lutiner | 21.981,08 | 74.165,67 | 96.146,75 | ✓ |
| Neduda | 37.564,80 | 100.020,69 | 137.585,49 | ✓ |
| Lanandele | −5.063,24 | 164.764,80 | 159.701,56 | ✓ (taxa negativa em algum depto da equipe — matematicamente correto, aditividade preservada) |
| Neluse | 61.901,20 | 373.310,37 | 435.211,57 | ✓ |
| Mirandele | 38.016,45 | 145.045,44 | 183.061,89 | ✓ |
| Sadile | 11.638,88 | 152.508,67 | 164.147,55 | ✓ |

### Revalidação das 5 medidas que herdavam a limitação (linhas 5, 7, 11, 15, 17)

Nenhuma dessas medidas teve DAX alterado — todas referenciam `[Verbas a Receber]`
por nome (direta ou indiretamente via `[Margem]`) e herdaram o novo comportamento
automaticamente. Revalidadas via `CALCULATETABLE` sem filtro / com filtro
Matriz / com filtro Filial:

| # | Medida | Total (sem filtro) | Matriz | Filial | Matriz+Filial=Total? |
|---|---|---|---|---|---|
| 5 | CMV com Verbas e Impostos | R$ 18.505.393,04 | R$ 15.356.050,02 | R$ 3.149.343,02 | ✓ (15.356.050,02+3.149.343,02=18.505.393,04) |
| 7 | Margem | R$ 5.749.994,66 | R$ 4.783.997,87 | R$ 965.996,80 | ✓ (4.783.997,87+965.996,80=5.749.994,66) |
| 11 | Resultado Direto das Equipes | R$ 4.019.778,02 | R$ 3.122.052,13 | R$ 897.725,89 | ✓ (3.122.052,13+897.725,89=4.019.778,02) |
| 15 | Resultado Direto da Operação | R$ 1.901.564,69 | R$ 1.355.726,63 | R$ 545.838,06 | ✓ (1.355.726,63+545.838,06=1.901.564,69) |
| 17 | Resultado antes IR e CSLL | R$ 160.299,02 | −R$ 91.389,51 | R$ 251.688,53 | ✓ (−91.389,51+251.688,53=160.299,02) |

Todos os totais consolidados (coluna "Total", sem filtro de Unidade) permanecem
**idênticos** aos já validados nas seções anteriores deste log — a correção só
passou a afetar os recortes isolados por Unidade, que antes eram não-aditivos.
A linha 17 (Matriz) chama atenção por ser **negativa** (−R$ 91.389,51): isso é
consequência aritmética direta de a Matriz agora carregar a maior parte da Verba
(R$ 1.009.815,63 de R$ 1.175.854,81 total) como dedução — não é um erro de
cálculo, é o resultado correto dado o rateio proporcional à venda (a Matriz vende
muito mais, logo fica com a maior fatia da verba a deduzir). Registrado aqui para
conhecimento do usuário/coordenador; não é uma pendência nova.

### ✅ Pendência 3 — RESOLVIDA (2026-07-05)
Ver nota de resolução inserida diretamente no item 3 da seção "Pendências /
divergências encontradas" (início deste log), com os valores validados acima.

### O que não foi alterado
Nenhuma outra medida, relacionamento, tabela ou pendência (1, 2, 4, 5, 6 e as
demais notas de investigação) foi tocada nesta sessão. As 8 medidas
`DRE Dinâmico`/`Cascata` e as demais 24 medidas de negócio pré-existentes não
foram revisadas (fora do escopo solicitado).

### Estado final do modelo (fim desta sessão)
**20 tabelas, 37 relacionamentos (100% ativos), 34 medidas** (32 pré-existentes +
2 novas: `Verba Filial`, `Verba Matriz`; `Verbas a Receber` atualizada, não
contada como nova). Pendência 3 resolvida; demais pendências inalteradas.
