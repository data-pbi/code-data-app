# Log de Alterações do Relatório — Lutiner

## 2026-07-05 — Nova página "Custos" (/ajuste, modo alterar)

**Backup pré-edição:** `artefatos/backups/20260705-225811/projeto_lutiner.Report/`

**Escopo:** adicionar página nova "Custos" ao relatório existente. Nenhuma
página ou visual existente foi alterado (confirmado via diff contra o
backup — `Visão Executiva` e `Resultado por Equipe` idênticos ao original;
único arquivo modificado fora da pasta nova foi `pages.json`, que ganhou a
referência à página nova em `pageOrder`).

### Página criada
- **Custos** (id `b42cbb2d27d42132b7f7`), 1280×720, `FitToPage`, **sem
  background** (canvas transparente — usuário vai aplicar imagem de fundo
  por fora depois). Adicionada ao final do `pageOrder`; `activePageName`
  mantido em "Visão Executiva" (sem alteração de página ativa).

### Padrão visual
Extraído das páginas "Visão Executiva" e "Resultado por Equipe" e
documentado em `artefatos/padrao_visual.md` antes da criação — usado como
referência para todos os visuais novos (cores, fontes, eixos, slicers,
padding/borda).

### Visuais criados (7)
| Visual | Tipo | Conteúdo |
|---|---|---|
| Título da página | textbox | "Custos - Abril/2026" — mesma fonte/cores brancas do padrão das outras páginas (ficará correto quando o background for aplicado) |
| Slicer Ano | slicer (Dropdown) | `dCalendario.Ano`, syncGroup "Ano" (sincronizado com as outras páginas) |
| Slicer Mês | slicer (Dropdown) | `dCalendario.NomeMes`, syncGroup "NomeMes" (sincronizado) |
| Slicer Unidade | slicer (Basic) | `dUnidade.NomeUnidade`, filtro padrão "Matriz", syncGroup "NomeUnidade" (sincronizado) |
| Slicer Equipe | slicer (Dropdown) | `dEquipe.NomeEquipe` — **novo**, não existia em nenhuma página; syncGroup "NomeEquipe" próprio (não sincroniza com outras páginas, que não têm esse slicer) |
| Composição de custos por equipe | columnChart | **Duplicado** do visual já existente em "Resultado por Equipe" (original preservado intocado). 6 medidas: Remuneração Promotores e Gestão, Despesas Diretas/Reembolsáveis, Custo Logística Interna/Externa, Rateio Comercial |
| Composição de custos por unidade | columnChart | Mesmas 6 medidas, quebra por `dUnidade.NomeUnidade` |
| Drivers de custo - Custo de vendas | clusteredBarChart | CMV a Custo Médio, Verbas a Receber, Impostos sobre Vendas (separado por ter escala ~10x maior que as demais) |
| Drivers de custo - Despesas operacionais | clusteredBarChart | As mesmas 6 medidas de despesas, ranking agregado (sem quebra por dimensão) |
| Evolução de custos | lineChart | Mesmas 6 medidas por `dCalendario.AnoMes` — hoje mostra só abril/2026 (ponto único), vira linha de tendência conforme novos meses forem carregados |

**Nenhuma medida ou coluna nova foi criada no modelo** — todos os visuais
usam exclusivamente medidas já existentes em `_Medidas`.

### Decisões/ajustes durante a construção
- Achado da auditoria (`fRemuneracaoGestao` sem coluna de data) foi
  **corrigido/descartado** — verificação direta do TMDL mostrou que a coluna
  e o relacionamento já existiam; nada precisou ser criado no modelo.
- Gráfico único "Maiores drivers de custo" (9 medidas) ficou ilegível
  (CMV a Custo Médio ~R$13,3 Mi esmagava as demais ~R$0,6–3,1 Mi) — dividido
  em 2 gráficos por faixa de escala, a pedido do usuário.
- Título e rótulos dos slicers mantidos com a cor branca padrão (igual às
  outras páginas) por decisão explícita do usuário — ficam de baixo
  contraste até a imagem de fundo ser aplicada por fora.

### Validação
`powerbi-report-author validate` a cada lote de mudanças: sempre os mesmos
6 erros / 1 warning **pré-existentes** (tema com propriedades desconhecidas,
`tableEx` incompleto na página oculta "DRE Completo v1", schema unreachable
por rede) — nenhum erro novo introduzido pela página Custos.

### Screenshots de validação
Capturados a cada visual via `powerbi-desktop screenshot`, revisados e
aprovados pelo usuário em checkpoints (estrutura+slicers; composição por
equipe; composição por unidade; drivers separados; conjunto final).
