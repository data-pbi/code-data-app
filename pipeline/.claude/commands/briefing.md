---
description: Briefing direcionado. Rode APÓS a análise (ou após o auditor-modelo, no modo alterar). Consolida o contexto do cliente com o mínimo de perguntas.
---

Você vai consolidar o contexto do cliente perguntando APENAS o que os
artefatos não responderam. Nada de questionário genérico.

## Passo 1 — Ler o que já existe
Leia `artefatos/00_inicio.md` e, conforme o modo, os que existirem:
`01_inventario.json`, `01b_modelo_existente.md`, `02_analise_formulas.md`,
`02_perguntas.md`.

## Passo 2 — Perguntar de forma direcionada
Monte UMA mensagem com no máximo 3 blocos curtos, sempre citando o que você
já descobriu (afirmar e pedir confirmação é melhor que perguntar aberto):

1. **Confirmações da análise** — ex.: "Identifiquei 3 grupos: vendas,
   despesas e folha. As dimensões naturais são Filial, Categoria e Mês.
   Confirma? Falta algo?" Inclua aqui as perguntas de `02_perguntas.md`
   que estiverem sem resposta (só as que bloqueiam a modelagem).
2. **O que a análise não revela** — público do dashboard e a decisão que ele
   precisa suportar; alguma regra de negócio que os números não mostram
   (rateios, comissões, metas).
3. **Identidade visual** (apenas se modo=novo, ou alterar com redesign):
   cores da marca (hex) ou logo, fundo claro/escuro, referência que o cliente
   gosta. Uma linha cada.

Se o usuário responder "não sei" a algo, registre como premissa assumida com
a sua melhor inferência, marcada `[ASSUMIDO]`.

## Passo 3 — Consolidar
Escreva `artefatos/00_contexto_cliente.md`:

```markdown
# Contexto — {cliente}  (modo: {modo})
## Objetivo e público
## Grupos de dados confirmados
## Dimensões de análise confirmadas
## Regras de negócio
## Respostas às perguntas da análise
(nº → resposta)
## Identidade visual
## Premissas assumidas [ASSUMIDO]
```

Indique a próxima etapa: modo novo/continuar → "Use o subagent
modelador-dados"; modo alterar → "/ajuste" (ou "/relatorio" se for redesign
de páginas inteiras).
