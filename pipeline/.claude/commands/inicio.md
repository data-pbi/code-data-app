---
description: Intake mínimo do projeto (4 perguntas). Sempre a primeira etapa.
---

Faça APENAS estas perguntas, em uma única mensagem, e aguarde:

1. **Modo de trabalho**: (a) novo — construir do zero, (b) continuar — evoluir
   trabalho já iniciado, (c) alterar — modificar relatório pronto?
2. **Cliente e objetivo em 1 frase** (ex.: "Lutiner — DRE gerencial mensal").
3. **Onde estão as planilhas de origem?** (caminho; responda "n/a" se modo alterar
   sem dados novos)
4. **Existe .pbix/.pbip?** (caminho; "não" se do zero)

Depois:
- Se houver planilhas fora de `planilhas_origem/`: copie-as para lá (Bash),
  preservando subpastas. Nunca mover, sempre copiar.
- Se houver `.pbix` mas não `.pbip`: instrua o usuário a salvar como `.pbip`
  (formato PBIR) dentro de `pbip/` e aguarde confirmação. Se já houver `.pbip`,
  copie o projeto para `pbip/`.
- Escreva `artefatos/00_inicio.md`:

```markdown
# Início — {cliente}
- Modo: novo | continuar | alterar
- Objetivo: {1 frase}
- Planilhas: planilhas_origem/ ({n} arquivos) | n/a
- Projeto PBIP: pbip/{nome}.pbip | não existe ainda
- Data: {AAAA-MM-DD}
```

Por fim, indique a próxima etapa conforme o modo:
- **novo**: "Use o subagent inventario-planilhas"
- **continuar**: "Use o subagent auditor-modelo, depois o inventario-planilhas"
- **alterar**: "Use o subagent auditor-modelo, depois rode /briefing"

NÃO faça perguntas sobre negócio, dimensões ou identidade visual aqui — isso
é papel do /briefing, que roda após a análise.
