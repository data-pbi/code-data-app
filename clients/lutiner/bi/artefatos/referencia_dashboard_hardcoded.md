# Referência — Dashboard Lutiner (build anterior, "Dashboard Lutiner.pbix")

> Este arquivo NÃO é um artefato de etapa do pipeline (00-06). É uma referência
> lateral, criada a partir da análise de `C:\Users\Lucas\Documents\Code Consultoria\Lutiner\Dashboard Lutiner.pbix`,
> um dashboard anterior que o usuário já vinha construindo com fontes de dados
> pré-tratadas manualmente. Os números desse arquivo já batem exatamente com os
> valores de referência que o usuário confirmou (ex.: linha 14 Equipe Lutiner =
> R$ 123.036, linha 16 Equipe Lutiner = R$ 175.744). Use isto para orientar a
> extensão do modelo estrela e das medidas DAX — não para copiar a arquitetura
> (o dashboard de referência é uma modelagem flat/plana, não um star schema, e
> cobre só a Matriz para as linhas 8-17; a Filial ainda precisa ser resolvida
> à parte, provavelmente pelo mesmo padrão de arquivo curado).

## Onde estão os arquivos-fonte curados

Todos em `C:\Users\Lucas\Documents\Code Consultoria\Lutiner\`, fora de `planilhas_origem/`
do projeto atual — são versões já limpas/tratadas manualmente pelo usuário, não os
37 arquivos brutos do inventário original:

| Arquivo | Sheet | Alimenta |
|---|---|---|
| `MATRIZ\VENDAS MATRIZ\VENDAS MATRIZ CONSOLIDADO.xlsx` | `VENDAS MATRIZ` | Linhas 1,2,4 (Vendas/CMV/Impostos) — **na verdade é o TOTAL (Grupo), não só Matriz** — mesmo padrão do bug já corrigido em `fMargem` |
| `FILIAL JUAZEIRO\VENDAS FILIAL JUAZEIRO\VENDAS FILIAL JUAZEIRO CONSOLIDADO.xlsx` | `VENDAS FILIAL JUAZEIRO` | Filial real, mesmas linhas |
| `Verbas Abril Tratadas.xlsx` | `04-2026` | Linha 3 (Verbas) |
| `Remunerações com Encargos Vendedores.xlsx` | `Matriz` / `Filial` | Linha 6 (Comissão + Provisão 13º + G9 + Férias/rescisões + INSS + FGTS), já por Equipe |
| `claude files\Linha8_Rem_Promotores_Gestao_04_2026.xlsx` | `Linha8_Detalhe` | Linha 8 (Promotores/Gestão) |
| `claude files\Linhas9e10_Despesas_Equipes_04_2026.xlsx` | `Despesas_Equipes` | Linhas 9 e 10 (Despesas diretas/reembolsáveis) |
| `claude files\Linha12_Provisao_Perdas_04_2026.xlsx` | `Linha12_Provisao` | Linha 12 (Provisão perdas) — **não usada na prática**: a medida final é simplesmente `[Vendas] * 0,25%`, a tabela existe mas não é a fonte da medida |
| `claude files\Linhas13e14_Logistica_04_2026.xlsx` | `Logistica_Rateio` | Linhas 13 e 14 (Logística Interna/Externa) |
| `claude files\Linha16_Rateio_Comercial_04_2026.xlsx` | `Rateio_Comercial_Adm_Fin` | Linha 16 (Rateio Comercial/Adm/Financeiro) |

**Importante:** todos os arquivos em `claude files\` (linhas 8, 9/10, 13/14, 16) contêm
**somente `Cenario = "Matriz"`** — não há dado de Filial nessas 4 tabelas no dashboard
de referência. Confirmado via soma agregada (cada tabela tem um único valor de
Cenario = "Matriz"). Se o cliente precisa dessas linhas também para a Filial, será
necessário um arquivo curado equivalente para Filial (não existe ainda) — meio
caminho andado é saber que o mesmo padrão de aba/colunas deve funcionar.

## Estrutura das tabelas curadas (grão = Equipe, não Departamento)

Diferente do star schema atual (`fMargem`, `fDespesa` no grão Equipe×Departamento),
essas tabelas de apoio (linhas 8, 9/10, 13/14, 16) estão no grão **Equipe × Mês**
apenas (sem quebra por Departamento/fornecedor) — o que é suficiente para o DRE,
já que essas linhas não são analisadas por Departamento no briefing.

### `Logistica_Rateio` (linhas 13 e 14)
Colunas: `Competencia`, `Cenario`, `Grupo` (=Equipe), `Ordem` (13 ou 14), `Item`,
`Componente` (Remuneração/Benefícios/Despesa), `Valor`.
- Linha 13 (Log. Interna): todas as 7 equipes têm linhas (Lutiner...Canal Flex).
- Linha 14 (Log. Externa): **Canal Flex (Equipe 7) NÃO aparece** — confirma que a
  exclusão correta é a Equipe 7, não a Equipe 1 (a modelagem DAX anterior tinha
  isso invertido). Prova numérica: Lutiner linha 14 = Remuneração 37.055,39 +
  Despesa 85.980,60 = **R$ 123.035,99** ≈ R$ 123.036 (bate exato com o valor que
  o usuário informou).

### `Rateio_Comercial_Adm_Fin` (linha 16)
Colunas: `Competencia`, `Cenario`, `Grupo`, `Ordem` (=16), `Item`, `Componente`
(Despesas comerciais e reembolsáveis / Despesas administração geral / Receitas e
despesas financeiras / Taxa Trale Master), `Valor`.
- Todas as 7 equipes recebem uma fatia, **sem exclusão de nenhuma equipe**.
- Prova numérica: Lutiner = 12.066,16 + 147.990,78 + 15.422,79 + 264,63 =
  **R$ 175.744,36** ≈ R$ 175.744 (bate exato).
- "Taxa Trale Master" é como a planilha nomeia o que o time chamava de "Taxa
  Trademaster" — confirma que esse componente pertence à linha 16, não à linha 9.

### `Despesas_Equipes` (linhas 9 e 10)
Colunas: `Competencia`, `Cenario`, `Grupo`, `Ordem` (9 ou 10), `Item`, `Bloco`
(ex.: "Despesa direta própria"), `Entidade` (ex.: "G1"), `ContaCod`, `Conta`
(nome da conta contábil), `Valor`. Grão: Equipe × Conta contábil.

### `FOLHA GESTOR PROMOTOR` (linha 8)
Colunas: `Competencia`, `Cenario`, `Grupo`, `Bloco`, `Cargo` (Gestores de
Vendas / Promotores), `Componente` (Salário e provisões / FGTS / INSS /
Provisão 13º), `Valor`.
- **A fatia por Equipe já vem pronta na fonte** — não é necessário nem correto
  inventar uma fórmula de rateio proporcional à venda para a "Equipe 10
  (Compartilhados)"; o valor real por equipe já está decifrado célula a célula
  no arquivo de origem (provavelmente a mesma aba `Fl gerentes e promotores`
  que o `engenheiro-dax` já tinha lido, só que agora resolvida por equipe em
  vez de agregada). **Isso substitui a premissa "rateio proporcional à venda
  entre equipes 2-6" que havia sido assumida antes** — usar os valores reais.

## Medidas DAX de referência (measure `_Medidas`, todas validadas e batendo)

```dax
vendas total = SUM('VENDAS MATRIZ'[VALOR])   -- na prática = Total/Grupo consolidado
vendas filial = SUM('VENDAS FILIAL'[VALOR])
vendas matriz = [vendas total] - [vendas filial]   -- confirma o padrão Total-Filial já aplicado em fMargem

custo médio matriz = SUM('VENDAS MATRIZ'[CUSTO_MEDIO]) - [custo médio filial]
impostos s/ vendas matriz = [valor cofins matriz] + [valor icms matriz] + [valor pis matriz]
verbas matriz = SUM(VERBAS[Valor verba]) - [verbas filial]
cmv com verbas e impostos = [custo médio matriz] - [verbas matriz] + [impostos s/ vendas matriz]

comissão matriz = SUM('REMUNERAÇÃO MATRIZ'[Comissão])
provisao 13º matriz = SUM('REMUNERAÇÃO MATRIZ'[Provisão 13º])
remuneracao G9 matriz = SUM('REMUNERAÇÃO MATRIZ'[Remunarações G9])
encargos matriz = [ferias e rescisoes matriz] + [inss matriz] + [fgts matriz]
remuneracoes com encargos = [comissão matriz] + [provisao 13º matriz] + [remuneracao G9 matriz] + [encargos matriz]

margem matriz = [vendas matriz] - [cmv com verbas e impostos] - [remuneracoes com encargos]

Rem. promotores e gestão = SUM('FOLHA GESTOR PROMOTOR'[VALOR])   -- soma direta, sem lógica de rateio
Despesas diretas equipes = CALCULATE(SUM(Despesas_Equipes[Valor]), Despesas_Equipes[Ordem] = 9)
Despesas reembolsáveis equipes = CALCULATE(SUM(Despesas_Equipes[Valor]), Despesas_Equipes[Ordem] = 10)
Resultado direto das equipes = [margem matriz] - [Rem. promotores e gestão] - [Despesas diretas equipes] - [Despesas reembolsáveis equipes]

Provisão de perdas e inadimplências = [vendas matriz] * 0,0025

Custo logística interna = CALCULATE(SUM(Logistica_Rateio[Valor]), Logistica_Rateio[Ordem] = 13)
Custo logística externa = CALCULATE(SUM(Logistica_Rateio[Valor]), Logistica_Rateio[Ordem] = 14)
resultado direto da operacao = [Resultado direto das equipes] - [Provisão de perdas e inadimplências] - [Custo logística externa] - [Custo logística interna]

Rateio comercial adm e financeiro = CALCULATE(SUM(Rateio_Comercial_Adm_Fin[Valor]), Rateio_Comercial_Adm_Fin[Ordem] = 16)
Resultado antes IR e CSLL = [resultado direto da operacao] - [Rateio comercial adm e financeiro]
```

Todas essas 26 medidas foram validadas neste dashboard de referência (o usuário
disse "nele os valores estão certos").

## O que isso muda para o pipeline atual

1. **Confirma definitivamente** a correção já aplicada em `fMargem` (padrão
   arquivo-sem-sufixo = Total, `(filial)` = Filial, Matriz real = Total−Filial).
2. **Resolve a lacuna das linhas 8, 9, 10, 13, 14, 16** sem precisar decifrar
   fórmulas de rateio complexas do HUB `Resultado 04.2026 matriz/filial.xlsx`
   — os arquivos curados em `claude files\` já têm o resultado por Equipe,
   prontos para virar fato no grão Equipe×Mês.
3. **Corrige a premissa da linha 14**: exclusão é da Equipe 7 (Canal Flex), não
   da Equipe 1.
4. **Corrige a premissa da linha 16**: não há exclusão de equipe nenhuma; taxa
   única aplicada a todas as 7 equipes.
5. **Resolve a linha 8**: usar os valores reais por equipe da fonte, não uma
   fórmula de rateio proporcional à venda.
6. **Gap**: essas 4 tabelas de apoio (`Despesas_Equipes`, `FOLHA GESTOR
   PROMOTOR`, `Logistica_Rateio`, `Rateio_Comercial_Adm_Fin`) só têm dado de
   Matriz. Para a Filial, será preciso ou (a) pedir ao usuário para gerar os
   arquivos curados equivalentes de Filial, ou (b) voltar a decifrar as
   fórmulas do HUB `Resultado 04.2026 filial.xlsx` (abas `Fl adm`, `Comercial`,
   `Adm`, `Diretoria`, `Financeira`, `Log. ext.`) como já iniciado pelo
   `engenheiro-dax`.

## Recomendação de uso

`modelador-dados`: ingerir os 5 arquivos de `claude files\` (mais
`Remunerações com Encargos Vendedores.xlsx`) como fontes adicionais no ETL,
substituindo a tentativa de decifrar as fórmulas granulares do HUB para as
linhas 8, 9, 10, 13, 14, 16 — são mais simples, já corretas, e mais fáceis de
manter mês a mês (o usuário parece já ter um processo manual de gerar esses
arquivos curados). Manter o grão Equipe×Mês para essas tabelas (sem
Departamento). Ainda falta o equivalente de Filial.
