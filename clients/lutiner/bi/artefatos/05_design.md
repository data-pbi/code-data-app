# Conceito de Design — Lutiner

## Paleta

| Uso | Hex | Onde aplicar |
|---|---|---|
| Primária (marca) | `#45B8AC` | Destaques, seleção ativa, ícones-chave, elementos de identidade (não usar como cor de texto pequeno — contraste baixo sobre branco) |
| Grafite (texto) | `#3A3A3C` | Texto principal, títulos de visual, eixos, rótulos |
| Teal escuro | `#1F6B63` | Números grandes em cards (callout), texto sobre fundo claro que precise ser teal com contraste AA |
| Teal claro | `#6FC9BF` | Séries secundárias em gráficos, realces leves |
| Teal muito claro | `#B8DDD8` | Fundos de faixa/tabela alternada, fim de escala de cor (bom) |
| Dourado (acento) | `#D4A24C` | Alerta neutro / destaque pontual (ex.: meta, benchmark) — usar com moderação |
| Cinza médio | `#8A8A8E` | Categorias neutras, texto secundário, estado "neutro" semântico |
| Cinza claro | `#C4C4C8` | Linhas de grade, bordas sutis, divisores |
| Cinza escuro | `#5A5A5E` | Séries auxiliares em gráficos densos |
| Verde-teal (bom) | `#2A8C82` | Variação positiva, KPI acima da meta, resultado positivo do DRE |
| Terracota (ruim) | `#C2553F` | Variação negativa, KPI abaixo da meta, resultado negativo do DRE |
| Fundo padrão | `#FFFFFF` | Fundo de página e de visuais |
| Fundo alternativo | `#F4F6F6` | Fundo de página quando quiser diferenciar de cards brancos; zebra de tabelas |

> `#45B8AC` é a cor de marca e a 1ª cor categórica (séries de gráfico), mas em
> **texto** (números de card, rótulos) usar `#1F6B63` — o teal claro puro não
> atinge 4.5:1 de contraste sobre branco.

## Grid e layout

- Canvas: **1280x720** (16:9), margem externa **24px**, gutter entre visuais **12px**.
- Estrutura por página:
  - Faixa superior (topo, ~90px): título da página + filtros de contexto
    (Mês, Unidade Matriz/Filial/Grupo, Equipe) alinhados à direita.
  - Faixa de KPIs (cards, ~110px) logo abaixo do topo: 4-6 cards com os
    números-chave da página (ex.: Vendas, Margem, Resultado, %Margem).
  - Corpo principal: visual(is) de maior densidade à esquerda/centro
    (~65% da largura); painel de apoio (ranking, tabela detalhe, comparação
    Matriz x Filial) à direita (~35%).
  - Rodapé opcional (~20px): nota de fonte/período ("Fechamento Abril/2026").
- Logos: `assets/code_logo.png` (autoria/rodapé, canto inferior direito, discreto)
  e `assets/grupo_lutiner.png` (identidade do cliente, canto superior esquerdo
  do canvas, ao lado do título do dashboard).
- Imagem `assets/background_lutiner.jpg`: aplicar apenas na página de capa
  (Resumo Executivo) como plano de fundo com um overlay branco/translúcido
  atrás dos cards, para não comprometer legibilidade. Não aplicar em páginas
  analíticas densas (tabelas do DRE) — usar fundo sólido `#FFFFFF`/`#F4F6F6`
  nessas páginas. (Backgrounds de imagem não fazem parte do tema JSON —
  aplicar manualmente via Formatar Página > Plano de fundo em cada página.)

## Hierarquia de páginas sugerida

Derivada da estrutura do DRE gerencial (17 linhas) e das fatos do modelo estrela:

1. **Resumo Executivo** — DRE sintético (17 linhas em cards/waterfall resumido),
   KPIs: Vendas, Margem, Resultado antes IR e CSLL, %Margem. Filtro
   Matriz/Filial/Grupo em destaque (regra de negócio: sempre reportar as 3 visões).
2. **DRE Gerencial Detalhado** — tabela matricial com as 17 linhas (fMargem,
   fVerba, fComissao, fDRELinha) por Equipe, com colunas Matriz | Filial | Grupo
   e %S/V. Página "de referência" para a diretoria, alta densidade de dados.
3. **Vendas, CMV e Margem** — fMargem por Equipe/Departamento: barras de Vendas
   vs CMV, tendência não se aplica (só há Abril/2026), ranking de Departamentos.
4. **Verbas e Impostos sobre Vendas** — fVerba e componentes de imposto
   (ICMS/PIS/COFINS) de fMargem, por Equipe.
5. **Remunerações e Equipes** — fComissao (comissão + encargos) e fDRELinha
   linhas 8-10 (Promotores/Gestão, Despesas Diretas, Despesas Reembolsáveis).
6. **Logística e Rateios** — fDRELinha linhas 13-14 (Logística Interna/Externa)
   e 16 (Rateio Comercial/Adm/Financeiro), com comparação Matriz x Filial.
7. **Matriz x Filial** (opcional, se a diretoria pedir visão comparativa isolada) —
   as mesmas métricas-chave lado a lado por Unidade.

Máximo de 7 páginas para não diluir a leitura; páginas 6-7 podem ser
combinadas se o volume de visuais por página ultrapassar o limite abaixo.

## Princípios

- Máx. 6-8 visuais por página; 1 pergunta de negócio por página.
- Números grandes → **cards** (usar cor `#1F6B63` para o valor, `#8A8A8E` para
  o rótulo/subtítulo).
- Comparação entre categorias (Equipe, Departamento, Unidade) → **barras**
  horizontais quando os rótulos de categoria forem longos (ex.: nomes de
  Departamento/Conta).
- Composição (ex.: CMV com Verbas e Impostos, Remuneração com encargos) →
  **barras empilhadas 100%** ou **gráfico de cascata** (waterfall) para o DRE
  sintético (linhas 1 a 17 encadeadas) — nunca pizza com mais de 4 fatias.
- Variação positiva/negativa (Resultado, %Margem vs meta) → aplicar as cores
  semânticas `#2A8C82` (bom) / `#C2553F` (ruim) via formatação condicional,
  nunca as cores categóricas genéricas.
- Rótulos de dados diretamente nas barras/cards em vez de eixo numérico
  quando houver poucas categorias (até ~8), reduzindo poluição visual.
- Tabelas de detalhe (DRE Detalhado) usam o `tableAccent` (`#45B8AC`) apenas
  no cabeçalho; linhas com zebra leve `#F4F6F6`, sem cor de fundo por célula
  (exceto formatação condicional de resultado).
