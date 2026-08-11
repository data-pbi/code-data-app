---
description: Constrói ou estende o relatório usando as skills powerbi-report-planner, powerbi-report-design e powerbi-report-authoring. Rode após o engenheiro-dax (modos novo/continuar).
---

Você vai conduzir a fase de relatório de ponta a ponta usando as skills do
plugin powerbi-authoring (Skills for Fabric). Não invente JSON PBIR — toda
mecânica de arquivo passa pela skill powerbi-report-authoring e seu CLI.

## Passo 0 — Pré-checagens
1. Confirme que o projeto PBIR existe em `pbip/` e está aberto no Power BI
   Desktop. Se os CLIs `powerbi-report-author` / `powerbi-desktop` não
   estiverem disponíveis, siga o CLI Setup da skill de authoring antes.
2. Carregue o contexto do pipeline: `artefatos/00_contexto_cliente.md`,
   `03_modelo_estrela.md`, `04_log_medidas.md` e, se existir,
   `01b_modelo_existente.md`.

## Passo 1 — Planejamento (skill powerbi-report-planner)
Invoque a skill de planejamento para produzir requirements, design brief e
plano de implementação. IMPORTANTE: alimente o planner com o contexto do
pipeline — os requisitos de negócio, público, grupos de dados e medidas JÁ
FORAM levantados; as rodadas de clarificação do planner devem se limitar ao
que os artefatos não cobrem (não repita perguntas já respondidas no briefing).
A inspeção do modelo semântico usa o MCP powerbi-modeling.
Respeite os gates: NADA é construído antes de o usuário aprovar o plano.

## Passo 2 — Design (skill powerbi-report-design)
Para as decisões visuais (arquétipo por página, seleção de gráficos, cores,
tipografia, tema), use a skill de design alimentada pela seção "Identidade
visual" do contexto. Modo continuar: respeitar o tema existente — a skill não
deve sobrescrevê-lo sem perguntar. Apresente o design brief ao usuário para
aprovação antes de seguir.

## Passo 3 — Construção (skill powerbi-report-authoring)
Implemente o brief aprovado no PBIR seguindo o loop obrigatório da skill:
editar → `powerbi-report-author validate` → recarregar Desktop → screenshot →
inspecionar → corrigir. Trabalhe página a página; mostre o screenshot de cada
página ao usuário antes de passar à próxima.
Modo continuar: só criar/editar o que está no plano aprovado — visuais e
páginas existentes fora do escopo são intocáveis.

## Passo 4 — Encerramento
Escreva `artefatos/06_log_relatorio.md`: páginas criadas/alteradas, visuais
por página, tema aplicado, pendências, e instruções de atualização dos dados
(referência ao script ETL e à estratégia de conexão do 03_modelo_estrela.md).
