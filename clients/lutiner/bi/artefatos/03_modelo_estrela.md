# Modelo Estrela — Lutiner (Distribuidora)

> Período de referência: **abril/2026** (único disponível). Escopo: DRE gerencial
> de fechamento — as 17 linhas do briefing (até "Resultado antes IR e CSLL").
> Abas de evolução/histórico e linhas 22-36 do DRE estão fora de escopo (dúvidas 13/14).
> Todas as 22 dúvidas de `02_duvidas.md` foram respondidas; nenhuma premissa foi assumida.
>
> **Modelo final: 11 tabelas fato + 8 dimensões conformadas**, todas no mesmo
> padrão (grão transacional, dimensões reais, `Total = Matriz + Filial` sempre
> como medida DAX — nunca linha). O histórico de investigação e as correções
> sucessivas do projeto estão consolidados na seção final
> **"Histórico de decisões e correções"**; a leitura principal do modelo (até
> lá) já reflete o desenho definitivo, pós-redesenho de coesão de 2026-07-03.

## Diagrama (texto)

```
                                  ┌───────────────┐
                                  │  dCalendario  │  (liga a TODAS as 11 fatos
                                  └───────┬───────┘   por DtReferencia)
                                          │
   dDepartamento ── fMargem ───────┬──────┼───────── dUnidade
        │            fVerba ───────┤      │            (Matriz/Filial)
        │                          │      │
   dEquipe ── fMargem/fVerba/fComissao/fRemuneracaoGestao/fDespesaEquipe/
        │      fLogisticaRateio/fRateioComercial
        │
   dConta ── fDespesa / fImpostoPago / fDespesaEquipe
        │
   dCentroCusto ── fDespesa / fBeneficio
        │
   dBeneficio ── fBeneficio
        │
   dEntidadeJuridica ── fFinanceiro / fImpostoPago
```

**Blocos temáticos do modelo (por processo de negócio):**

| Bloco | Fatos | Linhas do DRE cobertas |
|---|---|---|
| Vendas / Margem | fMargem, fVerba, fComissao | 1, 2, 3, 4, 6 |
| Remuneração de gestão | fRemuneracaoGestao | 8 |
| Despesas de equipe | fDespesaEquipe | 9, 10 |
| Rateios logística/estrutural | fLogisticaRateio, fRateioComercial | 13, 14, 16 |
| Apoio (não são linha direta do DRE) | fBeneficio, fDespesa, fFinanceiro, fImpostoPago | — |

Linhas 5, 7, 11, 12, 15, 17 são **composições** (medidas DAX puras, sem fato própria).

Relações-chave:
- `dEquipe 1─* fMargem *─1 dDepartamento` — a fato de margem é a interseção da
  N:N Departamento × Equipe (sem tabela-ponte, sem bidirecional).
- `dUnidade 1─* {fMargem, fComissao, fBeneficio, fDespesa, fFinanceiro,
  fRemuneracaoGestao, fDespesaEquipe, fLogisticaRateio, fRateioComercial}`.
- `dConta 1─* {fDespesa, fImpostoPago, fDespesaEquipe}` — plano de contas conformado.
- `dCalendario 1─* (todas as fatos)` via `DtReferencia` (1º dia do mês nas fatos
  mensais; data real em fFinanceiro/fImpostoPago).

---

## Tabelas — FATOS

### fMargem (fato | grão: 1 linha por Equipe × Departamento × Unidade × Mês)
Base transacional de Vendas/CMV/Margem. Só colunas **aditivas**; %S/V, verba,
comissão e a própria **Margem** são medidas DAX.

| Coluna | Tipo | Origem (arquivo / aba / coluna) | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | nome do arquivo `CMV Venda {Empresa}…` | 1=Lutiner…7=Canal Flex |
| IdDepartamento | int (FK) | `CMV Venda …` / Report / col A (CÓD) | chave natural = código |
| IdUnidade | int (FK) | **derivado** (Matriz = Total − Filial) | 1=Matriz, 2=Filial |
| DtReferencia | date (FK) | constante do fechamento | 2026-04-01 |
| VlrVenda | decimal | Report / col E | venda líquida do depto |
| VlrCMVCustoMedio | decimal | Report / col G | CMV a custo médio |
| VlrCMVBonificacao | decimal | Report / col J | custo de bonificação |
| VlrLucroCustoMedio | decimal | Report / col K | lucro a custo médio |
| VlrCustoUltimaEntrada | decimal | Report / col O | custo última entrada |
| VlrICMS | decimal | Report / col U | imposto destacado |
| VlrPIS | decimal | Report / col V | imposto destacado |
| VlrCOFINS | decimal | Report / col X | imposto destacado |

Fonte: 13 arquivos `CMV Venda {…} Abril 2026[ (filial)].xlsx` + `Canal Flex` (só
Matriz). Linha `TOTAL >>` não importada. Arquivo **sem** sufixo = **Total (Grupo)**;
**Matriz = Total − Filial** por Equipe×Departamento×coluna (ver histórico, item H2).

### fVerba (fato | grão: 1 linha por Equipe × Departamento × Mês)
| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | `Verbas.xlsx` / `04-2026` / cabeçalho "EQUIPE N" | equipes 1-6 |
| IdDepartamento | int (FK) | col código do bloco | chave natural |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| VlrVerba | decimal | col valor do bloco | redutor do CMV (dúvida 12); estornos negativos ocorrem |

Grão separado de fMargem porque a verba **não** é discriminada por Matriz/Filial na
fonte (limitação real — ver histórico H6). Sem relacionamento com dUnidade.

> **Nota (dúvida 23):** a estrutura do fato NÃO muda — `fVerba` continua gravando apenas a **Verba Total** no grão Equipe × Departamento × Mês. O recorte **Matriz/Filial** NÃO é estrutural: é reconstruído por **medida DAX** (rateio proporcional à venda do departamento, driver = venda total Matriz+Filial), conforme decisão do item 23 (b). Ver medidas `Verba Filial` / `Verba Matriz` abaixo.

### fComissao (fato | grão: 1 linha por Equipe × Unidade × Mês)
Comissão/base/CMV de `Comissões e Base de Cálculo.xlsx`; **encargos de vendedores**
(linha 6) da aba `Comissão` dos HUB `Resultado 04.2026 matriz/filial.xlsx`.

| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | `Planilha1` col B; sufixo "- Juazeiro"=Filial | — |
| IdUnidade | int (FK) | idem | 1=Matriz, 2=Filial |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| VlrBaseComissao | decimal | `Planilha1` col C | vendas base |
| VlrComissao | decimal | `Planilha1` col D | comissão gerada |
| VlrCMV | decimal | `Planilha1` col F | preenchido só nas linhas Matriz |
| VlrG9 | decimal | HUB `Comissão` col H | remunerações G9 |
| VlrFeriasRescisao | decimal | HUB `Comissão` col I | — |
| VlrINSS | decimal | HUB `Comissão` col J | — |
| VlrFGTS | decimal | HUB `Comissão` col K | — |

Provisão de 13º (8,33% × comissão) é **medida DAX** (taxa fixa), não coluna.

### fBeneficio (fato | grão: 1 linha por Benefício × Centro de custo × Unidade × Mês)
| Coluna | Tipo | Origem (`Benefícios[ filial].xlsx` / aba `BENEFÍCIOS`) | Observação |
|---|---|---|---|
| IdBeneficio | int (FK) | col B | Vale Transporte, Combustível, Transporte |
| IdCentroCusto | int (FK) | cabeçalho linha 3 | liga a dCentroCusto, não a dEquipe |
| IdUnidade | int (FK) | arquivo (matriz vs filial) | — |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| VlrPago | decimal | linha "Valor pago" | — |
| VlrDescontado | decimal | linha "Valor descontado" | — |
| VlrCustoEmpresa | decimal | linha "Custo empresa" | valor que entra no DRE |

Fato de apoio (medida `Benefício Custo Empresa`). Liga-se a dCentroCusto para
capturar buckets estruturais (Adm, Log., Equipe 10) além dos por equipe.

### fDespesa (fato | grão: 1 linha por Conta contábil × Centro de custo × Unidade × Mês)
| Coluna | Tipo | Origem (`Despesas 04.2026[.filial].xlsx` / aba `Despesas`) | Observação |
|---|---|---|---|
| IdConta | text (FK) | col B (Código) | plano de contas |
| IdCentroCusto | int (FK) | cabeçalho linha 3 (D..R) | Diretoria…Equipe 1-7, Equipe 10, Desp. Ree./Rat. |
| IdUnidade | int (FK) | arquivo (matriz vs filial) | — |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| VlrDespesa | decimal | células D..R (unpivot) | só valores ≠ 0 |

Fato de **apoio estrutural** (cross-tab Conta × Centro de custo unpivotado). **Não**
é a fonte das linhas 9/10/13/14/16 do DRE — essas usam as fatos temáticas abaixo,
alimentadas pelos arquivos curados (ver histórico H4/H5, onde se prova a divergência).

### fFinanceiro (fato | grão: 1 linha por Entidade × Unidade × Data)
| Coluna | Tipo | Origem (`Juros {matriz\|filial} {lutiner\|lanandele}.xlsx` / `Report`) | Observação |
|---|---|---|---|
| IdEntidade | int (FK) | nome do arquivo | 4=Lutiner, 5=Lanandele |
| IdUnidade | int (FK) | nome do arquivo | — |
| DtReferencia | date (FK) | col A (Data de Pagamento) | data real (grão dia) |
| QtdTitulos | int | col D | — |
| VlrTitulo | decimal | col F | negativo = desconto |
| VlrDescFin | decimal | col I | — |

### fImpostoPago (fato | grão: 1 linha por Entidade × Conta × Lançamento/Data)
| Coluna | Tipo | Origem (`Impostos {SADILE\|LUREPRE\|CLAUDIROSE}.xlsx` / `Report`) | Observação |
|---|---|---|---|
| IdEntidade | int (FK) | nome do arquivo | 1=SADILE, 2=LUREPRE, 3=CLAUDIROSE |
| IdConta | text (FK) | bloco "CONTA:" (col B) | PIS/COFINS/IRPJ/CSLL… |
| DtReferencia | date (FK) | col P (Dt. Pgto) | data real |
| VlrPago | decimal | col R | valor pago do lançamento |

### fRemuneracaoGestao (fato | grão: Equipe × Unidade × Bloco × Cargo × Componente × Mês)
**Linha 8 do DRE** (Remuneração Promotores e Gestão). Valor final por equipe, já
com o rateio da "Equipe 10 (Compartilhados)" distribuído — dispensa reproduzir
rateio em DAX. **Substitui a antiga `fFolhaPromotor` e a parte L8 da antiga
`fDRELinha`** (ver histórico H4/H7).

| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | col `Grupo` (curado) / equipe da coluna (HUB Filial) | 1-7 |
| IdUnidade | int (FK) | `Cenario` (Matriz) / arquivo Filial | 1=Matriz, 2=Filial |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| Bloco | text (degenerada) | col `Bloco` | Folha gestor/promotor, Benefícios, Rateio compartilhados |
| Cargo | text (degenerada) | col `Cargo` | Gestores de Vendas / Promotores / (nao aplicavel) |
| Componente | text (degenerada) | col `Componente` | Salário e provisões, FGTS, INSS, Provisão 13º, Combustível, Rateio Equipe 10… |
| Valor | decimal | col `Valor` | valor final por equipe da linha 8 |

Fonte Matriz: `Linha8_Rem_Promotores_Gestao_04_2026.xlsx` (curado). Fonte Filial:
aba `Resultado` do HUB filial, row 12 (total por equipe, **sem** detalhe de
Cargo/Componente na fonte → 1 linha por equipe, descritores = "Total da linha (Filial)").

### fDespesaEquipe (fato | grão: Equipe × Unidade × Conta × TipoDespesa × Mês)
**Linhas 9 e 10 do DRE** (Despesas Diretas / Reembolsáveis das equipes).
Reaproveita a dimensão real **dConta** (mesmo padrão de fDespesa) em vez de texto
solto. `TipoDespesa` separa a linha 9 (`Direta`) da 10 (`Reembolsável`).

| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | col `Grupo` / equipe da coluna (HUB) | 1-7 |
| IdUnidade | int (FK) | `Cenario` / arquivo | 1=Matriz, 2=Filial |
| IdConta | text (FK → dConta) | col `ContaCod`/`Conta` | conta contábil real |
| TipoDespesa | text (degenerada) | col `Ordem` (9→Direta, 10→Reembolsável) | discriminador da linha do DRE |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| Valor | decimal | col `Valor` (agregado por Equipe×Conta×Tipo) | — |

Fonte Matriz: `Linhas9e10_Despesas_Equipes_04_2026.xlsx` (curado, com conta real).
Fonte Filial: aba `Resultado` do HUB filial (row 13 = L9; row 14 = L10 = 0, sem
linhas). **Limitação real da fonte:** a Filial só traz o total por equipe, **sem
detalhe de conta** → usa a conta sentinela `SEM_DETALHE` em dConta. A conta de
rateio compartilhado (sem código próprio na fonte) usa `0` em dConta.

### fLogisticaRateio (fato | grão: Equipe × Unidade × TipoLogistica × Componente × Mês)
**Linhas 13 e 14 do DRE** (Custo Logística Interna / Externa). `TipoLogistica`
separa a linha 13 (`Interna`) da 14 (`Externa`). `Componente` (3 valores) descreve
a composição do custo.

| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | col `Grupo` / equipe da coluna | 1-7 |
| IdUnidade | int (FK) | `Cenario` / arquivo | 1=Matriz, 2=Filial |
| TipoLogistica | text (degenerada) | col `Ordem` (13→Interna, 14→Externa) | discriminador da linha |
| Componente | text (degenerada) | col `Componente` | Remuneração / Benefícios / Despesa |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| Valor | decimal | col `Valor` | — |

Fonte Matriz: `Linhas13e14_Logistica_04_2026.xlsx` (curado). Fonte Filial: HUB
filial rows 17 (L13) / 18 (L14) — total por equipe, Componente = "Total da linha
(Filial)". A **L14 exclui a Equipe 7 (Canal Flex)** — correção validada (ver H4);
na Filial a Equipe 7 nem existe.

### fRateioComercial (fato | grão: Equipe × Unidade × Componente × Mês)
**Linha 16 do DRE** (Rateio Comercial, Adm e Financeiro). 1:1 com a linha 16 → não
precisa de discriminador de tipo. `Componente` (4 valores) descreve o numerador do
rateio (taxa única aplicada à venda de cada equipe, **sem exclusão** — inclui Canal Flex).

| Coluna | Tipo | Origem | Observação |
|---|---|---|---|
| IdEquipe | int (FK) | col `Grupo` / equipe da coluna | 1-7 |
| IdUnidade | int (FK) | `Cenario` / arquivo | 1=Matriz, 2=Filial |
| Componente | text (degenerada) | col `Componente` | Despesas comerciais e reembolsáveis, Despesas administração geral, Receitas e despesas financeiras, Taxa Trale Master |
| DtReferencia | date (FK) | fechamento | 2026-04-01 |
| Valor | decimal | col `Valor` | — |

Fonte Matriz: `Linha16_Rateio_Comercial_04_2026.xlsx` (curado). Fonte Filial: HUB
filial row 20 — total por equipe, Componente = "Total da linha (Filial)".

> **Sobre as colunas degeneradas (Cargo/Componente/Bloco/TipoDespesa/TipoLogistica):**
> são *degenerate dimensions* (Kimball) — descritores de baixíssima cardinalidade
> (2 a 4 valores), sem código natural estável e **intrínsecos a uma única fato**.
> Não há benefício de conformidade em promovê-los a tabela de dimensão (nenhum é
> compartilhado entre fatos), e isso só criaria mini-tabelas snowflake. Essa é a
> diferença essencial para a antiga `fDRELinha`, onde `Componente` era texto solto
> dentro de uma fato **catch-all** que misturava 6 linhas do DRE não relacionadas,
> chaveada por um número de linha (`Ordem`) sem significado dimensional. Onde há
> código contábil real (linhas 9/10), usa-se a **dimensão dConta** — nunca texto solto.

---

## Tabelas — DIMENSÕES

### dCalendario (dimensão — OBRIGATÓRIA)
| Coluna | Tipo | Observação |
|---|---|---|
| DtCompleta | date (PK) | grão dia; 2026-04-01 a 2026-04-30 |
| Ano | int | 2026 |
| Mes | int | 4 |
| NomeMes | text | Abril |
| AnoMes | text | 2026-04 (AAAA-MM) |
| Trimestre | text | T2 |

### dEquipe (dimensão)
| Coluna | Tipo | Observação |
|---|---|---|
| IdEquipe | int (PK) | chave natural 1-7 |
| NomeEquipe | text | Lutiner…Canal Flex |
| Canal | text | Convencional / Canal Flex |

Sadile (6) e Canal Flex (7) são distintas (dúvida 7). Filial não tem Equipe 7.

### dUnidade (dimensão)
| IdUnidade (PK) | NomeUnidade | Observação |
|---|---|---|
| 1 | Matriz | 7 equipes |
| 2 | Filial | Juazeiro; 6 equipes |

"Total/Grupo" = Matriz + Filial → **medida DAX**, nunca linha.

### dDepartamento (dimensão)
| Coluna | Tipo | Observação |
|---|---|---|
| IdDepartamento | int (PK) | chave natural = código (dúvida 5) |
| NomeDepartamento | text | primeiro nome visto; o código desambigua |

### dEntidadeJuridica (dimensão)
| IdEntidade (PK) | NomeEntidade |
|---|---|
| 1 | SADILE | 2 | LUREPRE | 3 | CLAUDIROSE | 4 | Lutiner | 5 | Lanandele |

Usada por fImpostoPago e fFinanceiro (dúvida 8).

### dCentroCusto (dimensão)
| Coluna | Tipo | Observação |
|---|---|---|
| IdCentroCusto | int (PK) | 15 membros |
| NomeCentroCusto | text | Diretoria, Adm, Log. Int./Ext., Comercial, Equipe 1-7, Equipe 10 (Compartilhados), Desp. Ree., Desp. Rat. |

Usada por fDespesa e fBeneficio. "Equipe 10 (Compartilhados)" = bucket de
Gestores/Promotores (dúvida 20), não é equipe de venda real.

### dConta (dimensão)
| Coluna | Tipo | Observação |
|---|---|---|
| IdConta | text (PK) | plano de contas gerenciais (Despesas + Impostos + linhas 9/10) |
| DescricaoConta | text | — |

Membros especiais adicionados pelo redesenho: `0` = "Rateio Equipe 10 (despesa
compartilhada)" (linha 9 Matriz, sem código na fonte); `SEM_DETALHE` = "Sem
detalhe (total por equipe - Filial)" (membro N/A para as linhas da Filial sem
detalhe de conta). Usada por fDespesa, fImpostoPago e fDespesaEquipe.

### dBeneficio (dimensão)
| IdBeneficio (PK) | NomeBeneficio |
|---|---|
| 1 | Vale Transporte | 2 | Combustível | 3 | Transporte |

---

## Relacionamentos
Todos **1:\*** (dimensão → fato), **filtro em direção única**. Nenhum bidirecional,
nenhum N:N físico. **37 relacionamentos.**

| De (dim) | Para (fato) | Coluna |
|---|---|---|
| dCalendario[DtCompleta] | *todas as 11 fatos* | [DtReferencia] |
| dEquipe[IdEquipe] | fMargem, fVerba, fComissao, fRemuneracaoGestao, fDespesaEquipe, fLogisticaRateio, fRateioComercial | [IdEquipe] |
| dUnidade[IdUnidade] | fMargem, fComissao, fBeneficio, fDespesa, fFinanceiro, fRemuneracaoGestao, fDespesaEquipe, fLogisticaRateio, fRateioComercial | [IdUnidade] |
| dDepartamento[IdDepartamento] | fMargem, fVerba | [IdDepartamento] |
| dCentroCusto[IdCentroCusto] | fDespesa, fBeneficio | [IdCentroCusto] |
| dConta[IdConta] | fDespesa, fImpostoPago, fDespesaEquipe | [IdConta] |
| dEntidadeJuridica[IdEntidade] | fFinanceiro, fImpostoPago | [IdEntidade] |
| dBeneficio[IdBeneficio] | fBeneficio | [IdBeneficio] |

`fVerba` **não** se liga a dUnidade (não tem granularidade de Unidade na fonte).
`fImpostoPago`/`fFinanceiro` não se ligam a dEquipe/dUnidade-equipe (grão por entidade).

---

## Medidas previstas (especificação para o engenheiro-dax)
Reproduz as **17 linhas do DRE**. Linhas totalizadoras são medidas, nunca dados.

| # | Medida | Fórmula de negócio | Tabela base | Formato |
|---|---|---|---|---|
| 1 | Vendas | `SUM(fMargem[VlrVenda])` | fMargem | R$ #.##0,00 |
| 2 | CMV a Custo Médio | `SUM(fMargem[VlrCMVCustoMedio])` | fMargem | R$ #.##0,00 |
| 3 | Verbas a Receber | Responde ao filtro de **dUnidade**: **sem** filtro (Grupo/Total) = `SUM(fVerba[VlrVerba])` direto; com filtro **Filial** = `[Verba Filial]`; com filtro **Matriz** = `[Verba Matriz]` (ver bloco *Rateio da Verba Matriz/Filial* e dúvida 23) | fVerba (+ fMargem p/ rateio) | R$ #.##0,00 |
| 4 | Impostos sobre Vendas | `SUM(VlrICMS)+SUM(VlrPIS)+SUM(VlrCOFINS)` | fMargem | R$ #.##0,00 |
| 5 | CMV com Verbas e Impostos | `[CMV a Custo Médio] - [Verbas a Receber] + [Impostos sobre Vendas]` | — | R$ #.##0,00 |
| 6 | Remunerações c/ Encargos Vendedores | `SUM(VlrComissao) + 8,33%*SUM(VlrComissao) + SUM(VlrG9) + SUM(VlrFeriasRescisao) + SUM(VlrINSS) + SUM(VlrFGTS)` | fComissao | R$ #.##0,00 |
| 7 | **Margem** | `[Vendas] - [CMV com Verbas e Impostos] - [Remunerações c/ Encargos Vendedores]` | — | R$ #.##0,00 |
| 8 | Remuneração Promotores e Gestão | `SUM(fRemuneracaoGestao[Valor])` | fRemuneracaoGestao | R$ #.##0,00 |
| 9 | Despesas Diretas das Equipes | `CALCULATE(SUM(fDespesaEquipe[Valor]), fDespesaEquipe[TipoDespesa]="Direta")` | fDespesaEquipe | R$ #.##0,00 |
| 10 | Despesas Reembolsáveis Equipes | `CALCULATE(SUM(fDespesaEquipe[Valor]), fDespesaEquipe[TipoDespesa]="Reembolsável")` | fDespesaEquipe | R$ #.##0,00 |
| 11 | Resultado Direto das Equipes | `[Margem] - [Remuneração Promotores e Gestão] - [Despesas Diretas das Equipes] - [Despesas Reembolsáveis Equipes]` | — | R$ #.##0,00 |
| 12 | Provisão de Perdas e Inadimplências | `0,25% * [Vendas]` (taxa fixa — dúvida 9) | — | R$ #.##0,00 |
| 13 | Custo Logística Interna | `CALCULATE(SUM(fLogisticaRateio[Valor]), fLogisticaRateio[TipoLogistica]="Interna")` | fLogisticaRateio | R$ #.##0,00 |
| 14 | Custo Logística Externa | `CALCULATE(SUM(fLogisticaRateio[Valor]), fLogisticaRateio[TipoLogistica]="Externa")` | fLogisticaRateio | R$ #.##0,00 |
| 15 | Resultado Direto da Operação | `[Resultado Direto das Equipes] - [Provisão de Perdas e Inadimplências] - [Custo Logística Interna] - [Custo Logística Externa]` | — | R$ #.##0,00 |
| 16 | Rateio Comercial, Adm e Financeiro | `SUM(fRateioComercial[Valor])` | fRateioComercial | R$ #.##0,00 |
| 17 | Resultado antes IR e CSLL | `[Resultado Direto da Operação] - [Rateio Comercial, Adm e Financeiro]` | — | R$ #.##0,00 |

**Valores de referência (total Grupo = Matriz + Filial), já validados:**
L8 = 683.564,20 · L9 = 117.386,62 · L10 = 929.265,83 · L13 = 826.928,76 ·
L14 = 1.228.818,32 · L16 = 1.741.265,66 · **L17 = 160.299,02** (bate com
`Resultado Grupo!Q25` do HUB). As medidas 8/9/10/13/14/16 filtram naturalmente por
`dUnidade` (Matriz/Filial) e `dEquipe` sem tratamento especial — os
relacionamentos propagam o filtro.

### Rateio da Verba Matriz/Filial (dúvida 23)
A **Verba Total** é a única verba real, gravada em `fVerba` no grão Equipe × Departamento × Mês
(sem dUnidade). A Filial **nunca** tem verba negociada própria (dúvida 23a): recebe uma parcela da
verba total do fornecedor **proporcional à sua venda**; a Matriz fica com o resto. A **taxa de rateio
varia por Departamento** (não é uma taxa global única), portanto o cálculo tem de ser feito
**linha a linha por Departamento × Equipe** e só depois somado no grão do relatório — nunca aplicar
uma taxa média sobre o total já agregado.

| # | Medida | Composição de negócio (para o engenheiro-dax) | Tabela base | Formato |
|---|---|---|---|---|
| 3a | **Verba Filial** | Iterar por **Departamento × Equipe**; para cada um: `taxa_depto = Verba Total do depto ÷ Venda Total do depto`, depois `Verba Filial do depto = taxa_depto × Venda Filial do depto`; **somar** os resultados no grão do relatório. **Verba Total do depto** = `SUM(fVerba[VlrVerba])` (do próprio depto/equipe). **Venda Total do depto** = `SUM(fMargem[VlrVenda])` **sem** filtro de dUnidade (Matriz+Filial). **Venda Filial do depto** = `SUM(fMargem[VlrVenda])` **filtrado dUnidade = Filial**. Tratar denominador 0 → 0 (IFERROR). | fVerba + fMargem | R$ #.##0,00 |
| 3b | **Verba Matriz** | `[Verba Total (fVerba)] − [Verba Filial]` (a Matriz fica com o resto — dúvida 23a). | fVerba + fMargem | R$ #.##0,00 |

Observações de implementação: (1) o driver do rateio é a **venda total do depto** (Matriz+Filial),
confirmado na dúvida 23c; (2) `fVerba` não se liga a dUnidade, então o filtro de Filial/Matriz atua
**via fMargem** (que é quem tem o grão de Unidade) — a iteração por Departamento × Equipe é o ponto de
encontro dos dois fatos, ambos ligados a dDepartamento e dEquipe; (3) por definição `[Verba Filial] + [Verba Matriz] = [Verba Total]`, preservando o total Grupo já validado (R$ 1.175.854,81).

Medidas de apoio: `% Margem` = [Margem]/[Vendas]; `Vendas Matriz/Filial/Total
(Grupo)` via dUnidade; `Impostos Pagos` = SUM(fImpostoPago[VlrPago]); `Juros e
Descontos Financeiros` = SUM(fFinanceiro[VlrTitulo]); `Benefício Custo Empresa` =
SUM(fBeneficio[VlrCustoEmpresa]).

---

## Decisões de modelagem e justificativas
1. **"Grupo" do briefing = "Equipe"** (dúvidas 1/2). "Grupo" das planilhas =
   consolidação Matriz+Filial = medida DAX (não dimensão).
2. **Departamento = fornecedor/marca**, chave = **código** (dúvidas 3/5).
3. **N:N Departamento × Equipe** resolvida pelo grão de fMargem/fVerba — sem bridge.
4. **Múltiplas fatos por processo**, cada uma no seu grão, unidas por dimensões
   conformadas. 11 fatos, 8 dimensões.
5. **fVerba separada de fMargem** e sem dUnidade: verba não é discriminada por
   Matriz/Filial na fonte. Verba é redutor do CMV (dúvida 12).
6. **fBeneficio/fDespesa ligadas a dCentroCusto** (não dEquipe): a fonte tem
   centros não-equipe (Adm, Log., Equipe 10).
7. **Colunas de cálculo linha-a-linha**: só as **aditivas** ficam na fato; razões,
   percentuais e a Margem viram medida.
8. **Linhas de apoio do DRE (8,9,10,13,14,16) em 4 fatos temáticas** — não numa
   fato catch-all. Cada uma reflete um processo de negócio real, com dimensões
   conformadas (dEquipe/dUnidade/dCalendario/dConta) e descritores degenerados de
   baixa cardinalidade. Justificativa completa no histórico (H7).
9. **fFolhaPromotor retirada**: seu total (R$ 617.001,21 Matriz) não é a linha 8 do
   DRE (R$ 619.066,21) — falta o rateio da Equipe 10 e o benefício Combustível, que
   os arquivos curados já distribuem por equipe. Manter duas fatos para a mesma
   linha, com totais diferentes, era a inconsistência corrigida. O detalhe por
   Cargo permanece em fRemuneracaoGestao.
10. **`Total = Matriz + Filial` sempre medida DAX**, nunca linha, em todas as fatos
    (convenção uniforme de IdUnidade 1=Matriz, 2=Filial; Total sem IdUnidade próprio).
11. **Fonte de verdade da Filial das linhas 8-16**: aba `Resultado` do HUB filial
    (o usuário optou por não gerar arquivos curados de Filial). Limitação real: só
    total por equipe, sem detalhe de conta/componente — registrada, não inventada.
12. **Rateio Matriz/Filial da Verba resolvido em DAX, não na estrutura** (dúvida 23):
    `fVerba` permanece intacta (só a Verba Total, grão Equipe × Departamento × Mês, sem
    dUnidade). Filial não tem verba própria — recebe rateio proporcional à venda do depto
    (taxa que **varia por departamento**) e Matriz fica com o resto. Medidas `Verba Filial`
    (iteração Departamento × Equipe usando venda de fMargem como driver) e `Verba Matriz` = Total − Filial. Opção de NÃO materializar as 3 variantes (23b) evita
    linhas/colunas pré-agregadas no fato e mantém a aditividade do total Grupo.

---

## Validação do ETL (contagens, órfãos, alertas)
Script: `artefatos/scripts/etl_planilhas_padrao.py` → `planilhas_padrao/`
(**19 CSVs: 8 dimensões + 11 fatos**, UTF-8-SIG, `;`, decimal `,`).
Execução em 2026-07-03 (redesenho de coesão).

**Contagem de linhas por tabela:**

| Dimensão | Linhas | | Fato | Linhas |
|---|---|---|---|---|
| dCalendario | 30 | | fMargem | 126 |
| dEquipe | 7 | | fVerba | 55 |
| dUnidade | 2 | | fComissao | 13 |
| dEntidadeJuridica | 5 | | fBeneficio | 65 |
| dCentroCusto | 15 | | fDespesa | 241 |
| dBeneficio | 3 | | fFinanceiro | 80 |
| dDepartamento | 61 | | fImpostoPago | 28 |
| dConta | 248 | | fRemuneracaoGestao | 57 |
| | | | fDespesaEquipe | 104 |
| | | | fLogisticaRateio | 45 |
| | | | fRateioComercial | 34 |

**Chaves órfãs:** nenhuma (todas as FKs existem nas dimensões, incluindo os
membros `0` e `SEM_DETALHE` de dConta).
**Datas fora do período:** nenhuma.

**Conferências de negócio (batimento célula-a-célula com as fontes) — todas ✓:**

| Linha DRE | Matriz (CSV = esperado) | Filial (CSV = esperado, live HUB) |
|---|---|---|
| L8 fRemuneracaoGestao | 619.066,21 | 64.497,99 |
| L9 fDespesaEquipe (Direta) | 113.613,70 | 3.772,92 |
| L10 fDespesaEquipe (Reembolsável) | 929.265,83 | 0,00 |
| L13 fLogisticaRateio (Interna) | 709.986,10 | 116.942,66 |
| L14 fLogisticaRateio (Externa) | 1.004.425,48 | 224.392,84 |
| L16 fRateioComercial | 1.447.116,14 | 294.149,52 |

Âncoras por equipe (Equipe 1/Lutiner, Matriz): **L14 = R$ 123.035,99** ✓,
**L16 = R$ 175.744,36** ✓. Fatos maduros inalterados: fMargem Venda Total =
R$ 24.986.500,36 (Matriz 20.765.566,53 + Filial 4.220.933,83); fComissao =
R$ 419.381,62; fVerba = R$ 1.175.854,81. O ETL **autovalida a Filial ao vivo**
contra o HUB e aborta com alerta se qualquer total divergir >1 centavo.

**Alertas residuais:** nenhum.

---
---

# Histórico de decisões e correções

> Esta seção preserva o histórico de investigação e as correções sucessivas do
> projeto (fatos históricos, não o desenho atual — este já está descrito acima).
> Mantida para rastreabilidade das decisões.

## H1 — Estratégia inicial (8 fatos)
O modelo original tinha 8 fatos (fMargem, fVerba, fComissao, fBeneficio, fDespesa,
fFinanceiro, fImpostoPago, fFolhaPromotor), conectadas por dimensões conformadas,
resolvendo a N:N Departamento × Equipe pelo grão de fMargem/fVerba.

## H2 — Correção do bug fMargem / IdUnidade (2026-07-02)
Na 1ª versão, os arquivos `CMV Venda {Empresa} Abril 2026.xlsx` **sem** sufixo
`(filial)` foram rotulados como Matriz. Estava **errado**: eles exportam o **Total
consolidado do Grupo (Matriz + Filial)**. Somar com as linhas da Filial contava a
Filial **duas vezes** (Venda total inflada em R$ 29.207.434,19).
**Prova:** `CMV 04.2026 total.xlsx` (R$ 24.986.500,36) = arquivos sem sufixo;
`filial.xlsx` (R$ 4.220.933,83) = arquivos `(filial)`; `matriz.xlsx`
(R$ 20.765.566,53) = Total − Filial, **coluna a coluna** (Venda, CMV, Bonificação,
ICMS, PIS, COFINS). **Correção:** Filial = arquivo `(filial)` direto; Matriz =
Total − Filial por Equipe×Departamento×coluna; Total = medida DAX. Departamentos
com valor líquido negativo (devoluções > vendas) são legítimos e batem com o
consolidado-fonte — não são "floorados". Só fMargem foi alterada.

## H3 — Encargos (linha 6) e folha (linha 8) materializados (2026-07-02)
Os encargos de vendedores (G9/Férias/INSS/FGTS) viraram colunas aditivas em
fComissao (aba `Comissão` dos HUB); a folha de promotores/gestão virou a fato
`fFolhaPromotor` (aba `Fl gerentes e promotores`). Linha 6 reconstruída bateu
exatamente (Matriz R$ 625.518,65 + Filial R$ 105.594,01).

## H4 — Lacuna das linhas 13/14/16 e a virada para arquivos curados (2026-07-02)
Investigando divergências nas linhas 14 e 16, o engenheiro-dax decifrou as
fórmulas-fonte do HUB e confirmou os valores corretos (Equipe 1: L14 R$ 123.036,
L16 R$ 175.744), mas provou que reproduzi-los exigia fontes ausentes do modelo (aba
`Fl adm`, abas granulares `Comercial/Adm/Diretoria/Financeira/Log.`, e uma "Taxa
Trademaster" que estava mapeada na linha errada). O usuário então revelou o
`Dashboard Lutiner.pbix` com **arquivos curados/validados** (`claude files\`) que já
trazem o valor final por equipe. Correções que os curados confirmam: **L14 exclui a
Equipe 7 (Canal Flex), não a Equipe 1**; **L16 sem exclusão** (taxa única a todas as
equipes); **Taxa Trale Master compõe a L16**, não a L9; **L8 vem com o valor real por
equipe** (não rateio proporcional). A tentativa intermediária de decifrar o HUB
(fatos `fFolhaAdm`/`fDespesaEstrutural`) foi **descartada**.

Prova de que fDespesa (cross-tab) **não** serve para as linhas 9/10: L9 dava
R$ 223.327,97 (correto R$ 113.613,70) e L10 dava R$ 61.283,30 (correto R$ 929.265,83).

## H5 — Filial das linhas 8-16 decifrada do HUB (2026-07-02)
O usuário optou por **não** gerar arquivos curados de Filial. A aba `Resultado` do
HUB `Resultado 04.2026 filial.xlsx` é o DRE gerencial final por equipe da Filial
(rows 12,13,14,17,18,20 = ordens 8,9,10,13,14,16; colunas C,E,G,I,K,M = Equipe 1-6;
sem Equipe 7). Validado por 6 caminhos independentes (consistência entre HUBs;
célula-a-célula com a aba `Rateio`; reconciliação Grupo = Matriz + Filial; taxa
única 0,069688 da L16; âncora de venda R$ 4.220.933,83; âncora de folha
R$ 64.497,99). **Limitação real:** a Filial só fornece o total por equipe, sem
detalhe de Componente/Conta — registrada, não inventada.

## H6 — Fato intermediária: fDRELinha (catch-all) — SUBSTITUÍDA
As correções H4/H5 foram inicialmente materializadas numa **única fato genérica
`fDRELinha`** (colunas `Ordem` = número da linha do DRE, `Item`, `Detalhe`/
`Componente` texto solto, `ContaCod`), com dimensão `dLinhaDRE`. Ela funcionava e
fechava todos os totais, **mas violava o padrão do modelo**: misturava 6 linhas do
DRE não relacionadas numa só tabela, chaveadas por um número de linha sem
significado dimensional, guardando valores semi-agregados por linha — exatamente o
antipadrão que a regra 4 do projeto proíbe. Foi **substituída** no redesenho H7.

## H7 — Redesenho de coesão: 4 fatos temáticas (2026-07-03)
`fDRELinha` foi decomposta em **4 fatos temáticas** coesas com o resto do modelo, e
`fFolhaPromotor` foi retirada. Nada dos totais já validados foi perdido — todos
rebatem exatamente (ver Validação).

| De (antes) | Para (agora) | Grão | Dimensão de detalhe |
|---|---|---|---|
| fDRELinha[Ordem=8] + fFolhaPromotor | **fRemuneracaoGestao** | Equipe × Unidade × Cargo × Componente | Cargo/Componente degenerados |
| fDRELinha[Ordem=9/10] | **fDespesaEquipe** | Equipe × Unidade × Conta × TipoDespesa | **dConta** (real) + TipoDespesa |
| fDRELinha[Ordem=13/14] | **fLogisticaRateio** | Equipe × Unidade × TipoLogistica × Componente | degenerados |
| fDRELinha[Ordem=16] | **fRateioComercial** | Equipe × Unidade × Componente | Componente degenerado |
| dLinhaDRE | *(retirada)* | — | linha do DRE agora implícita na fato + Tipo |

**Decisões do redesenho:**
- **Linha 8 — fFolhaPromotor retirada, não reaproveitada.** Motivo técnico: seus
  totais nunca coincidiram com a linha 8 do DRE (617.001,21 vs 619.066,21 na Matriz;
  diferença = rateio da Equipe 10 + benefício Combustível, já distribuídos por
  equipe nos arquivos curados). Além disso, o engenheiro-dax já havia repontado a
  medida da linha 8 para `fDRELinha`, deixando `fFolhaPromotor` órfã. Mantê-la seria
  preservar a redundância inconsistente. O detalhe por Cargo (Gestores/Promotores)
  sobrevive em fRemuneracaoGestao.
- **Linhas 9/10 — dConta reutilizada.** O arquivo curado traz ContaCod/Conta reais,
  então a fato usa a dimensão dConta (mesmo padrão maduro de fDespesa), com dois
  membros especiais para casos sem código (`0` = rateio compartilhado; `SEM_DETALHE`
  = linhas da Filial). O discriminador 9-vs-10 é a coluna degenerada `TipoDespesa`.
- **Linhas 13/14/16 — descritores degenerados.** `Componente` (3-4 valores),
  `TipoLogistica` e `TipoDespesa` são degenerate dimensions: baixa cardinalidade,
  sem código natural, específicos de uma única fato. Promovê-los a dimensão só criaria
  mini-tabelas snowflake sem conformidade (nenhum é compartilhado). Alternativa
  `dComponente` considerada e descartada por isso (e porque a assimetria de grão
  Matriz/Filial seria absorvida por membros sentinela artificiais).
- **dLinhaDRE retirada.** Com cada linha do DRE morando numa fato temática (1:1 ou
  discriminada por Tipo natural), a dimensão genérica de "número da linha" perdeu a
  razão de existir. As medidas DAX passam a somar direto a fato (ou filtrar pelo Tipo).

**Auditoria de consistência do restante do modelo (sem outras mudanças necessárias):**
grãos claros e documentados em todas as 11 fatos; aditividade correta (fMargem
Matriz+Filial=Total sem dupla contagem — H2; as 4 novas fatos idem); convenção
Matriz/Filial uniforme (IdUnidade 1/2, Total sempre medida); nomenclatura f/d e
colunas técnicas pt-BR sem acentos conformes. Limitação conhecida remanescente:
`fVerba` sem granularidade de Unidade (fonte não discrimina), o que torna as linhas
5/7/11/15/17 não-aditivas por Unidade isolada (o total Grupo está sempre correto) —
é limitação de fonte, não de modelagem.
