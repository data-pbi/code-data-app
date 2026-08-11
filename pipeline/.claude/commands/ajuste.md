---
description: Edições pontuais em relatório pronto (modo alterar) usando a skill powerbi-report-authoring diretamente. Para redesign de páginas inteiras, use /relatorio.
argument-hint: descrição da alteração desejada
---

Você vai executar uma alteração pontual no relatório existente: $ARGUMENTS

## Regras
1. Leia `artefatos/00_inicio.md`, `01b_modelo_existente.md` (obrigatório —
   se não existir, rode antes o subagent auditor-modelo) e
   `00_contexto_cliente.md` se houver.
2. **Escopo mínimo**: altere SOMENTE o que foi pedido. Nada de "aproveitar
   para melhorar" outros visuais sem perguntar.
3. Roteamento por tipo de pedido:
   - Mudança visual/formatação/tema/layout com decisão de design envolvida →
     consulte a skill powerbi-report-design antes (ela produz o brief; modo
     crítica/redesign), depois implemente com powerbi-report-authoring.
   - Mudança mecânica (mover visual, trocar campo, adicionar filtro/slicer,
     renomear página) → skill powerbi-report-authoring direto.
   - Se exigir medida/coluna nova no modelo → delegue ao subagent
     engenheiro-dax ANTES de mexer no visual (atualize a spec com a medida).
4. Loop obrigatório: editar → `powerbi-report-author validate` → recarregar
   Desktop → screenshot → mostrar ao usuário → confirmar ou corrigir.
5. Antes da primeira edição, faça backup: copie a pasta `pbip/*.Report/` para
   `artefatos/backups/{data-hora}/`.
6. Registre a alteração em `artefatos/06_log_relatorio.md` (crie se não existir).
