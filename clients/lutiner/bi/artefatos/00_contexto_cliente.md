# Contexto do Cliente: Lutiner

## Negócio
- Ramo: Distribuidora de diversos itens
- Objetivo do dashboard: DRE gerencial de fechamento mensal, apresentado tanto de forma sintética (DRE) quanto detalhada e visual. Cobre Vendas, CMV, Verbas, Impostos, Despesas por equipes, Resultados, entre outros.
- Público: Diretoria e gerência
- Regras de negócio peculiares:
  - Existe Matriz e Filial: devem ser reportadas **separadamente** e também **consolidadas (total)**.
  - "Grupo" = grupo de produtos / Business Unit.
  - "Departamento" é outra dimensão, distinta de Grupo. **Verificar durante a análise das planilhas** se cada Departamento pertence a apenas um Grupo ou se pode ter mais de um Grupo associado ao mesmo Departamento (possível relação N:N — atenção na modelagem).
  - Existem rateios e comissões: os resultados finais já aparecem calculados nas planilhas, mas com fórmulas visíveis, permitindo rastrear a composição do cálculo até a fonte do dado (que pode já estar pronta/editada). O `analista-formulas` deve decifrar essas fórmulas.
  - Estrutura do DRE gerencial (ordem oficial dos grupos/métricas, cada um composto por diversas informações e cálculos específicos):
    1. Vendas
    2. Custo Médio
    3. Verbas
    4. Impostos sobre Vendas
    5. CMV com Verbas e Impostos
    6. Remunerações com encargos Vendedores
    7. Margem
    8. Remuneração Promotores e Gestão
    9. Despesas diretas das equipes
    10. Despesas reembolsáveis equipes
    11. Resultado direto das equipes
    12. Provisão de perdas e inadimplências
    13. Custo da logística interna
    14. Custo da logística externa
    15. Resultado direto da operação
    16. Rateio comercial adm e financeiro
    17. Resultado antes IR e CSLL

## Planilhas de origem
- Organização das pastas: uma única pasta com todos os ~37 arquivos (alguns arquivos separados por Filial/Matriz, outros não separados). Algumas planilhas têm múltiplas abas.
- Periodicidade / período: mensal — no momento cobre apenas **abril/2026**.
- Padronização entre arquivos: **não padronizado** — os 37 arquivos têm estruturas diferentes entre si.
- Abas/arquivos a ignorar: ignorar abas que não impactem as planilhas de resultado. As planilhas de resultado devem ser usadas como base/validação dos dados finais.
- Dados sensíveis: cliente acredita que não há dados sensíveis (salários, CPF), mas confirmar durante o inventário.

## Modelo esperado
- Grupos de dados: os 17 grupos do DRE listados acima (Vendas, Custo Médio, Verbas, Impostos sobre Vendas, CMV com Verbas e Impostos, Remunerações com encargos Vendedores, Margem, Remuneração Promotores e Gestão, Despesas diretas das equipes, Despesas reembolsáveis equipes, Resultado direto das equipes, Provisão de perdas e inadimplências, Custo da logística interna, Custo da logística externa, Resultado direto da operação, Rateio comercial adm e financeiro, Resultado antes IR e CSLL).
- Dimensões de análise: Filial/Matriz (+ Total), Grupo (produto/BU), Departamento (verificar cardinalidade com Grupo), Tempo (mês — atualmente só abril/2026).
- .pbix existente: não — começar com o Power BI Desktop em branco.
- Estratégia de atualização: por enquanto, realimentação **manual** das planilhas padrão. Está prevista uma automação/ETL no futuro, mas **não deve ser desenvolvida agora**.

## Identidade visual
- Cores da marca (hex): tema de referência em `assets/tema_code_consultoria.json`. Cor principal (destaque): `#45B8AC` (teal). Texto/grafite: `#3A3A3C`. Paleta de dados: `#45B8AC`, `#3A3A3C`, `#6FC9BF`, `#2A8C82`, `#8A8A8E`, `#1F6B63`, `#B8DDD8`, `#5A5A5E`, `#D4A24C`, `#C4C4C8`. Fundo: `#FFFFFF` / fundo claro `#F4F6F6`. Bom/neutro/ruim: `#2A8C82` / `#8A8A8E` / `#C2553F`. Fonte: Segoe UI / Segoe UI Semibold.
  - Logos disponíveis: `assets/code_logo.png`, `assets/grupo_lutiner.png`.
  - Imagem de background: `assets/background_lutiner.jpg`.
- Estilo: moderno corporativo.
- Referências: NAO INFORMADO (sem referência externa de dashboard).

---

# Contexto — Lutiner (modo: alterar — delta "nova página de Custos", 2026-07-05)

## Objetivo e público
Nova página "Custos" no relatório já publicado, para o mesmo público (Diretoria/gerência). Decisão que a página precisa suportar: identificar os maiores drivers de custo e acompanhar a evolução dos custos ao longo do tempo. Somente dados realizados (sem orçado/meta).

## Grupos de dados confirmados
Reusar integralmente as medidas de custo/despesa já existentes na tabela `_Medidas` — nenhuma medida nova é necessária: `CMV a Custo Médio`, `Verbas a Receber`, `Impostos sobre Vendas`, `Remuneração Promotores e Gestão`, `Despesas Diretas das Equipes`, `Despesas Reembolsáveis Equipes`, `Custo Logística Interna`, `Custo Logística Externa`, `Rateio Comercial, Adm e Financeiro` (linhas 2, 3, 4, 6, 8, 9, 10, 13, 14, 16 do DRE).

## Dimensões de análise confirmadas
Totais e composição de custos, quebrados por Unidade (Matriz/Filial) e Equipe — Departamento não é necessário nesta página. Período via os mesmos slicers sincronizados de Ano/Mês das demais páginas.

## Regras de negócio
- O visual "Composição de custos por equipe" (hoje em "Resultado por Equipe") deve ser **duplicado** na nova página de Custos — permanece também na página original, sem remover nada de lá (regra do delta).
- Página de Custos abre com filtro padrão Unidade = "Matriz", igual às demais páginas.
- Mesmo tema (`Tema_Lutiner`) e mesma linha de fundo das páginas atuais — sem fundo dedicado para esta página.

## Respostas às perguntas da análise
1. Duplicar o visual "Composição de custos por equipe" → confirmado, duplicar (manter nas duas páginas).
2. Slicers de período + tratamento de `fRemuneracaoGestao` sem data → **premissa da pergunta estava errada** (ver correção no item 8 de `01b_modelo_existente.md`): a tabela já tem `DtReferencia` e relacionamento ativo com `dCalendario`. Nenhuma ação de modelo é necessária.
3. Filtro padrão de Unidade → confirmado, manter "Matriz".
4. Decisão suportada pela página → maiores drivers de custo + evolução no tempo.
5. Orçado vs. realizado → só realizado.
6. Nível de detalhe → totais e composição, quebrado por Unidade e Equipe (sem Departamento).

## Identidade visual (delta)
Sem mudanças — reusar tema e fundo já em uso nas páginas atuais.

## Premissas assumidas [ASSUMIDO]
- [ASSUMIDO] As 3 páginas ocultas ("v1", drafts supersedidos) permanecem intocadas — fora do escopo desta tarefa.
- [ASSUMIDO] As medidas `Valor DRE 2` / `Valor DRE Cascata 2` (redundâncias identificadas na auditoria) não são tocadas — não fazem parte do escopo da página de Custos.
