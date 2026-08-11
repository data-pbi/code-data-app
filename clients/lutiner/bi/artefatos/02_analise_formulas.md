# Análise de Fórmulas — Lutiner (Distribuidora)

> Base: `planilhas_origem/` (37 arquivos, abril/2026), `00_contexto_cliente.md`, `01_inventario.json`.
> Script reutilizável: `artefatos/scripts/extrai_formulas.py` (modos `--resumo`, `--refs`, `--texto`, `--dump`; usa `openpyxl` com `data_only=False`).
> Método: análise de 1-2 arquivos representativos por grupo. Fórmulas lidas literais; regiões classificadas em input / cálculo linha-a-linha / lookup / subtotal / apoio.

## Observação metodológica crítica (corrige o inventário)
O `01_inventario.json` registra `links_externos = 0` para todos os arquivos. **Isso está incorreto.** As
planilhas usam referências externas *indexadas* no formato `'[1]Aba'!Célula`, que o inventário não
detectou. A leitura direta do mapa de links externos do openpyxl (`wb._external_links`) revela uma
teia densa de dependências **entre arquivos**. Toda a análise abaixo se baseia nesse mapa real, não no
inventário. As dependências não são cópia de valores: são fórmulas vivas apontando para outros `.xlsx`.

> **Atenção — o número do índice `[n]` NÃO é global.** Cada arquivo tem seu próprio mapa de links.
> Ex.: em `CMV 04.2026 total.xlsx`, `[2]` = `Verbas.xlsx`; já em `CMV 04.2026 filial.xlsx`, `[2]` =
> `CMV 04.2026 total.xlsx`; e em `CMV 04.2026 matriz.xlsx`, `[1]` = `CMV 04.2026 total.xlsx` e `[2]` =
> `CMV 04.2026 filial.xlsx`. Sempre resolver o `[n]` pelo mapa do arquivo em questão antes de interpretar.

---

## Grafo de dependências

### Arquivo → arquivo (fluxo de dados, abril/2026)
Legenda de papéis: **[ERP]** export bruto de sistema · **[CALC]** planilha de cálculo intermediária · **[HUB]** DRE final.

```
CAMADA 1 — EXPORTS BRUTOS (input)          CAMADA 2 — CÁLCULO            CAMADA 3 — DRE
CMV Venda {Lutiner,Lanandele,Mirandele,                                   
 Neduda,Neluse,Sadile} [ERP] ------------> CMV 04.2026 matriz [CALC] --+
CMV Venda Canal Flex [ERP] --------------> (aba Equipe 1..7)            |
CMV Venda ...(filial) [ERP] -------------> CMV 04.2026 filial [CALC] ---+--> Resultado 04.2026 matriz [HUB]
Verbas.xlsx [input] ---------------------> CMV 04.2026 total [CALC]     |    (aba "Resultado Matriz" = DRE)
                                                                        |
AJUSTES-BALANCETE (MAYCON&DANILO) [input]-> Despesas 04.2026 [CALC] ----+--> Resultado 04.2026 filial [HUB]
AJUSTES-BALANCETE [input] ---------------> Despesas 04.2026 filial[CALC]+    (aba "Resultado filial")
                                                                        |
Comissões e Base de Cálculo [input] ------------------------------------+  (via [30] -> aba Comissão)
DESPESA G9 - ABRIL 2026 CF [input] -------------------------------------+  (via [31] -> aba Comissão col H)
Benefícios / Benefícios filial [input] --------------------------------+  (via [32] -> aba Benefícios)
Amortizações [input] --------------------------------------------------+  (via [33])
Diárias e Refeições Motoristas [input] --------------------------------+  (via [34])
Impostos {SADILE,LUREPRE,CLAUDIROSE} [ERP] ----------------------------+  (via [35-37])
Juros {matriz,filial}x{lutiner,lanandele} [ERP] -----------------------+  (via [38-39])
Despesas Bancárias [ERP] ----------------------------------------------+  (via [40])
Plano de contas.xlsx (NÃO fornecido) ----------------------------------+  (via [29])
```

- **`Resultado 04.2026 matriz.xlsx` é o HUB central** (19.758 fórmulas, 55 abas): consome ~14 arquivos + históricos.
- **`Resultado 04.2026 filial.xlsx`** (12.980 fórmulas, 37 abas): idêntico em estrutura, escopo Filial Juazeiro; referencia a matriz `[2]` para consolidar o "Grupo".
- **Consolidação Matriz+Filial**: a aba `Resultado Grupo` (dentro do arquivo matriz) faz `='Resultado Matriz'!C5 + [6]Resultado!C5` (`[6]` = Resultado filial). Ou seja, **"Grupo" = Total = Matriz + Filial**.
- **Trio CMV (matriz/filial/total)**: o arquivo **total** é a base (puxa venda/custo/impostos do ERP e verba de `Verbas.xlsx`); o **filial** puxa venda do ERP filial e **ratea** a verba a partir do total; o **matriz** é derivado por diferença (`total − filial`) em praticamente todas as colunas. Ver a nota "cálculo da Verba (revisado)" na seção CMV consolidado.
- **Referências a meses anteriores**: as abas "Total equipes", "Equipe 0X" (EVOLUÇÃO) apontam para arquivos `Resultado MM.AAAA` de 2025/2026 em `D:\Dropbox\...` — **arquivos NÃO fornecidos** na pasta. As colunas de evolução histórica não são reproduzíveis com os dados atuais (ver dúvida 13).

### Aba → aba (interno, dentro dos HUB — abril)
```
Resultado Matriz  <- Equipes, Equipes reembolsáveis, Financeira, Fl gerentes e promotores,
                     Rateio, Comissão, Benefícios, Resultado Grupo   (monta as 17 linhas do DRE)
Rateio            <- Resultado Matriz(vendas), Fl adm, Log.int/ext, Comercial, Adm, Diretoria,
                     Financeira, Benefícios, Total equipes   (distribui custos por % de venda)
Comissão          <- Fl vendas (INSS/FGTS/férias) + [30]Comissões + [31]DESPESA G9
Fl gerentes e promotores <- Fl gerentes e promoto Lanandele / ...Lutiner
Fl vendas         <- Fl vendas Lanandele / Fl vendas Lutiner
Resultado Grupo   <- Resultado Matriz + [6]Resultado(filial)
Despesas          <- Report (VLOOKUP por código de conta); Report <- [1]Planilha1 (ajustes)
CMV aba Equipe N  <- [1]Report (venda/custo/impostos) + [2]Verbas + [3]Resultado Matriz (% comissão)
```

---

## Grupo: Vendas / CMV brutos por empresa (13 arquivos `CMV Venda ...`)
### Estrutura
Um arquivo por empresa/marca × (Matriz | Filial): Lutiner, Lanandele, Mirandele, Neduda, Neluse,
Sadile (+ Canal Flex só Matriz). Aba única **`Report`** = export do ERP ("Período: 01/04/2026 A 30/04/2026").
0 fórmulas — é dado puro digitado/exportado.
### Lógica de negócio identificada
Linha = **Departamento** (fornecedor/marca: DISTRIBUICAO UNILEVER, GALLO, YPÊ...). Cabeçalho: CÓD | DEPARTAMENTO | VALOR (venda) | CUSTO MEDIO | CUSTO MEDIO BNF | VALOR/%LUCRO CUSTO MÉDIO | CUSTO ÚLTIMA ENTRADA | VALOR/%LUCRO ÚLTIMA | VALOR ICMS | VALOR PIS | VALOR COFINS. Última linha = `TOTAL >>`.
| Região/Coluna | Fórmula típica | Significado de negócio |
|---|---|---|
| A (CÓD) | valor digitado (ex.: 24, 57) | código do departamento/fornecedor (chave de cruzamento) |
| E VALOR | valor | venda líquida do fornecedor no mês |
| G CUSTO MEDIO | valor | CMV a custo médio |
| K/N | valor / % | lucro a custo médio (R$ e %) |
| U/V/X | valores | ICMS, PIS, COFINS destacados na venda |
| linha TOTAL >> | (digitada, sem fórmula) | **NÃO importar** — é agregação |
### Candidatos a fato
**Fato de venda por departamento** (grão: Empresa × Departamento × Mês × Matriz/Filial): venda,
custo médio, custo última entrada, ICMS, PIS, COFINS. É o grão transacional mais fino disponível.
### Candidatos a dimensão
Departamento (CÓD + nome fornecedor); Empresa/Equipe (pelo nome do arquivo); Matriz/Filial (sufixo "(filial)").

---

## Grupo: CMV consolidado / Margem por departamento (`CMV 04.2026 matriz|filial|total`)
### Estrutura
Abas `Equipe 1..7` (uma por empresa) + `Capa`. Matriz = 7 equipes; **Filial = 6** (sem Canal Flex).
Título de cada aba: "ANÁLISE DAS MARGENS POR DEPARTAMENTO". ~1.071 fórmulas/aba, padrão idêntico linha-a-linha
**exceto a coluna I VERBAS**, que é calculada de forma diferente em cada um dos três arquivos (ver abaixo).
Mapeamento fixo: Equipe 1=LUTINER, 2=LANANDELE, 3=MIRANDELE, 4=NEDUDA, 5=NELUSE, 6=SADILE, 7=CANAL FLEX / SADILE FLEX.
### Lógica de negócio identificada
Cada linha = um Departamento (81 fornecedores, **mesma lista nas 7 equipes** — confirmado). Puxa a venda/custo/impostos do arquivo bruto `[1]Report`. A **verba** tem origem distinta em cada arquivo do trio: no **total** vem de `Verbas.xlsx`; no **filial** é rateada; no **matriz** é a diferença (ver nota abaixo).
| Região/Coluna | Fórmula típica (linha 5) | Significado de negócio |
|---|---|---|
| D VENDA | `=IFERROR(VLOOKUP($B5,[1]Report!$A$7:$X$17,5,0),0)` | venda do depto (lookup no CMV Venda por CÓD) |
| E CMV | `=VLOOKUP($B5,[1]Report...,7,0)` | CMV a custo médio |
| F %S/V | `=E5/D5` | CMV como % da venda |
| G CMV BONIFICAÇÃO | `=VLOOKUP($B5,[1]Report...,10,0)` | custo de bonificação |
| **I VERBAS — arq. `total`** | `=IFERROR(VLOOKUP($B5,'[2]04-2026'!$A$5:$C$13,3,0),0)` | verba negociada do fornecedor: VLOOKUP direto em `Verbas.xlsx` (`[2]`), **faixa varia por equipe** (Eq.1 `A5:C13`, Eq.4 `D5:F15`, etc. — ver Grupo Verbas). É o valor "cheio" da verba total do depto. |
| **I VERBAS — arq. `filial`** | `=IFERROR('[2]Equipe 1'!J5*D5,0)` | **rateio** da verba: `[2]` = arquivo `total`; `'[2]Equipe 1'!J5` = coluna J (%S/V da verba) da MESMA equipe/linha no total = `verba_total/venda_total`; `D5` = venda da filial no depto. Ou seja **verba filial = (verba total ÷ venda total) × venda filial**. |
| **I VERBAS — arq. `matriz`** | `='[1]Equipe 1'!I5-'[2]Equipe 1'!I5` | **diferença**: `[1]` = arquivo `total`, `[2]` = arquivo `filial`. **verba matriz = verba total − verba filial** (mesmo padrão "Total − Filial = Matriz" de Vendas/Margem). |
| J %S/V (verba) | `=I5/D5` | verba como % da venda. No arquivo `total` é o **driver do rateio** usado pela filial (col. J acima). |
| K IMPOSTOS | `=VLOOKUP(...,21)+VLOOKUP(...,22)+VLOOKUP(...,24)` | ICMS+PIS+COFINS |
| M COMISSÃO | `=N5*D5` | comissão = % × venda |
| N %comissão | `=$N$86` (`=$N$86 ='[3]Resultado Matriz'!$D$10`) | % de comissão vindo do DRE |
| O MARGEM | `=D5-E5+I5-K5-M5` | **margem = venda − CMV + verbas − impostos − comissão** |
| linha 86 TOTAL | `=SUM(D5:D85)` | subtotal por equipe → **NÃO importar** (vira medida) |
| linha 88 (só arq. `total`) | `=I86-'[2]04-2026'!$C$14` | linha de **conferência/validação**: soma da verba vs total da faixa em `Verbas.xlsx` — apoio, **NÃO importar** |

**Nota — cálculo da Verba (revisado, com evidência célula a célula).** A versão anterior desta análise afirmava
que a Verba vinha de um VLOOKUP direto em `Verbas.xlsx` igual para Matriz e Filial. **Isso estava incorreto.**
Extração real (`openpyxl`, `data_only=False`) da coluna I das abas Equipe:

- **Verba Total** (`CMV 04.2026 total.xlsx`, `Equipe 1`!`I5`): `=IFERROR(VLOOKUP($B5,'[2]04-2026'!$A$5:$C$13,3,0),0)`,
  com `[2]` = `Verbas.xlsx`, aba `04-2026`. É a única das três que lê a fonte de verba. A faixa muda por equipe
  (ex.: `Equipe 4`!`I5` = `...VLOOKUP($B5,'[2]04-2026'!$D$5:$F$15,3,0)`).
- **Verba Filial** (`CMV 04.2026 filial.xlsx`, `Equipe 1`!`I5`): `=IFERROR('[2]Equipe 1'!J5*D5,0)`, com `[2]` =
  `CMV 04.2026 total.xlsx`. Componentes:
  - **Numerador da taxa** = `'[2]Equipe 1'!I5` = verba total do depto (vinda de `Verbas.xlsx`).
  - **Denominador da taxa** = `'[2]Equipe 1'!D5` = venda total do depto no arquivo `total`
    (numericamente `venda_total = venda_matriz + venda_filial`; verificado: `Equipe 1` D86 total 3.228.957,44 =
    matriz 2.521.864,75 + filial 707.092,69).
  - **Taxa** = `'[2]Equipe 1'!J5 = I5/D5` = verba total ÷ venda total (participação da verba na venda, nível consolidado).
  - **Base aplicada** = `D5` (deste arquivo filial) = venda da filial no depto.
  - Portanto **Verba Filial(depto) = (Verba Total(depto) ÷ Venda Total(depto)) × Venda Filial(depto)** — rateio
    proporcional à venda da filial. Verificado numericamente em vários deptos (ex.: cód 57: taxa 0,027628 × venda filial
    508.517,87 = verba filial 14.049,57 — bate exato).
- **Verba Matriz** (`CMV 04.2026 matriz.xlsx`, `Equipe 1`!`I5`): `='[1]Equipe 1'!I5-'[2]Equipe 1'!I5`, com `[1]` =
  `CMV 04.2026 total.xlsx` e `[2]` = `CMV 04.2026 filial.xlsx`. Ou seja **Verba Matriz = Verba Total − Verba Filial**.

**Conferência do padrão Total − Filial = Matriz (soma da equipe 1, coluna I):**
`Total 96.146,75 − Filial 21.981,08 = 74.165,67 = Matriz 74.165,67` (bate exato). A única verba de input é a do
arquivo `total` (de `Verbas.xlsx`); Filial é derivada por rateio; Matriz é derivada por diferença. Ver dúvida 23
para confirmar a intenção de negócio do rateio.

### Candidatos a fato
`fMargem` grão Equipe × Departamento × Matriz/Filial: venda, CMV, bonificação, verba, impostos, comissão, margem. (Mesmo grão do grupo anterior, já enriquecido.)
Observação de modelagem: a verba só existe como input no nível **Total/fornecedor**; Matriz e Filial são desdobramentos calculados (rateio + diferença) — decidir se armazenar como valor derivado no fato ou recalcular por medida DAX (ver dúvida 23).
### Candidatos a dimensão
Departamento (81 CÓD — nome repete entre códigos, ver dúvida 5); Equipe/Empresa (7); Matriz/Filial.

---

## Grupo: Despesas / Balancete (`Despesas 04.2026`, `Despesas 04.2026 filial`)
### Estrutura
2 abas: `Despesas` (matriz cruzada) e `Report` (balancete bruto). ~3.900 fórmulas.
### Lógica de negócio identificada
`Report` = balancete do ERP agrupado por **centro de custo** (01.001=DIRETORIA, 01.002=ADMINISTRACAO, ...) com conta contábil (código, descrição, valor). Alguns valores têm ajustes manuais somados (`=11061.35+[1]Planilha1!$B$17`, `=35040+385+1202+...`). `[1]Planilha1` = arquivo AJUSTES-BALANCETE.
`Despesas` = **matriz Conta × Centro de custo** (colunas: Diretoria, Adm, Log.Int, Log.Ext, Comercial, Equipe 1..7, Equipe 10, Desp. Ree).
| Região/Coluna | Fórmula típica | Significado de negócio |
|---|---|---|
| B (código) | 210, 210001... | plano de contas (conta contábil) |
| D..Q | `=IFERROR(VLOOKUP($B4,Report!$B:...,col,0),0)` | valor da conta rateado no centro de custo |
| Report D | `=SUM(D2:D7)` / `=valor+[1]Planilha1!$B$17` | soma por centro de custo + ajustes manuais |
### Candidatos a fato
`fDespesa` grão Conta contábil × Centro de custo × Matriz/Filial × Mês: valor da despesa.
### Candidatos a dimensão
Plano de contas (código + descrição); Centro de custo (Diretoria/Adm/Log/Comercial/Equipe 1-7/10/Ree); Matriz/Filial.

---

## Grupo: Resultado / DRE (`Resultado 04.2026 matriz`, `Resultado 04.2026 filial`) — HUB
### Estrutura
Arquivo central. Aba **`Resultado Matriz`** (e `Resultado filial`, `Resultado Grupo`) = **o DRE gerencial**,
colunas = 7 Equipes (R$ e %S/V), linhas = as 17 métricas do briefing (numeração idêntica). Demais abas
(`Comissão`, `Rateio`, `Benefícios`, `Equipes`, `Equipes reembolsáveis`, `Fl ...`, `Log. int/ext`, `Adm`,
`Comercial`, `Financeira`, `Diretoria`) são as memórias de cálculo que alimentam o DRE. Abas "EVOLUÇÃO"
(`Total equipes`, `Equipe 0X`) = histórico mensal (puxam meses anteriores externos — fora do escopo atual).
### Lógica de negócio identificada — as 17 linhas do DRE (coluna C = Equipe 1)
| Linha DRE | Fórmula (Equipe 1) | Significado |
|---|---|---|
| 1 Vendas menos devoluções | `='[1]Equipe 1'!$D$86` | venda líquida (total da aba CMV) |
| 2 CMV a custo médio | `='[1]Equipe 1'!$E$86` | custo dos produtos vendidos |
| 3 Verbas a receber | `='[1]Equipe 1'!$I$86` | verbas de fornecedores (redutor) |
| 4 Impostos sobre venda | `='[1]Equipe 1'!$K$86` | ICMS+PIS+COFINS |
| 5 CMV com verbas e impostos | `=C6-C7+C8` | **CMV líquido = CMV − verbas + impostos** |
| 6 Remun. c/ encargos vendedores | `=Comissão!N5` | custo total vendedores (aba Comissão) |
| 7 Margem | `=C5-C9-C10` | **margem = venda − CMV líq − remun. vendedores** |
| 8 Remun. promotores e gestão | `='Fl gerentes e promotores'!N7 + Benefícios!D14` | remuneração+benefícios promotores |
| 9 Despesas diretas equipes | `=Equipes!F19` | despesas diretas (aba Equipes) |
| 10 Despesas reembolsáveis | `='Equipes reembolsáveis'!F42` | reembolsos das equipes |
| 11 Resultado direto equipes | `=C11-C12-C13-C14` | margem − remun.promot − desp.diretas − reembolsáveis |
| 12 Provisão perdas/inadimplência | `=0.25%*C5` | **0,25% fixo sobre a venda** (ver dúvida 9) |
| 13 Custo logística interna | `=Rateio!E5` | rateio log. interna |
| 14 Custo logística externa | `=Rateio!E9` | rateio log. externa |
| 15 Resultado direto da operação | `=C15-C16-C17-C18` | result. equipes − provisão − log.int − log.ext |
| 16 Rateio comercial/adm/financeiro | `=((RG!Q20+Q21+Q23+Q24)/RG!Q5)*C5` | rateio proporcional à venda da equipe |
| 17 Resultado antes IR e CSLL | `=C19-C20` | resultado final gerencial |
| linhas 22-36 | rótulos EBITDA, IR, Lucro líq., Consórcios, Depreciações, Investimentos | **fora dos 17 grupos do briefing** (ver dúvida 14) |
| coluna D,F,H... (%S/V) | `=C5/$C$5` | cada valor como % da venda da equipe |

**Aba Comissão** (linha 5, Equipe 1): base = `[30]Planilha1!C7` (Comissões e Base de Cálculo); comissão gerada = `[30]Planilha1!D7`; provisão 13º = `8,33%*D5`; G9 = `[31]MATRIZ!$L$14+$L$16` (DESPESA G9); férias/INSS/FGTS = `Fl vendas`. Custo total N5 = `D5+F5+L5`.

**Aba Rateio**: distribui custos de estrutura entre as 7 equipes **proporcionalmente à venda** (`=$D$8*E4/$L$4`, onde E4 = venda da equipe, L4 = venda total). Cobre log. interna, log. externa, comercial, administração, depreciação, financeiro, IR e "Equipe 10". Alguns drivers usam base parcial (excluem Equipe 1 — ver dúvida 10).
### Candidatos a fato
Não é fato de grão fino — é o **resultado já agregado por linha do DRE × Equipe** (memória de cálculo).
As linhas totalizadoras (5, 7, 11, 15, 17 etc.) são **fórmulas de composição → viram medidas DAX**, NÃO dados.
O grão fino que sustenta o DRE vem dos grupos CMV (vendas/margem) e Despesas.
### Candidatos a dimensão
Métrica do DRE (17 linhas — vira estrutura/dimensão de conta gerencial); Equipe; Matriz/Filial/Grupo(=Total).

---

## Grupo: Verbas (`Verbas.xlsx`)
### Estrutura
80 abas, uma por mês (`MM-AAAA`, de 12/2023 a 05/2026). Cada aba: **várias tabelas pequenas de
"VERBA DE FORNECEDORES", uma por equipe**, dispostas em duas colunas de tabelas (esquerda A:C, direita D:F).
Só ~7 fórmulas/aba (subtotais). Consumida apenas pelo arquivo `CMV 04.2026 total.xlsx` (`[2]`), aba `04-2026`.
### Lógica de negócio identificada
Confirmado pelo usuário (dúvida 11): **cada tabela = uma equipe** (não é "lista principal + lista secundária").
Layout da aba `04-2026`:
| Faixa | Equipe | Consumida no `total` por |
|---|---|---|
| `A5:C13`  | Equipe 1 — Lutiner   | `Equipe 1`!`I5` = `VLOOKUP($B5,'[2]04-2026'!$A$5:$C$13,3,0)` |
| `A17:C25` | Equipe 2 — Lanandele | `Equipe 2` (faixa própria) |
| `A29:C37` | Equipe 3 — Mirandele | `Equipe 3` |
| `D5:F15`  | Equipe 4 — Neduda    | `Equipe 4`!`I5` = `VLOOKUP($B5,'[2]04-2026'!$D$5:$F$15,3,0)` |
| `D20:F28` | Equipe 5 — Neluse    | `Equipe 5` |
| `D32:F...`| Equipe 6 — Sadile    | `Equipe 6` |
| Região/Coluna | Conteúdo | Significado |
|---|---|---|
| col código (A ou D) | código do fornecedor/depto | chave do VLOOKUP (cruza com CÓD do depto) |
| col nome (B ou E) | "16 - BAHIAMIDO" | nome do fornecedor |
| col valor (C ou F) | valor | **verba do fornecedor no mês** (valor "cheio"/total) |
| linha `TOTAL` = `SUM(...)` | subtotal por equipe | **NÃO importar** (usada na linha 88 de conferência do CMV total) |

**Correção da análise anterior:** o VLOOKUP em `A5:C13` NÃO era "só a tabela da esquerda ignorando a direita".
Cada equipe do CMV `total` lê a **faixa da sua própria tabela** (Lutiner→`A5:C13`, Neduda→`D5:F15`, etc.). Não há
verba não capturada por esse motivo; a lista oficial de verba do mês é o conjunto das 6 tabelas (uma por equipe).
Esta é a **fonte única de verba** do modelo — Matriz e Filial não têm verba própria: são derivadas dela
(Filial por rateio, Matriz por diferença; ver seção CMV consolidado e dúvida 23).
### Candidatos a fato
`fVerba` grão Equipe × Departamento × Mês: valor da verba (nível Total). (Único arquivo com histórico multi-mês real disponível.)
### Candidatos a dimensão
Departamento/Fornecedor (código); Equipe; Tempo (mês).

---

## Grupo: Remunerações & Encargos (`Comissões e Base de Cálculo`, `DESPESA G9`)
### Estrutura / Lógica
- **Comissões e Base de Cálculo** (`Planilha1`): por Equipe, com linhas separadas para Matriz e "- Juazeiro" (filial): Base de Cálculo (vendas), Total de Comissões, Percentual, CMV. Fonte `[30]` da aba Comissão.
- **DESPESA G9** (20 abas): remunerações "G9" (grupo de contas 210.010/013) por equipe; fonte `[31]` da coluna H (Remunerações G9) da aba Comissão. Significado de "G9" a confirmar (dúvida 19).
### Candidatos a fato / dimensão
`fComissao` grão Equipe × Matriz/Filial: base, comissão, %; dimensão Equipe.

---

## Grupo: Benefícios (`Benefícios`, `Benefícios filial`)
### Estrutura / Lógica
Aba `BENEFÍCIOS`: linhas = tipo de benefício (Vale Transporte, Combustível, Transporte...), com "Valor pago / descontado / **Custo empresa**"; colunas = Equipe 1..6 (centro de custo 4001-4006). Fonte `[32]` da aba Benefícios do DRE.
### Candidatos a fato / dimensão
`fBeneficio` grão Benefício × Equipe × Matriz/Filial: custo empresa; dimensões Benefício, Equipe (centro de custo).

---

## Grupo: Impostos pagos (`Impostos SADILE`, `Impostos LUREPRE`, `Impostos CLAUDIROSE`)
### Estrutura / Lógica
Aba `Report` = export ERP "718 - Contas Pagas", analítico por conta (PIS 100011, COFINS 100012...), por **entidade jurídica** (SADILE/LUREPRE/CLAUDIROSE = razões sociais/CNPJs, "Filial: 50"). Fonte `[35-37]` do DRE (linha financeira/impostos). Praticamente dados (1 fórmula = subtotal).
### Candidatos a fato / dimensão
`fImpostoPago` grão Conta × Entidade × Mês: valor pago; dimensões Entidade jurídica (dúvida 8), Conta.

---

## Grupo: Financeiro — Juros & Bancárias (`Juros {matriz,filial}x{lutiner,lanandele}`, `Despesas Bancárias`)
### Estrutura / Lógica
`Juros ...` (aba `Report`): "718 - Contas Pagas" por dia — Data | Qtde Títulos | Valor Título | Valor Desc. Fin. (juros/descontos financeiros pagos), por filial ('1') e empresa. `Despesas Bancárias` (17 abas): tarifas bancárias. Fontes `[38-40]` da linha financeira do DRE.
### Candidatos a fato / dimensão
`fFinanceiro` grão Data × Empresa × Matriz/Filial: valor de juros/tarifa; dimensões Tempo, Empresa.

---

## Grupo: Apoio (`Amortizações`, `Diárias e Refeições Motoristas`, `AJUSTES-BALANCETE` ×2)
### Estrutura / Lógica
- **Amortizações**: parcelas de financiamento de veículos/ativos (PAINEL SOLAR, CAMINHÃO Nº...), por EQUIPE/setor (Filial Juazeiro, Logística Externa). Fonte `[33]` do DRE.
- **Diárias e Refeições Motoristas**: diárias de motoristas (logística). Fonte `[34]`.
- **AJUSTES-BALANCETE** (2 arquivos, incl. "MAYCON & DANILO"): pivô de ajustes manuais por conta (`RESUMO CONTAS`: código conta → Soma de Valor). Alimentam o `Report` de Despesas. **Dois arquivos concorrentes** — ver dúvida 20.
### Candidatos a fato / dimensão
Amortizações → `fAmortizacao` (Ativo × Equipe × Parcela). Ajustes → linha de correção sobre despesas (apoio, não fato próprio).

---

## Glossário de termos do cliente
| Termo (na planilha) | Significado provável |
|---|---|
| **Equipe 1..7** | equipe de vendas atrelada a uma empresa/marca: 1=Lutiner, 2=Lanandele, 3=Mirandele, 4=Neduda, 5=Neluse, 6=Sadile, 7=Canal Flex / Sadile Flex |
| **Departamento** | fornecedor/marca distribuída (DISTRIBUICAO J.MACEDO, UNILEVER, YPÊ...); ~81 códigos, mesmos em todas as equipes |
| **Grupo** (na planilha) | **consolidação Matriz + Filial** (aba "Resultado Grupo", "TOTAL DO GRUPO"). ⚠️ Diverge do briefing, que chama "Grupo" de produto/BU — ver dúvida 1 |
| **Matriz / Filial** | Matriz (7 equipes) vs Filial Juazeiro (6 equipes); reportadas separadas e no Total (=Grupo) |
| **Verba** | verba de fornecedor (bonificação/acordo comercial) — entra como **redutor** do CMV. Input só no nível Total (`Verbas.xlsx`); Filial = rateio pela venda; Matriz = Total − Filial |
| **CMV / custo médio** | custo da mercadoria vendida, a custo médio (vs custo última entrada) |
| **Bonificação (BNF)** | custo de mercadoria dada em bonificação |
| **%S/V** | percentual sobre vendas (todo valor do DRE tem sua % s/ venda) |
| **Comissão / base de cálculo** | comissão de vendas; base = vendas da equipe |
| **G9** | grupo de remunerações (contas 210.010/013) — significado exato a confirmar (dúvida 19) |
| **Rateio** | distribuição de custos de estrutura entre equipes, proporcional à venda |
| **Centro de custo** | Diretoria/Adm/Log.Int/Log.Ext/Comercial/Equipe 1-7/Equipe 10/Desp.Ree |
| **Desp. Ree / reembolsáveis** | despesas reembolsáveis das equipes |
| **Report** | nome padrão da aba de export bruto do ERP |
| **SADILE / LUREPRE / CLAUDIROSE** | razões sociais/CNPJs (aparecem em Impostos) — mapeamento p/ equipes a confirmar (dúvida 8) |
| **Provisão de perdas** | 0,25% fixo sobre a venda |
| **718 - Contas Pagas** | relatório-fonte do ERP para impostos/juros pagos |
</content>
</invoke>
