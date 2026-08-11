# Arquitetura multi-tenant — o que está pronto e o que falta

## A regra que sustenta tudo

A dependência aponta numa direção só:

```
clients/<slug>  ──▶  core        permitido
core            ──▶  clients     PROIBIDO
```

Se algum arquivo em `core/` precisar importar um cliente, a separação vazou.
No backend isso é verificável: `grep -r "app.clients" backend/app/core/` tem
que voltar vazio (exceto `registry.py`, que é justamente a fronteira).

## O que ficou em cada lado

**Plataforma (`core/`)** — igual para todo cliente:
auth (JWT, papéis, CRUD de usuários), comentários contextuais (incluindo o
registro de escopo por visual), `DataStore` (leitura de CSV com cache por
mtime), runner de jobs, filtro global e o UI kit.

**Cliente (`clients/<slug>/`)** — o negócio dele:
a DRE de 17 linhas, as medidas e o waterfall, as rotas de dados, os scripts de
ETL, as páginas do dashboard e a marca.

## Fase A — concluída nesta migração

- Isolamento físico do código: `core/` × `clients/<slug>/`, nos dois lados.
- Dados fora do pacote: `clients/<slug>/data/`, resolvidos por
  `config.dir_cliente()` em vez de caminhos relativos à raiz do repositório.
- Estado de runtime em `backend/var/` (banco + segredo do JWT), fora do código
  e fora do versionamento.
- Registry: `backend/app/clients/registry.py` descobre todo pacote que exporte
  `CLIENTE`; `main.py` monta o que achar, sem citar nenhum cliente.
- URLs namespeadas: `/api/c/<slug>/...` já existe, com alias em `/api/...`
  para o cliente ativo.
- Manifesto no front: marca, navegação e páginas saem de
  `src/clients/<slug>/index.ts` — `App.tsx` e `Sidebar.tsx` não citam Lutiner.

Um deploy pode servir **vários** clientes agora — o backend já roteia por
slug (`/api/c/<slug>/...`) e o front resolve o manifesto certo por usuário —
mas só **um** deles tem dado real por trás (`STORE` continua singleton, ver
item 4 da Fase B). Os demais existem como placeholders "em construção":
zero backend, só uma entrada no catálogo do front + um arquivo de logo.

## Fase B — para dois clientes com dado real no mesmo deploy

1. ✅ **Vincular usuário a cliente.** Coluna `cliente_slug` (TEXT, nullable)
   em `usuarios` — 1:1, não N:N (decisão: só o papel "cliente" precisa de
   vínculo; "gestor" vê todos os clientes, sem tabela de associação).
   `app/core/auth/models.py` (`_validar_slug`, `model_validator` em
   `UsuarioCriar`) + `app/core/auth/db.py` (`_COLUNAS_EXTRA`, backfill
   idempotente pro `CLIENTE_ATIVO` em usuários pré-existentes).
2. ✅ **Autorizar por tenant.** `exigir_acesso_ao_cliente(slug)` em
   `app/core/auth/deps.py`, aplicada no loop de `main.py` que monta os
   routers de cada cliente. Bloqueia papel=cliente de acessar um slug que
   não é o seu (403); gestor e admin sempre passam.
3. ⬜ **Escopo nos comentários.** Ainda pendente — `contexto_hash` não leva
   o slug do cliente. Inofensivo enquanto só um cliente tem comentários
   reais; vira colisão no dia em que um segundo cliente real usar os mesmos
   `visualId`.
4. ⬜ **`DataStore` por cliente.** Ainda um singleton. Sem isso, dois
   clientes com dado real no mesmo processo serviriam a mesma base pros
   dois — por isso o requisito desta rodada foi resolvido só com
   placeholders (sem `DataStore` nenhum), não com um segundo cliente real.
5. ⬜ **Front com slug na URL.** A seleção do gestor vive em
   `sessionStorage` (`useClienteSelecionado`), não na URL — refresh mantém
   a escolha, mas não é linkável/compartilhável ainda.
6. ✅ **Seletor de cliente no shell.** `SeletorCliente.tsx` (gestor escolhe
   entre todos os clientes do catálogo, incluindo placeholders) +
   `ClienteEmConstrucao.tsx` (tela de aviso) + `ClienteAtivoContext` (
   substitui o `clienteAtivo` fixo por um valor resolvido em runtime, por
   usuário/sessão). Admin ganhou shell próprio (`AdminHeader` + `Usuarios`),
   sem nenhuma das providers de dashboard montadas. Logos vêm de
   `clients/<slug>/assets/`, servidos em dev por um middleware do Vite
   (`vite.config.ts::servirAssetsDeCliente`) — nunca precisam ser copiados
   pra dentro de `frontend/`.

Itens 3-5 continuam na mesma ordem sugerida: só valem a pena quando um
segundo cliente **real** (com dado, não placeholder) entrar em produção.

## Dívida de segurança a vigiar: o alias `/api/*`

`main.py` monta `/api/*` (sem slug) sempre apontando pro `CLIENTE_ATIVO` do
backend. `FiltersContext.tsx` chama `apiGet("/api/filters")` sem prefixo —
por isso o front **nunca monta `FiltersProvider`/`CommentsProvider` para um
cliente com `status !== "disponivel"`** (ver `App.tsx`): montar essas
providers pra uma tela "em construção" faria a chamada sem prefixo voltar
com dado do `CLIENTE_ATIVO` por baixo, silenciosamente. Essa regra segura o
comportamento hoje, mas é uma correção **na UI**, não no dado — o dia em que
existir um segundo cliente **real**, os hooks/contexts que chamam `/api/...`
direto (`FiltersContext`, `useApi`, etc.) precisam passar a prefixar
`/api/c/<slug>` explicitamente. Esse é o trabalho real do item 5 da Fase B.

## Dívidas conhecidas

- **Logos de cliente só funcionam no dev server.** `servirAssetsDeCliente`
  (`frontend/vite.config.ts`) é um middleware do `configureServer`, que só
  roda em `npm run dev`. Um `vite build` de produção não inclui essa lógica
  — os arquivos de `clients/<slug>/assets/` precisam ser copiados pra
  `frontend/public/clients/<slug>/` antes do build (manual, ou um
  `writeBundle`/`vite-plugin-static-copy` a acrescentar quando essa rota de
  deploy existir). Hoje o projeto só roda via dev server, então isso é
  teórico — vira real no dia em que alguém rodar `vite build`.

- `core/comments/contexto.py` guarda o registro `VISUAIS` — que é **dado do
  cliente** dentro do core. Não é um vazamento de import (a regra do `grep`
  continua limpa), mas um segundo cliente não teria como declarar os visuais
  dele. A correção é o `Cliente` do manifesto expor `visuais` e o `contexto`
  consultar o registry sob demanda (import tardio, para não criar ciclo).

- `config.py` ainda mistura constantes globais (JWT, senha mínima) com as de
  negócio do Lutiner (`LINHAS_DRE`, `ID_MATRIZ`, taxas). Deviam migrar para
  `app/clients/lutiner/config.py`; ficou de fora para não misturar movimentação
  de arquivos com mudança de código na mesma passada.
- As variáveis de ambiente ainda usam o prefixo `LUTINER_`. Renomear para
  `APP_` exige tocar em `config.py` e no `.env` juntos.
- Nada lê o `.env` do backend automaticamente — o processo depende das
  variáveis já exportadas no ambiente. Para o `.env` valer de fato, falta
  `python-dotenv` no `requirements.txt` (já vem como dependência transitiva
  do `uvicorn[standard]`, só falta o `load_dotenv()`) e um `load_dotenv()`
  no topo do `config.py`. O `.env` do frontend, esse sim, o Vite lê sozinho.

## Como cadastrar um cliente novo

**Placeholder (sem dashboard ainda)** — 100% frontend, zero backend:
1. `frontend/src/clients/<slug>/index.ts` com manifesto mínimo: `{ slug,
   nome, descricao: "Em construção", logoUrl: "/clients/<slug>/logo.png",
   status: "em_construcao", rotas: [] }`.
2. Registrar em `frontend/src/clients/index.ts`: `CLIENTES[novo.slug] = novo`.
3. Criar `frontend/public/clients/<slug>/logo.png` manualmente — sem o
   arquivo, o card cai num ícone genérico (`onError` no `<img>`).
4. Nenhuma mudança de backend: sem pasta em `app/clients/<slug>/`, o cliente
   nunca aparece em `registry.descobrir()`, não monta rota nenhuma, e o
   `DataStore` nem sabe que ele existe.

**Virar real**: criar `backend/app/clients/<slug>/` com manifesto real
(mesmo padrão de `lutiner/__init__.py`), criar as páginas em
`frontend/src/clients/<slug>/pages/`, trocar `status` pra `"disponivel"` e
preencher `rotas` no manifesto do front. Nesse momento, revisitar a dívida
do alias `/api/*` acima — ela deixa de ser inofensiva.
