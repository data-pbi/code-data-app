# code_data_app

Plataforma web de dashboards de BI, multi-cliente. Login e administração de
usuários são **globais**; cada cliente é um **módulo isolado** com suas páginas,
sua camada semântica e seus dados.

Migrado de `power bi mcp/pipeline-bi-v2` (que permanece como backup somente
leitura) pelo script em `scripts/migrar_para_code_data_app.ps1`.

## Subir o projeto

```powershell
# backend  (http://localhost:8000)
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\run_backend.bat

# frontend (http://localhost:5173)
cd ..\frontend
npm install
npm run dev
```

O login inicial vem do banco copiado em `backend/var/app.db` (as contas e as
sessões existentes continuam valendo, porque `backend/var/.jwt_secret` veio
junto). Num banco vazio, o primeiro startup cria `admin` / `admin123`.

Cada papel cai num lugar diferente depois do login:
- **admin** — só gestão de usuários (`/usuarios`), nunca vê dashboard.
- **gestor** — tela de seleção de cliente (cards com logo); escolhe qualquer
  um, inclusive placeholders "em construção"; troca a qualquer momento pela
  sidebar.
- **cliente** — vai direto pro dashboard do `clienteSlug` vinculado a ele
  (campo obrigatório no cadastro do usuário, definido pelo admin); nunca vê
  o seletor.

## Mapa do repositório

| Pasta | O que é |
|---|---|
| `backend/app/core/` | plataforma: auth, comentários, loader, jobs |
| `backend/app/clients/<slug>/` | código do cliente: semântica, rotas, ETL |
| `frontend/src/auth/` | login global, sessão e administração de usuários |
| `frontend/src/core/` | UI kit, contexts, hooks e componentes reusáveis |
| `frontend/src/clients/<slug>/` | páginas e visuais do dashboard do cliente |
| `clients/<slug>/data/` | planilhas do cliente (origem, padrão, geradas) |
| `clients/<slug>/bi/` | projeto Power BI (`pbip`) e artefatos do pipeline |
| `pipeline/` | metodologia de BI (agentes e comandos), global |
| `backend/var/` | estado de runtime: banco e segredo do JWT (**não versionar**) |

## Camadas da API

```
/api/auth/*         /api/usuarios/*      /api/comentarios/*     ← global
/api/c/<slug>/*                                                 ← por cliente
/api/*                                                          ← atalho do cliente ativo
```

O atalho existe para o front atual, que ainda chama `/api/kpis` direto. Quando
a UI passar a montar o slug na URL, para-se de montar o alias em `main.py` —
nenhuma outra linha muda.

## Adicionar um cliente novo

**Placeholder** (aparece no seletor com um card "Em desenvolvimento", sem
dashboard nenhum por trás — zero mudança de backend):
1. `clients/<slug>/assets/<arquivo>.png` — o logo. Fica junto de `data/` e
   `bi/`, não dentro do frontend; um plugin do Vite (`vite.config.ts`) serve
   esses arquivos em `/clients/<slug>/assets/<arquivo>` sem precisar copiar
   nada pra `public/`. **Só funciona no dev server** (`npm run dev`) — um
   `vite build` de produção ainda precisa copiar os arquivos usados pra
   `frontend/public/clients/` antes de buildar (ver dívida em
   `docs/arquitetura-multitenant.md`).
2. `frontend/src/clients/<slug>/index.ts` com manifesto mínimo (`rotas: []`,
   `status: "em_construcao"`, `logoUrl` apontando pro arquivo do passo 1).
3. Uma linha em `frontend/src/clients/index.ts` registrando o manifesto.

**Real** (dashboard funcionando):
1. `clients/<slug>/data/padrao/` — os CSVs do star schema.
2. `backend/app/clients/<slug>/__init__.py` — exporta `CLIENTE = Cliente(...)`.
   O registry acha sozinho; `main.py` não muda.
3. `frontend/src/clients/<slug>/pages/` — as páginas do dashboard.
4. No manifesto do passo 1: `status: "disponivel"` e `rotas` preenchidas.

Ver `docs/arquitetura-multitenant.md` para o que ainda falta para dois
clientes com dado **real** (não placeholder) rodarem no mesmo deploy.
