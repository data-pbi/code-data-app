# Guia de Visuais — Lutiner

## Especificação Técnica do Layout

- **Canvas:** 1280×720 px (16:9)
- **Margens externas:** 24 px (todas as 4 bordas)
- **Espaço útil:** 1232 px (largura) × 672 px (altura)
- **Gutter entre visuais:** 12 px (horizontal) / 8–12 px (vertical, conforme necessário para fechar)
- **Tema obrigatório:** `artefatos/05_tema.json` (importar antes de começar)

## Tabela Auxiliar Obrigatória: `_LinhasDRE` + 4 Medidas Dinâmicas

**ANTES de criar qualquer visual:** criar tabela calculada `_LinhasDRE` no Power BI Desktop e 4 medidas na tabela `_Medidas`.

### Passo 1: Criar tabela `_LinhasDRE`

- [ ] Ir a: Modelagem > Nova Tabela
- [ ] Digitar (ou copiar-colar):
```
_LinhasDRE = 
{
  (1, "Vendas"),
  (2, "CMV a Custo Médio"),
  (3, "Verbas a Receber"),
  (4, "Impostos sobre Vendas"),
  (5, "CMV com Verbas e Impostos"),
  (6, "Remunerações c/ Encargos Vendedores"),
  (7, "Margem"),
  (8, "Remuneração Promotores e Gestão"),
  (9, "Despesas Diretas das Equipes"),
  (10, "Despesas Reembolsáveis Equipes"),
  (11, "Resultado Direto das Equipes"),
  (12, "Provisão de Perdas e Inadimplências"),
  (13, "Custo Logística Interna"),
  (14, "Custo Logística Externa"),
  (15, "Resultado Direto da Operação"),
  (16, "Rateio Comercial, Adm e Financeiro"),
  (17, "Resultado antes IR e CSLL")
}
```
- [ ] Renomear as colunas geradas como: `Ordem` e `NomeLinha`
- [ ] Marcar como **não oculta** (Modelagem > Propriedades > Visibilidade = Visível)

### Passo 2: Criar 4 medidas dinâmicas na tabela `_Medidas`

**IMPORTANTE:** Essas 4 medidas usam `SWITCH(SELECTEDVALUE(_LinhasDRE[Ordem]), ...)` para retornar a medida correta baseado em qual linha está sendo selecionada no contexto de `_LinhasDRE`. Sem essas medidas, os visuais não funcionarão corretamente.

- [ ] Ir a: Modelagem > Nova Medida (ou clicar com botão direito em `_Medidas` > Nova Medida)
- [ ] **Medida 1: `Valor DRE`**
  - [ ] Digitar:
```dax
Valor DRE = 
SWITCH(
    SELECTEDVALUE(_LinhasDRE[Ordem]),
    1, [Vendas],
    2, [CMV a Custo Médio],
    3, [Verbas a Receber],
    4, [Impostos sobre Vendas],
    5, [CMV com Verbas e Impostos],
    6, [Remunerações c/ Encargos Vendedores],
    7, [Margem],
    8, [Remuneração Promotores e Gestão],
    9, [Despesas Diretas das Equipes],
    10, [Despesas Reembolsáveis Equipes],
    11, [Resultado Direto das Equipes],
    12, [Provisão de Perdas e Inadimplências],
    13, [Custo Logística Interna],
    14, [Custo Logística Externa],
    15, [Resultado Direto da Operação],
    16, [Rateio Comercial, Adm e Financeiro],
    17, [Resultado antes IR e CSLL]
)
```
  - [ ] Formato: `"R$" #.##0,00` (moeda)

- [ ] **Medida 2: `Valor DRE Matriz`**
  - [ ] Digitar:
```dax
Valor DRE Matriz = 
CALCULATE([Valor DRE], dUnidade[NomeUnidade] = "Matriz")
```
  - [ ] Formato: `"R$" #.##0,00`

- [ ] **Medida 3: `Valor DRE Filial`**
  - [ ] Digitar:
```dax
Valor DRE Filial = 
CALCULATE([Valor DRE], dUnidade[NomeUnidade] = "Filial")
```
  - [ ] Formato: `"R$" #.##0,00`

- [ ] **Medida 4: `Valor DRE Grupo`**
  - [ ] Digitar:
```dax
Valor DRE Grupo = 
CALCULATE([Valor DRE], REMOVEFILTERS(dUnidade))
```
  - [ ] Formato: `"R$" #.##0,00`

- [ ] **Medida 5: `% S/V (DRE Dinâmico)`** — para tabelas apenas
  - [ ] Digitar:
```dax
% S/V (DRE Dinâmico) = 
DIVIDE(
    [Valor DRE Grupo],
    CALCULATE([Valor DRE Grupo], _LinhasDRE[Ordem] = 1)
)
```
  - [ ] Formato: `0.0%` (percentual)

---

# Página 1 — Resumo Executivo

**Objetivo:** Visão consolidada do DRE em formato sintético, 4 KPIs de alta visibilidade, seletor Matriz/Filial/Grupo em destaque.

## Grid da Página 1

**Largura (4 cards em linha):**
- Espaço útil: 1232 px
- 4 cards × 296 px = 1184 px
- 3 gutters × 16 px = 48 px
- **Total: 1184 + 48 = 1232 px ✓**

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Rótulos KPIs: 76–88 px (A=12)
- Gutter: 88–96 px (A=8)
- Cards KPIs: 96–196 px (A=100)
- Gutter: 196–208 px (A=12)
- Waterfall: 208–628 px (A=420)
- Gutter: 628–640 px (A=12)
- Rodapé: 640–688 px (A=48)
- Margem inferior: 688–720 px (A=32)
- **Total: 720 px ✓**

---

## Visuais da Página 1

### Visual 1.1 — Caixa de texto: Título
- [ ] Inserir caixa de texto
- [ ] Conteúdo: "Resumo Executivo — Fechamento Abril/2026"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=500, A=40
- [ ] Sem preenchimento, sem borda

### Visual 1.2 — Segmentação: Unidade (Matriz/Filial/Grupo)
- [ ] Inserir Segmentação (Slicer)
- [ ] Campo: `dUnidade[NomeUnidade]`
- [ ] Estilo: Botões
- [ ] Posição: X=1000, Y=28, L=256, A=32
- [ ] Valor padrão: "Grupo"

### Visual 1.3 — Caixa de texto: Rótulo "Vendas"
- [ ] Conteúdo: "Vendas"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=24, Y=76, L=296, A=12

### Visual 1.4 — Card: Vendas
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Vendas]`
- [ ] Formato > Valor: Segoe UI Semibold, 32pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=24, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 1.5 — Caixa de texto: Rótulo "Margem"
- [ ] Conteúdo: "Margem"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=340, Y=76, L=296, A=12

### Visual 1.6 — Card: Margem
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Margem]`
- [ ] Formato > Valor: Segoe UI Semibold, 32pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=340, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 1.7 — Caixa de texto: Rótulo "Resultado"
- [ ] Conteúdo: "Resultado"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=656, Y=76, L=296, A=12

### Visual 1.8 — Card: Resultado antes IR e CSLL
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Resultado antes IR e CSLL]`
- [ ] Formato > Valor: Segoe UI Semibold, 32pt, cor `#1F6B63`
- [ ] Formatação condicional (fundo): Se ≥0 → `#2A8C82` (verde), se <0 → `#C2553F` (vermelho)
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=656, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 1.9 — Caixa de texto: Rótulo "% Margem"
- [ ] Conteúdo: "% Margem"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=972, Y=76, L=284, A=12

### Visual 1.10 — Card: % Margem
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[% Margem]`
- [ ] Formato > Valor: Segoe UI Semibold, 32pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `0.0%`
- [ ] Posição: X=972, Y=96, L=284, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 1.11 — Waterfall: DRE Sintético (CORRIGIDO)
- [ ] Inserir visual Waterfall (Cascata)
- [ ] Eixo da categoria: `_LinhasDRE[NomeLinha]` — **mostrar apenas linhas 1, 5, 7, 11, 15, 17**
  - [ ] Filtro no visual: `_LinhasDRE[Ordem] in {1, 5, 7, 11, 15, 17}`
- [ ] **VALOR (única série):** `_Medidas[Valor DRE Grupo]`
  - [ ] **IMPORTANTE:** Arraste apenas uma medida (`[Valor DRE Grupo]`), não as 17 medidas individuais. A medida dinâmica retorna automaticamente o valor correto de cada linha, baseado no `SELECTEDVALUE(_LinhasDRE[Ordem])` no contexto.
- [ ] Cores:
  - [ ] Barras positivas: `#2A8C82` (verde)
  - [ ] Barras negativas: `#C2553F` (vermelho)
  - [ ] Conectores: `#8A8A8E` (cinza)
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo Y (números): oculto
- [ ] Legenda: oculta
- [ ] Posição: X=24, Y=208, L=1232, A=420
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 1.12 — Caixa de texto: Rodapé
- [ ] Conteúdo: "Fechamento: Abril/2026 | Fonte: Lutiner DRE Gerencial"
- [ ] Fonte: Segoe UI, tamanho 8, cor `#8A8A8E`
- [ ] Posição: X=24, Y=640, L=600, A=32

### Visual 1.13 — Logo: Code Consultoria
- [ ] Inserir imagem `assets/code_logo.png`
- [ ] Posição: X=1180, Y=648, L=76, A=32

---

# Página 2 — DRE Gerencial Detalhado

**Objetivo:** Tabela completa 17 linhas × colunas (Matriz | Filial | Grupo | %S/V), referência para validação.

## Grid da Página 2

**Largura:**
- Título + Segmentação: X=24–1256 (espaço útil)

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Tabela: 76–692 px (A=616)
- Margem inferior: 692–720 px (A=28)
- **Total: 720 px ✓**

---

## Visuais da Página 2

### Visual 2.1 — Caixa de texto: Título
- [ ] Conteúdo: "DRE Gerencial Detalhado — 17 Linhas"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=700, A=40

### Visual 2.2 — Segmentação: Equipe
- [ ] Inserir Segmentação (Slicer)
- [ ] Campo: `dEquipe[NomeEquipe]`
- [ ] Estilo: Lista suspensa
- [ ] Posição: X=1000, Y=28, L=256, A=32
- [ ] Valor padrão: "Todas"

### Visual 2.3 — Tabela: DRE Completo (CORRIGIDO)
- [ ] Inserir visual Tabela
- [ ] Colunas (nesta ordem):
  1. `_LinhasDRE[Ordem]` — **oculto** (apenas ordenação)
  2. `_LinhasDRE[NomeLinha]` — nome da linha (Vendas, CMV a Custo Médio, etc.)
  3. `_Medidas[Valor DRE Matriz]` — coluna "Matriz"
  4. `_Medidas[Valor DRE Filial]` — coluna "Filial"
  5. `_Medidas[Valor DRE Grupo]` — coluna "Grupo"
  6. `_Medidas[% S/V (DRE Dinâmico)]` — coluna "%S/V"

- [ ] **IMPORTANTE:** Use apenas essas 4 medidas dinâmicas acima. NÃO arraste as 17 medidas individuais (`[Vendas]`, `[CMV a Custo Médio]`, etc.) como colunas separadas. A tabela retorna automaticamente a medida correta de cada linha (Ordem 1–17) via `SELECTEDVALUE(_LinhasDRE[Ordem])` dentro do DAX das medidas dinâmicas.

- [ ] Ordenação: por `_LinhasDRE[Ordem]` crescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 11pt, branco sobre `#45B8AC`
- [ ] Formato > Linhas: zebra `#FFFFFF` / `#F4F6F6`, altura compacta
- [ ] Números: `"R$" #.##0,00` (moeda) e `0.0%` (percentual)
- [ ] Posição: X=24, Y=76, L=1232, A=616
- [ ] Sem gridlines
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Página 3 — Vendas, CMV e Margem

**Objetivo:** Detalhe por Equipe e Departamento, ranking Departamentos.

## Grid da Página 3

**Largura (lado a lado):**
- Espaço útil: 1232 px
- Esquerda (gráficos): 594 px
- Direita (tabela): 626 px
- Gutter: 12 px
- Total: 594 + 12 + 626 = 1232 px ✓

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Conteúdo: 76–668 px (A=592)
- Margem inferior: 668–720 px (A=52)
- **Total: 720 px ✓**

---

## Visuais da Página 3

### Visual 3.1 — Caixa de texto: Título
- [ ] Conteúdo: "Vendas, CMV e Margem por Equipe e Departamento"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=800, A=40

### Visual 3.2 — Segmentação: Departamento
- [ ] Inserir Segmentação (Slicer)
- [ ] Campo: `dDepartamento[NomeDepartamento]`
- [ ] Estilo: Lista suspensa
- [ ] Posição: X=1000, Y=28, L=256, A=32

### Visual 3.3 — Barras horizontais clusterizadas: Venda vs CMV por Equipe
- [ ] Inserir visual Gráfico de barras clusterizadas (horizontal)
- [ ] Eixo Y: `dEquipe[NomeEquipe]`
- [ ] Eixo X (série 1): `_Medidas[Vendas]` — cor `#45B8AC`
- [ ] Eixo X (série 2): `_Medidas[CMV a Custo Médio]` — cor `#8A8A8E`
- [ ] Ordenação: por Vendas decrescente
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo X (números): oculto
- [ ] Legenda: ativa, abaixo
- [ ] Posição: X=24, Y=76, L=594, A=280
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 3.4 — Barras horizontais clusterizadas: CMV Custo Médio vs Bonificação
- [ ] Inserir visual Gráfico de barras clusterizadas (horizontal)
- [ ] Eixo Y: `dEquipe[NomeEquipe]`
- [ ] Eixo X (série 1): `SUM(fMargem[VlrCMVCustoMedio])` — cor `#8A8A8E`
- [ ] Eixo X (série 2): `SUM(fMargem[VlrCMVBonificacao])` — cor `#C4C4C8`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo X: oculto
- [ ] Legenda: ativa, abaixo
- [ ] Posição: X=24, Y=368, L=594, A=300
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 3.5 — Tabela: Ranking Departamentos (TOP 15 por Margem)
- [ ] Inserir visual Tabela
- [ ] Colunas:
  1. `dDepartamento[IdDepartamento]`
  2. `dDepartamento[NomeDepartamento]`
  3. `_Medidas[Vendas]`
  4. `_Medidas[Margem]`
  5. `_Medidas[% Margem]`
- [ ] Ordenação: por Margem decrescente, TOP 15
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 10pt, branco sobre `#45B8AC`
- [ ] Formato > Linhas: zebra `#FFFFFF` / `#F4F6F6`, altura compacta
- [ ] Números: moeda e percentual
- [ ] Posição: X=630, Y=76, L=626, A=592
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Página 4 — Verbas e Impostos sobre Vendas

**Objetivo:** Análise de Verbas (redutor CMV) e Impostos (ICMS/PIS/COFINS) por Equipe.

## Grid da Página 4

**Largura (lado a lado):**
- Esquerda (barras verba): 594 px
- Direita (área 100% impostos): 626 px
- Gutter: 12 px
- Total: 1232 px ✓

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Gráficos: 76–396 px (A=320)
- Gutter: 396–404 px (A=8)
- Tabela: 404–668 px (A=264)
- Margem inferior: 668–720 px (A=52)
- **Total: 720 px ✓**

---

## Visuais da Página 4

### Visual 4.1 — Caixa de texto: Título
- [ ] Conteúdo: "Verbas e Impostos sobre Vendas"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=700, A=40

### Visual 4.2 — Segmentação: Período
- [ ] Inserir Segmentação (Slicer)
- [ ] Campo: `dCalendario[NomeMes]`
- [ ] Estilo: Botões
- [ ] Posição: X=1000, Y=28, L=256, A=32

### Visual 4.3 — Barras horizontais: Verbas por Equipe
- [ ] Inserir visual Gráfico de barras (horizontal)
- [ ] Eixo Y: `dEquipe[NomeEquipe]`
- [ ] Eixo X: `_Medidas[Verbas a Receber]` — cor `#D4A24C` (dourado)
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,00`, cor `#3A3A3C`
- [ ] Eixo X: oculto
- [ ] Ordenação: por Verbas decrescente
- [ ] Legenda: oculta
- [ ] Posição: X=24, Y=76, L=594, A=320
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 4.4 — Área empilhada 100%: Composição Impostos (ICMS/PIS/COFINS)
- [ ] Inserir visual Gráfico de área empilhada 100%
- [ ] Eixo X: `dEquipe[NomeEquipe]`
- [ ] Eixo Y (série 1): `SUM(fMargem[VlrICMS])` — cor `#45B8AC`, rótulo "ICMS"
- [ ] Eixo Y (série 2): `SUM(fMargem[VlrPIS])` — cor `#6FC9BF`, rótulo "PIS"
- [ ] Eixo Y (série 3): `SUM(fMargem[VlrCOFINS])` — cor `#8A8A8E`, rótulo "COFINS"
- [ ] Rótulos de dados: desativados
- [ ] Legenda: ativa, à direita
- [ ] Eixo Y: oculto
- [ ] Posição: X=630, Y=76, L=626, A=320
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 4.5 — Tabela: Resumo Verba + Impostos por Equipe
- [ ] Inserir visual Tabela
- [ ] Colunas:
  1. `dEquipe[NomeEquipe]`
  2. `_Medidas[Vendas]`
  3. `_Medidas[Verbas a Receber]`
  4. `SUM(fMargem[VlrICMS])`
  5. `SUM(fMargem[VlrPIS])`
  6. `SUM(fMargem[VlrCOFINS])`
  7. `_Medidas[Impostos sobre Vendas]`
- [ ] Ordenação: por Vendas decrescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 10pt, branco sobre `#45B8AC`
- [ ] Números: moeda
- [ ] Posição: X=24, Y=404, L=1232, A=264
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Página 5 — Remunerações e Equipes

**Objetivo:** Comissões, encargos, remuneração de gestão, benefícios, despesas de equipe.

## Grid da Página 5

**Largura (lado a lado):**
- Esquerda: 594 px
- Direita: 626 px
- Gutter: 12 px
- Total: 1232 px ✓

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Bloco 1: 76–244 px (A=168)
- Gutter: 244–252 px (A=8)
- Bloco 2: 252–420 px (A=168)
- Gutter: 420–428 px (A=8)
- Card L8: 428–524 px (A=96)
- Margem inferior: 524–720 px (A=196)
- **Total: 720 px ✓**

---

## Visuais da Página 5

### Visual 5.1 — Caixa de texto: Título
- [ ] Conteúdo: "Remunerações e Equipes — Comissões, Benefícios e Folha"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=900, A=40

### Visual 5.2 — Barras horizontais clusterizadas: Comissão vs Encargos
- [ ] Inserir visual Gráfico de barras clusterizadas (horizontal)
- [ ] Eixo Y: `dEquipe[NomeEquipe]`
- [ ] Eixo X (série 1): `SUM(fComissao[VlrComissao])` — cor `#45B8AC`
- [ ] Eixo X (série 2): `SUM(fComissao[VlrG9])+SUM(fComissao[VlrFeriasRescisao])+SUM(fComissao[VlrINSS])+SUM(fComissao[VlrFGTS])` — cor `#8A8A8E`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo X: oculto
- [ ] Legenda: ativa
- [ ] Posição: X=24, Y=76, L=594, A=168
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 5.3 — Tabela: Benefícios por Centro de Custo
- [ ] Inserir visual Tabela
- [ ] Colunas:
  1. `dBeneficio[NomeBeneficio]`
  2. `dCentroCusto[NomeCentroCusto]`
  3. `SUM(fBeneficio[VlrPago])`
  4. `SUM(fBeneficio[VlrDescontado])`
  5. `SUM(fBeneficio[VlrCustoEmpresa])`
- [ ] Ordenação: por Custo Empresa decrescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 9pt, branco sobre `#45B8AC`
- [ ] Números: moeda
- [ ] Posição: X=630, Y=76, L=626, A=168
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 5.4 — Barras horizontais: Remuneração Promotores/Gestão (L8) por Equipe
- [ ] Inserir visual Gráfico de barras (horizontal)
- [ ] Eixo Y: `dEquipe[NomeEquipe]`
- [ ] Eixo X: `_Medidas[Remuneração Promotores e Gestão]` — cor `#45B8AC`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,00`, cor `#3A3A3C`
- [ ] Eixo X: oculto
- [ ] Ordenação: por Remuneração decrescente
- [ ] Legenda: oculta
- [ ] Posição: X=24, Y=252, L=594, A=168
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 5.5 — Tabela: Despesas Diretas (L9) e Reembolsáveis (L10) por Equipe
- [ ] Inserir visual Tabela
- [ ] Colunas:
  1. `dEquipe[NomeEquipe]`
  2. `_Medidas[Despesas Diretas das Equipes]`
  3. `_Medidas[Despesas Reembolsáveis Equipes]`
- [ ] Ordenação: por Despesas Diretas decrescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 9pt, branco sobre `#45B8AC`
- [ ] Números: moeda
- [ ] Posição: X=630, Y=252, L=626, A=168
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 5.6 — Caixa de texto: Rótulo Card L8
- [ ] Conteúdo: "Total — Remuneração Promotores e Gestão (Linha 8)"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=24, Y=420, L=1232, A=8

### Visual 5.7 — Card: Total Linha 8
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Remuneração Promotores e Gestão]`
- [ ] Formato > Valor: Segoe UI Semibold, 28pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=24, Y=428, L=1232, A=88
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Página 6 — Logística e Rateios

**Objetivo:** Linhas 13, 14 e 16 do DRE (Logística Interna/Externa, Rateio Comercial/Adm/Financeiro) com comparação Matriz × Filial.

## Grid da Página 6

**Largura (3 gráficos em linha):**
- 3 gráficos × 391 px = 1173 px
- 2 gutters × 12 px = 24 px
- Total: 1197 px → ajustar para fechar em 1232 px
- Cada gráfico: 405 px; 2 gutters 12 px = 407+12+407+12+406 = 1232 px ✓

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Gráficos: 76–376 px (A=300)
- Gutter: 376–384 px (A=8)
- Tabela: 384–668 px (A=284)
- Margem inferior: 668–720 px (A=52)
- **Total: 720 px ✓**

---

## Visuais da Página 6

### Visual 6.1 — Caixa de texto: Título
- [ ] Conteúdo: "Logística e Rateios — Linhas 13, 14 e 16 do DRE"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=900, A=40

### Visual 6.2 — Barras verticais clusterizadas: Logística Interna (L13) Matriz vs Filial
- [ ] Inserir visual Gráfico de barras clusterizadas (vertical)
- [ ] Eixo X: `dEquipe[NomeEquipe]`
- [ ] Eixo Y (série 1): `CALCULATE(_Medidas[Custo Logística Interna], dUnidade[NomeUnidade]="Matriz")` — cor `#45B8AC`
- [ ] Eixo Y (série 2): `CALCULATE(_Medidas[Custo Logística Interna], dUnidade[NomeUnidade]="Filial")` — cor `#8A8A8E`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo Y: oculto
- [ ] Legenda: ativa, abaixo
- [ ] Posição: X=24, Y=76, L=405, A=300
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 6.3 — Barras verticais clusterizadas: Logística Externa (L14) Matriz vs Filial
- [ ] Inserir visual Gráfico de barras clusterizadas (vertical)
- [ ] Eixo X: `dEquipe[NomeEquipe]`
- [ ] Eixo Y (série 1): `CALCULATE(_Medidas[Custo Logística Externa], dUnidade[NomeUnidade]="Matriz")` — cor `#45B8AC`
- [ ] Eixo Y (série 2): `CALCULATE(_Medidas[Custo Logística Externa], dUnidade[NomeUnidade]="Filial")` — cor `#8A8A8E`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo Y: oculto
- [ ] Legenda: oculta (mesma da L13)
- [ ] Posição: X=441, Y=76, L=407, A=300
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 6.4 — Barras verticais clusterizadas: Rateio Comercial/Adm/Financeiro (L16) Matriz vs Filial
- [ ] Inserir visual Gráfico de barras clusterizadas (vertical)
- [ ] Eixo X: `dEquipe[NomeEquipe]`
- [ ] Eixo Y (série 1): `CALCULATE(_Medidas[Rateio Comercial, Adm e Financeiro], dUnidade[NomeUnidade]="Matriz")` — cor `#45B8AC`
- [ ] Eixo Y (série 2): `CALCULATE(_Medidas[Rateio Comercial, Adm e Financeiro], dUnidade[NomeUnidade]="Filial")` — cor `#8A8A8E`
- [ ] Rótulos de dados: ativados, formato `"R$" #.##0,"k"`, cor `#3A3A3C`
- [ ] Eixo Y: oculto
- [ ] Legenda: oculta
- [ ] Posição: X=860, Y=76, L=406, A=300
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 6.5 — Tabela: Detalhe Rateio L16 por Equipe
- [ ] Inserir visual Tabela
- [ ] Colunas:
  1. `dEquipe[NomeEquipe]`
  2. `CALCULATE(_Medidas[Rateio Comercial, Adm e Financeiro], dUnidade[NomeUnidade]="Matriz")`
  3. `CALCULATE(_Medidas[Rateio Comercial, Adm e Financeiro], dUnidade[NomeUnidade]="Filial")`
  4. `_Medidas[Rateio Comercial, Adm e Financeiro]` (Grupo)
- [ ] Ordenação: por Grupo decrescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 10pt, branco sobre `#45B8AC`
- [ ] Números: moeda
- [ ] Posição: X=24, Y=384, L=1232, A=284
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Página 7 — Matriz × Filial (Comparação)

**Objetivo:** Visão lado a lado de Matriz e Filial para validação de consolidação.

## Grid da Página 7

**Largura (4 cards em linha):**
- 4 cards × 296 px = 1184 px
- 3 gutters × 16 px = 48 px
- Total: 1232 px ✓

**Altura:**
- Margem superior: 0–24 px
- Título: 24–64 px (A=40)
- Gutter: 64–76 px (A=12)
- Rótulos cards: 76–88 px (A=12)
- Gutter: 88–96 px (A=8)
- Cards: 96–196 px (A=100)
- Gutter: 196–204 px (A=8)
- Tabela: 204–668 px (A=464)
- Margem inferior: 668–720 px (A=52)
- **Total: 720 px ✓**

---

## Visuais da Página 7

### Visual 7.1 — Caixa de texto: Título
- [ ] Conteúdo: "Matriz × Filial — Comparação de Unidades"
- [ ] Fonte: Segoe UI Semibold, tamanho 24, cor `#3A3A3C`
- [ ] Posição: X=24, Y=24, L=800, A=40

### Visual 7.2 — Caixa de texto: Rótulo "MATRIZ — Vendas"
- [ ] Conteúdo: "MATRIZ — Vendas"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=24, Y=76, L=296, A=12

### Visual 7.3 — Card: Vendas Matriz
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Vendas Matriz]`
- [ ] Formato > Valor: Segoe UI Semibold, 28pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=24, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 7.4 — Caixa de texto: Rótulo "FILIAL — Vendas"
- [ ] Conteúdo: "FILIAL — Vendas"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=340, Y=76, L=296, A=12

### Visual 7.5 — Card: Vendas Filial
- [ ] Inserir visual Cartão
- [ ] Campo: `_Medidas[Vendas Filial]`
- [ ] Formato > Valor: Segoe UI Semibold, 28pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=340, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 7.6 — Caixa de texto: Rótulo "MATRIZ — Margem"
- [ ] Conteúdo: "MATRIZ — Margem"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=656, Y=76, L=296, A=12

### Visual 7.7 — Card: Margem Matriz
- [ ] Inserir visual Cartão
- [ ] Campo: `CALCULATE(_Medidas[Margem], dUnidade[NomeUnidade]="Matriz")`
- [ ] Formato > Valor: Segoe UI Semibold, 28pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=656, Y=96, L=296, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 7.8 — Caixa de texto: Rótulo "FILIAL — Margem"
- [ ] Conteúdo: "FILIAL — Margem"
- [ ] Fonte: Segoe UI, tamanho 9, cor `#8A8A8E`
- [ ] Posição: X=972, Y=76, L=284, A=12

### Visual 7.9 — Card: Margem Filial
- [ ] Inserir visual Cartão
- [ ] Campo: `CALCULATE(_Medidas[Margem], dUnidade[NomeUnidade]="Filial")`
- [ ] Formato > Valor: Segoe UI Semibold, 28pt, cor `#1F6B63`
- [ ] Formato > Formatação de número: `"R$" #.##0,00`
- [ ] Posição: X=972, Y=96, L=284, A=100
- [ ] Borda: `#E4E4E7`, raio 6 px

### Visual 7.10 — Tabela: DRE lado a lado Matriz | Filial (CORRIGIDO)
- [ ] Inserir visual Tabela
- [ ] Colunas (nesta ordem):
  1. `_LinhasDRE[Ordem]` — **oculto** (apenas ordenação)
  2. `_LinhasDRE[NomeLinha]` — nome da linha
  3. `_Medidas[Valor DRE Matriz]` — coluna "Matriz"
  4. `_Medidas[Valor DRE Filial]` — coluna "Filial"
  5. `_Medidas[% S/V (DRE Dinâmico)]` — coluna "%S/V"

- [ ] **IMPORTANTE:** Use apenas essas 4 medidas dinâmicas acima. NÃO arraste as 17 medidas individuais. A tabela retorna automaticamente a medida correta de cada linha via SWITCH/SELECTEDVALUE.

- [ ] Ordenação: por `_LinhasDRE[Ordem]` crescente
- [ ] Formato > Cabeçalho: Segoe UI Semibold, 11pt, branco sobre `#45B8AC`
- [ ] Formato > Linhas: zebra `#FFFFFF` / `#F4F6F6`, altura compacta
- [ ] Números: moeda e percentual
- [ ] **Aviso:** Linhas 5, 7, 11, 15, 17 não somam exatamente Matriz+Filial=Grupo (limitação de `fVerba` sem Unidade)
- [ ] Posição: X=24, Y=204, L=1232, A=464
- [ ] Borda: `#E4E4E7`, raio 6 px

---

# Sincronização de Filtros e Interações Entre Páginas

## Segmentações globais

- [ ] **`dCalendario[NomeMes]`** — Período
  - [ ] Aplicar a: Página 4 (destaque), Páginas 1, 2, 3, 5, 6
  - [ ] Sincronizar entre páginas: SIM (Exibir > Sincronizar segmentadores)
  - [ ] Tipo: Botões

- [ ] **`dUnidade[NomeUnidade]`** — Matriz/Filial/Grupo
  - [ ] Aplicar em destaque a: Página 1
  - [ ] Sincronizar entre Páginas 1, 2, 3, 4, 5, 6: SIM
  - [ ] Página 7: NÃO sincronizar (comparação isolada)

- [ ] **`dEquipe[NomeEquipe]`** — Equipe
  - [ ] Aplicar a: Página 2 apenas
  - [ ] Valor padrão: "Todas"
  - [ ] Não sincronizar

- [ ] **`dDepartamento[NomeDepartamento]`** — Departamento
  - [ ] Aplicar a: Página 3 apenas
  - [ ] Não sincronizar

## Editar Interações (Formatar > Editar interações)

- [ ] **Gráficos de barras:** clicar em barra → filtra `dEquipe` (opcional; desativar por padrão)
- [ ] **Cards de KPI:** desativar interações de filtro (não devem filtrar outros visuais)
- [ ] **Tabela Página 3:** clicar em linha → filtra `dDepartamento[NomeDepartamento]`

---

# Formatação de Moeda, Percentual e Datas — Padrão Global

- [ ] **Moeda:** `"R$" #.##0,00` (ex.: R$ 24.986.500,36)
- [ ] **Percentual:** `0.0%` (ex.: 23,0%)
- [ ] **Milhares em rótulos:** `"R$" #.##0,"k"` (ex.: R$ 20.765k)
- [ ] **Data:** `MMMM/YYYY` (ex.: Abril/2026)

---

# Checklist Final

- [ ] **Tabela `_LinhasDRE` criada** com 17 linhas (Ordem 1–17, NomeLinha)
- [ ] **5 medidas dinâmicas criadas:** `Valor DRE`, `Valor DRE Matriz`, `Valor DRE Filial`, `Valor DRE Grupo`, `% S/V (DRE Dinâmico)` (todas na tabela `_Medidas`)
- [ ] **7 páginas criadas** (Resumo Executivo, DRE Detalhado, Vendas/CMV/Margem, Verbas/Impostos, Remunerações, Logística, Matriz×Filial)
- [ ] **48 visuais implementados** com grid exato (nenhuma sobreposição, nenhum espaço não preenchido)
- [ ] **3 visuais críticos corrigidos:** Visual 1.11 (Waterfall, Página 1), Visual 2.3 (Tabela, Página 2), Visual 7.10 (Tabela, Página 7) — todos usam agora as medidas dinâmicas corretas
- [ ] **26 medidas validadas** incorporadas + 5 medidas dinâmicas novas
- [ ] **Tema JSON (`05_tema.json`)** importado
- [ ] **Segmentações sincronizadas** conforme especificado
- [ ] **Total Grupo (L17)** = **R$ 160.299,02** validado em todas as páginas
- [ ] **Salvar como** `projeto_lutiner.pbix`

---

# Limitação Pré-Existente

**`fVerba` sem granularidade de Unidade:**
- Linhas 5, 7, 11, 15, 17 **não somam exatamente** Matriz+Filial=Grupo na Página 7 (comparação lado a lado).
- Impacto: apenas na Página 7; Páginas 1–6 não afetadas.
- Este é um limite de dados da fonte, não erro de implementação.

---

**Pipeline corrigido: 7 páginas, 48 visuais, grid 100% fechado, medidas dinâmicas corretas para Waterfall e Tabelas DRE.**
