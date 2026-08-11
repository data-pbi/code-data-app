# Pipeline BI v2 — Planilhas → Modelo Estrela → Relatório Power BI (PBIP/PBIR)

Pipeline de agentes + skills que constrói OU evolui soluções Power BI a partir
de planilhas de clientes. Suporta três MODOS (definidos no /inicio):
- **novo**: construir do zero
- **continuar**: evoluir um trabalho já iniciado (adicionar dados/medidas/páginas)
- **alterar**: modificar relatório pronto (design, visuais, correções)

## Formato de projeto: PBIP/PBIR obrigatório
Todo trabalho de relatório acontece sobre um projeto `.pbip` com formato PBIR
salvo em `pbip/`. Se o cliente só tem `.pbix`: abrir no Power BI Desktop >
Arquivo > Salvar como > `.pbip` (com "Power BI Project (.pbip) save option" e
PBIR habilitados nas Opções > Recursos em Versão Prévia).

## Fluxo e artefatos

| Etapa | Executor | Modos | Escreve |
|-------|----------|-------|---------|
| 0 | `/inicio` (chat) | todos | `artefatos/00_inicio.md` |
| 1 | subagent `inventario-planilhas` | novo, continuar | `artefatos/01_inventario.json` |
| 1b | subagent `auditor-modelo` | continuar, alterar | `artefatos/01b_modelo_existente.md` |
| 2 | subagent `analista-formulas` | novo, continuar | `artefatos/02_analise_formulas.md`, `02_perguntas.md` |
| 3 | `/briefing` (chat, direcionado) | todos | `artefatos/00_contexto_cliente.md` |
| 4 | subagent `modelador-dados` | novo, continuar | `artefatos/03_modelo_estrela.md`, `planilhas_padrao/` |
| 5 | subagent `engenheiro-dax` | novo, continuar | medidas via MCP, `artefatos/04_log_medidas.md` |
| 6 | `/relatorio` (chat + skills planner/design/authoring) | novo, continuar | páginas/visuais no PBIR |
| 6b | `/ajuste` (chat + skill authoring) | alterar | edições no PBIR |

## Regras universais (todos os agentes e comandos)

1. **Nunca prossiga com premissa ambígua** — retorne perguntas numeradas.
2. **Leia `artefatos/00_inicio.md` primeiro.** Sem ele: "Execute /inicio."
   Respeite o MODO: em `continuar`/`alterar`, leia também `01b_modelo_existente.md`.
3. **Regra do delta (modos continuar/alterar):** NUNCA renomear, alterar ou
   excluir tabela, coluna, medida, relacionamento ou visual EXISTENTE sem
   aprovação explícita registrada. Reusar o que existe; criar só o que falta;
   novas medidas não podem colidir com nomes existentes.
4. **Star schema é lei** (`f`/`d` prefixos, `dCalendario` obrigatória,
   granularidade máxima; linhas de input são dados, subtotais são medidas DAX).
   Em `continuar`, adotar a convenção de nomes JÁ USADA no modelo existente.
5. **Eficiência no tratamento de dados** (ver seção abaixo).
6. Nomenclatura pt-BR sem acentos em nomes técnicos; medidas com nomes de negócio.
7. Cada executor escreve apenas seus artefatos; saídas em MD/JSON/CSV.

## Mandamentos de eficiência (etapas 1, 2 e 4)

- Ler cada arquivo de origem UMA vez (openpyxl `read_only=True` para varredura;
  pandas vetorizado para transformação; nunca loop célula a célula).
- Analisar 1-2 arquivos representativos por grupo estrutural, nunca todos.
- Modelo enxuto: importar SOMENTE colunas usadas em relacionamento, medida ou
  visual previsto; chaves como inteiro; Date em vez de DateTime; nada de
  colunas calculadas DAX quando o cálculo cabe no ETL; nada de coluna quando
  deve ser medida.
- Recomendar desativar "Auto date/time" no arquivo (Opções > Carregamento de
  Dados) — dCalendario única cobre tudo.
- Atualização recorrente: preferir conector de Pasta do Power Query apontando
  para `planilhas_padrao/` (novos CSVs entram sem retrabalho).

## Skills do plugin powerbi-authoring (Skills for Fabric)

Etapas 6/6b usam: `powerbi-report-planner` (requisitos, brief e plano com
aprovação), `powerbi-report-design` (arquétipos, cores, layout — produz o
design brief), `powerbi-report-authoring` (mecânica PBIR: cria/edita páginas,
visuais, tema; valida com `powerbi-report-author validate`; recarrega o
Desktop e captura screenshot via CLI `powerbi-desktop`).
Loop obrigatório do authoring: editar → validar → recarregar → screenshot →
inspecionar → corrigir. Nunca escrever JSON PBIR de memória — usar o CLI de
metadados da skill.

## Quirks conhecidos do MCP powerbi-modeling
- Desativar relacionamento: `Update` com `isActive: False` (Deactivate falha).
- Validar toda medida com consulta DAX antes de concluir.

## Checkpoints humanos
Pipeline não roda em cadeia automática: o usuário aprova cada artefato.
No `/relatorio`, os gates de aprovação do planner (requirements → brief →
plan → build) são obrigatórios.
