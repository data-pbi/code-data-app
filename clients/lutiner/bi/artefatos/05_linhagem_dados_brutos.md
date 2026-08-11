# Linhagem dos dados brutos — de `planilhas_origem` até o Resultado Matriz

Mapeamento de onde vem cada número que aparece nas planilhas de resultado
(`Resultado 04.2026 matriz.xlsx` e o modelo estrela `planilhas_padrao/`).
Feito lendo o `etl_planilhas_padrao.py` inteiro e fazendo engenharia reversa
das fórmulas/links externos do `Resultado 04.2026 matriz.xlsx` original
(dentro do .xlsx, que é um zip de XML).

## Existem dois caminhos paralelos, a partir das mesmas pastas

```
                         ┌─────────────────────────────────────────┐
                         │        planilhas_origem/  (37 arqs)      │
                         │        planilhas_curadas/ (5 arqs)       │
                         └───────────────┬───────────────┬─────────┘
                                          │               │
                     CAMINHO A (novo)     │               │  CAMINHO B (legado)
                                          ▼               ▼
                          etl_planilhas_padrao.py    fórmulas do próprio
                          (star schema, Python)       Resultado Matriz.xlsx
                                          │               │  (links externos +
                                          ▼               │   abas internas)
                              planilhas_padrao/ (CSVs)    │
                                          │                │
                                          ▼                ▼
                         modelo Power BI (.pbip)   Resultado Matriz.xlsx
                         gerar_resultado_matriz.py  (relatório legado, 55 abas)
```

Os dois caminhos **não sempre concordam** — ver seção "Pontos de divergência"
no fim.

## 1. Tabela de inventário — `planilhas_origem/` (37 arquivos)

| Arquivo | Usado pelo ETL (`etl_planilhas_padrao.py`) | Usado pelo Resultado Matriz original |
|---|---|---|
| CMV Venda {7 equipes} Abril 2026.xlsx (7 arqs) | ✅ `fato_margem` → `fMargem` (L1,L2,L4), Matriz | ❌ não citado |
| CMV Venda {6 equipes} Abril 2026 (filial).xlsx (6 arqs, Canal Flex não tem) | ✅ `fato_margem` → `fMargem` (L1,L2,L4), Filial | ❌ não citado |
| CMV 04.2026 matriz.xlsx | ❌ não usado | ✅ linhas 5-8 (L1-L4), aba "Resultado Matriz", via `'Equipe N'!D86/E86/I86/K86` |
| CMV 04.2026 filial.xlsx | ❌ não usado | ✅ mesma coisa, aba "Resultado filial" |
| **CMV 04.2026 total.xlsx** | ❌ | ❌ **ÓRFÃO — não achei consumidor** |
| Verbas.xlsx | ✅ `fato_verba` → `fVerba` (L3), só Matriz (sem coluna de Unidade na fonte) | ❌ não citado (original pega Verba da própria CMV 04.2026, coluna I) |
| Comissões e Base de Cálculo.xlsx | ✅ `fato_comissao` → `fComissao` (base/comissão de L6) | ✅ aba "Comissão", `Planilha1!C7/D7` |
| DESPESA G9 - ABRIL 2026 CF.xlsx | ❌ não usado (ETL lê o G9 já calculado dentro do próprio Resultado 04.2026 matriz/filial, aba Comissão, não deste arquivo bruto) | ✅ aba "Comissão", componente G9 |
| Resultado 04.2026 matriz.xlsx | ✅ aba "Comissão" (G9/Férias/INSS/FGTS de L6) | *(é o próprio arquivo sendo gerado)* |
| Resultado 04.2026 filial.xlsx | ✅ aba "Comissão" (L6) + aba "Resultado" (L8,L9,L10,L13,L14,L16 da Filial) | ✅ é a fonte da aba interna "Resultado filial" |
| Benefícios.xlsx | ✅ `fato_beneficio`, `dim_beneficio` | ✅ aba "Benefícios" (parte de L8) |
| Benefícios filial.xlsx | ✅ `fato_beneficio`, `dim_beneficio` | não confirmado célula-a-célula |
| Despesas 04.2026.xlsx | ✅ `fato_despesa` → `fDespesa` (apoio) | provável (aba "Equipes"), não confirmado célula-a-célula |
| Despesas 04.2026 filial.xlsx | ✅ `fato_despesa` | provável, não confirmado |
| Impostos SADILE/LUREPRE/CLAUDIROSE.xlsx (3 arqs) | ✅ `fato_imposto_pago` → `fImpostoPago` (apoio) | provável, alimenta linhas fora do escopo atual (18-29, IR/CSLL) |
| Juros matriz/filial lutiner/lanandele.xlsx (4 arqs) | ✅ `fato_financeiro` → `fFinanceiro` (apoio, via glob `Juros *.xlsx`) | ✅ (matriz) linhas fora do escopo atual (L19 Receitas/despesas financeiras) |
| Amortizações.xlsx | ❌ não usado | ✅ provável, linha 27 "Amortizações de empréstimos" (fora do escopo atual) |
| Despesas Bancárias.xlsx | ❌ não usado | ✅ provável, alimenta bloco fora do escopo (18-29) |
| Diárias e Refeições Motoristas - Tiago.xlsx | ❌ não usado (ETL usa o arquivo curado `Linhas9e10_...` no lugar) | ✅ provável, detalhe de L9/L10 |
| **AJUSTES - BALANCETE - ABRIL 26.xlsx** | ❌ | ❌ **ÓRFÃO — não achei consumidor** |
| **AJUSTES - BALANCETE - ABRIL 26 MAYCON & DANILO.xlsx** | ❌ | ❌ **ÓRFÃO — não achei consumidor** |

## 2. Tabela de inventário — `planilhas_curadas/` (5 arquivos)

| Arquivo | Usado pelo ETL | Linha da DRE |
|---|---|---|
| Linha8_Rem_Promotores_Gestao_04_2026.xlsx | ✅ `fato_remuneracao_gestao` | L8 (Matriz) |
| Linhas9e10_Despesas_Equipes_04_2026.xlsx | ✅ `fato_despesa_equipe` | L9, L10 (Matriz) |
| Linhas13e14_Logistica_04_2026.xlsx | ✅ `fato_logistica_rateio` | L13, L14 (Matriz) |
| Linha16_Rateio_Comercial_04_2026.xlsx | ✅ `fato_rateio_comercial` | L16 (Matriz) |
| **Linha12_Provisao_Perdas_04_2026.xlsx** | ❌ **não usado — o L12 real é uma fórmula fixa (0,25% × Vendas), não depende deste arquivo** | — |

## 3. Achado importante: folha de pagamento colada à mão

As abas internas do `Resultado 04.2026 matriz.xlsx` que sustentam boa parte
da L8 original ("Fl vendas Lutiner", "Fl vendas Lanandele", "Fl gerentes e
promotore Lutiner", "Fl gerentes e promoto Lanandele") **não têm nenhum link
externo** — são valores digitados/colados diretamente na planilha (só 1
fórmula solta em dezenas de células, tipo `=512.2+4398.83+...`). Ou seja,
parte do dado "bruto" da folha de pagamento **nunca existiu como arquivo
separado**: foi sempre transcrito à mão para dentro do Resultado Matriz.

## 4. Fontes que NÃO estão em `planilhas_origem` (genuinamente externas)

Encontradas nos links externos do `.xlsx` original, fora da pasta do projeto:

- **~20 arquivos de meses anteriores** (histórico 2025 e começo de 2026),
  usados só nas abas de evolução mensal ("Equipe 01-07 grp", "Total equipes
  grp"), em `D:\Dropbox\CODE Rede\ARQUIVOS VANESSA\Lutiner\Resultados\
  {2025,2026}\Resultado {MM}.{AAAA} {matriz,filial}.xlsx`. Não fazem parte do
  pipeline atual (`planilhas_padrao` só cobre o mês de fechamento corrente).
- **`Plano de contas.xlsx`** (2021), em
  `\\CODE-PC\Dropbox\Dropbox\CODE Rede\ARQUIVOS VANESSA\Lutiner\Resultados\
  2021\Plano de contas.xlsx` — referência única, provável de uso pontual/
  legado.

Fora isso, **todo arquivo que os links externos do Resultado Matriz citam já
tem uma cópia dentro de `planilhas_origem`** (mesmo nome, sem a subpasta
`Lutiner\`/`Lutiner\MATRIZ\`/`Lutiner\FILIAL JUAZEIRO\` do caminho original) —
ou seja, não falta nenhuma fonte do fechamento de Abril/2026 em si.

## 5. Pontos de divergência conhecidos entre os dois caminhos

| Linha | Caminho A (star schema / `gerar_resultado_matriz.py`) | Caminho B (Resultado Matriz original) |
|---|---|---|
| L1, L2, L4 | `CMV Venda {Equipe} Abril 2026.xlsx` (14 arqs, por equipe) | `CMV 04.2026 matriz/filial.xlsx` (2 arqs consolidados) — **fonte bruta diferente para o mesmo número** (bateram exato na conferência célula-a-célula feita no `gerar_resultado_matriz.py`, mas são caminhos de dados fisicamente distintos) |
| L3 (Verbas) | `Verbas.xlsx`, só Matriz | Coluna "I" da `CMV 04.2026 matriz/filial.xlsx` — **valores diferentes**, já documentado como gap conhecido no script |
| L12 (Provisão de perdas) | Fórmula fixa 0,25%×L1 | Mesma fórmula fixa — **bate** |
| L8 (Rem. promotores/gestão) | Arquivo curado `Linha8_...` (Matriz) + HUB filial | Abas internas coladas à mão + `Benefícios.xlsx` — **bate no total** (invariante confirmado) |

## Resumo para decisão

- **Não falta nenhuma fonte do fechamento de Abril/2026** — os 2 "AJUSTES -
  BALANCETE" e o "CMV 04.2026 total.xlsx" existem mas não achei quem os
  consome; e a folha de pagamento (parte de L8) nunca teve arquivo — foi
  sempre digitada direto na planilha.
- O que falta mesmo, e está **fora** de `planilhas_origem`, é só o
  **histórico de meses anteriores** (para as abas de evolução) e um
  `Plano de contas.xlsx` de 2021 de uso pontual.
