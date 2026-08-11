# Comentários contextuais no Dashboard Lutiner — arquitetura e plano de implementação

Documento de projeto. Base analisada: `dashboard/backend` (FastAPI + SQLite stdlib)
e `dashboard/frontend` (Vite + React 18 + TS + Tailwind + Recharts).

> **Status (10/08/2026): fases 1–3 implementadas e verificadas** — persistência,
> contexto/hash, API com RBAC e 36 testes novos (`pytest tests` → 49 passando).
> As seções 5 (UI) e 6 (caching no cliente) descrevem o que ainda falta construir.

Estado do terreno (verificado no código):

| Peça | Situação |
|------|----------|
| JWT HS256, bcrypt, segredo persistido | pronto (`app/auth/security.py`, `app/config.py`) |
| Papéis `admin` / `gestor` / `cliente` | pronto (`app/auth/models.py`) |
| `pode_comentar(papel)` — admin + gestor | **já existe**, marcado como "funcionalidade futura" |
| Rotas de dados exigindo login | pronto (`app/main.py:49-51`) |
| `AuthContext`, `Login`, `Usuarios`, token no `apiGet/apiPost/apiPut/apiDelete` | pronto |
| Filtro global `{ano, mes, unidade, equipes[]}` | pronto (`context/FiltersContext.tsx`, `app/data/filters.py`) |
| Slot `acoes` no `ChartCard` | pronto — ponto de ancoragem natural do badge |

Conclusão: o trabalho é **só** a camada de comentários. Nada de auth precisa ser reescrito.

---

## 1. Análise do projeto web e fluxo de integração

### 1.1 Identidade do visual (`visual_id`)

Convenção de ID estável, legível e versionável — nunca gerado em runtime. O
registro completo vive em `app/comments/contexto.py::VISUAIS`:

```
visao-executiva  kpi-vendas · kpi-margem · kpi-margem-pct · kpi-resultado-ir
                 grafico-waterfall-dre · grafico-resultado-equipe
                 grafico-serie-vendas · grafico-unidades
equipes          tabela-equipes · grafico-custos-equipe
                 grafico-vendas-margem-equipe
dre              tabela-dre · dre-linha-{1..17} · grafico-departamentos
custos           grafico-treemap-despesas-adm · tabela-despesas-conta-adm
                 grafico-centro-custo
                 grafico-treemap-despesas-equipe · tabela-despesas-conta-equipe
```

Na página Custos, a aba "fonte" (fDespesa × fDespesaEquipe) troca a origem dos
dados — por isso vira **dois visuais distintos** (`-adm` / `-equipe`) em vez de
uma dimensão de contexto: são números diferentes na mesma moldura.

`dre-linha-{n}` é validado por regex no backend (`^dre-linha-(?:[1-9]|1[0-7])$`),
evitando enumerar 17 IDs. Isso permite comentar **linha a linha** da DRE — que é
exatamente onde a discussão da reunião acontece.

### 1.2 Captura do estado dos filtros

O front **não** calcula hash e **não** monta o contexto. Ele envia o `visualId` mais
os mesmos query params que já manda para `/api/kpis`, `/api/dre/completa` etc.
(`useFilters().params`). O backend reduz e hasheia.

Motivo: uma segunda implementação do hash no TypeScript divergiria da versão Python
no primeiro ajuste de escopo, e comentários "sumiriam" silenciosamente. Uma fonte
de verdade só — `app/comments/contexto.py`.

### 1.3 Escopo de contexto por visual (a decisão mais importante)

Nem todo visual depende de todos os filtros. A série mensal de vendas ignora o mês;
o comparativo Matriz × Filial ignora a unidade selecionada. Se o contexto fosse
sempre o filtro inteiro, um comentário na série sumiria ao trocar de mês.

Três exceções foram confirmadas lendo `app/semantic/series.py` e os cabeçalhos
dos CSVs — não são suposições:

| Visual | Escopo | Por quê |
|---|---|---|
| `grafico-serie-vendas` | `unidade`, `equipes` | `series.vendas_mensal` monta a série histórica inteira: descarta ano **e** mês do filtro |
| `grafico-unidades` | `ano`, `mes`, `equipes` | `series.unidades_vendas_margem` zera o filtro de unidade — a unidade é o eixo |
| `grafico-*-adm`, `grafico-centro-custo` | `ano`, `mes`, `unidade` | `fDespesa.csv` não tem coluna `IdEquipe`; o filtro de equipe é no-op |

Todos os demais usam o escopo completo (`ano`, `mes`, `unidade`, `equipes`).

### 1.4 Canonicalização e hash

```python
def reduzir(visual_id: str, filtro: Filtro) -> dict:
    """Mantém só as dimensões que afetam este visual; omite as nulas."""
    escopo = ESCOPOS[_chave(visual_id)]
    ctx: dict = {}
    if "ano"     in escopo and filtro.ano      is not None: ctx["ano"] = filtro.ano
    if "mes"     in escopo and filtro.mes      is not None: ctx["mes"] = filtro.mes
    if "unidade" in escopo and filtro.unidade  is not None: ctx["unidade"] = filtro.unidade
    if "equipes" in escopo and filtro.equipes:              ctx["equipes"] = sorted(filtro.equipes)
    return ctx

def hash_contexto(visual_id: str, ctx: dict) -> str:
    payload = json.dumps({"v": visual_id, "c": ctx}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]
```

Regras: chaves ordenadas, separadores sem espaço, `equipes` sempre ordenada,
nulos omitidos (nunca `null`), `visual_id` dentro do payload (o mesmo filtro em
dois visuais gera hashes distintos). 16 hex = 64 bits, suficiente e legível em log.

### 1.5 Fluxo de requisição

```
Reunião: usuário troca o filtro (jul/2026 → Matriz)
  │
  ├─ FiltersContext.params muda
  │     ├─ useApi(/api/kpis, params)            ← dados, caminho crítico (inalterado)
  │     └─ useComentarios(pagina, params)       ← badges, caminho secundário
  │           └─ GET /api/comentarios/resumo?pagina=visao-executiva&ano=2026&mes=7&unidade=1
  │                 │  Depends(obter_usuario_atual) → 401 se sem token
  │                 │  Depends(get_filtro)          → Filtro(ano, mes, unidade, equipes)
  │                 │  para cada visual da página: reduzir() → hash_contexto()
  │                 │  SELECT ... WHERE contexto_hash IN (...) AND status='ativo'
  │                 └─ [{visualId, total, ultimoEm, ultimoAutor}]
  │
  └─ badges aparecem quando a resposta chega — gráficos nunca esperam por isso
```

Clique no badge → `GET /api/comentarios?visualId=...&<mesmos filtros>` (lazy, só ao abrir).

---

## 2. Controle de acesso e permissões (RBAC)

### 2.1 Backend — a única fronteira que importa

Nova dependency, espelhando `exigir_admin` (`app/auth/deps.py:35`):

```python
def exigir_comentarista(
    usuario: UsuarioPublico = Depends(obter_usuario_atual),
) -> UsuarioPublico:
    if not pode_comentar(usuario.papel):
        raise HTTPException(403, "Apenas gestores podem comentar.")
    return usuario
```

| Verbo | Dependency | Regra adicional |
|-------|-----------|-----------------|
| `GET` | `obter_usuario_atual` | qualquer papel autenticado |
| `POST` | `exigir_comentarista` | — |
| `PUT` | `exigir_comentarista` | `gestor` só edita o próprio; `admin` edita qualquer |
| `POST /arquivar` | `exigir_comentarista` | mesma regra de posse |
| `DELETE` | `exigir_admin` | hard delete, uso excepcional |

Posse (checagem na rota, depois de carregar o alvo):

```python
if comentario.autor_id != usuario.id and usuario.papel != Papel.admin:
    raise HTTPException(403, "Voce so pode editar os proprios comentarios.")
```

Três garantias que não podem faltar:

1. **O papel vem do banco, não do token.** `obter_usuario_atual` já recarrega o
   usuário por `sub` e checa `ativo` — um gestor rebaixado perde a escrita na
   requisição seguinte, sem esperar o token expirar (8 h).
2. **`autor_id` nunca vem do corpo da requisição** — sempre de `usuario.id`.
3. **Contexto nunca vem pronto do cliente** — `contexto_hash` é sempre recalculado
   no servidor a partir dos query params, senão um leitor curioso poderia forjar
   um hash e "plantar" comentário em outro contexto.

Política opcional (flag em `config.py`): `COMENTARIO_JANELA_EDICAO_HORAS = 24` —
depois disso nem o autor edita, só arquiva. Recomendado para ata de reunião.

### 2.2 Frontend — cosmético, nunca segurança

`usuario.podeComentar` já chega pronto do `/api/auth/login` e `/api/auth/me`
(`UsuarioPublico.com_permissoes()`), e já está tipado em `types/api.ts:11`.

- **Gestor/admin**: badge sempre visível; drawer com composer no rodapé;
  ações "Editar" / "Arquivar" nos próprios itens (admin vê em todos).
- **Cliente**: badge visível **apenas quando há comentários** (zero ruído numa
  tela que ele não pode alimentar); drawer abre em modo leitura; no lugar do
  composer, uma faixa discreta: *"Somente gestores podem comentar."*
- Nunca renderizar botão desabilitado sem explicação — ou some, ou explica.
- Um 403 vindo da API (ex.: papel mudou no meio da reunião) mostra toast
  *"Sua permissão mudou. Recarregue a página."* e recarrega o `/api/auth/me`.

---

## 3. Modelo de dados

Mesmo arquivo SQLite dos usuários (`backend/usuarios.db`) — obrigatório para a FK
em `usuarios(id)` funcionar. A conexão foi extraída para `app/db.py::conectar()`
(reusada por `auth/db.py` e `comments/db.py`), que aplica `foreign_keys = ON` e
`journal_mode = WAL`. A constante `config.DB_USUARIOS` foi mantida: os testes
reapontam justamente ela para um arquivo temporário, e renomeá-la quebraria o
isolamento da suíte.

```sql
CREATE TABLE IF NOT EXISTS comentarios (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    visual_id      TEXT    NOT NULL,           -- kpi-vendas, dre-linha-17, ...
    pagina         TEXT    NOT NULL,           -- visao-executiva, dre, custos, equipes
    contexto_hash  TEXT    NOT NULL,           -- sha256(visual+contexto canônico)[:16]
    contexto_json  TEXT    NOT NULL,           -- {"ano":2026,"mes":7,"unidade":1}
    -- desnormalizado: filtro barato p/ ata mensal e índice de período
    ano            INTEGER,
    mes            INTEGER,
    unidade        INTEGER,
    texto          TEXT    NOT NULL,           -- markdown leve, 1..4000
    status         TEXT    NOT NULL DEFAULT 'ativo',   -- ativo | arquivado
    thread_pai_id  INTEGER REFERENCES comentarios(id) ON DELETE CASCADE,
    -- autoria: id vivo + snapshot imutável (a ata não muda se o cargo mudar)
    autor_id       INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    autor_nome     TEXT    NOT NULL,
    autor_papel    TEXT    NOT NULL,
    autor_cargo    TEXT,
    criado_em      TEXT    NOT NULL,           -- ISO-8601 UTC
    editado_em     TEXT,
    editado_por_id INTEGER REFERENCES usuarios(id),
    versao         INTEGER NOT NULL DEFAULT 1  -- optimistic locking
);

CREATE INDEX IF NOT EXISTS ix_com_ctx    ON comentarios (contexto_hash, status, criado_em DESC);
CREATE INDEX IF NOT EXISTS ix_com_visual ON comentarios (pagina, visual_id, status);
CREATE INDEX IF NOT EXISTS ix_com_per    ON comentarios (ano, mes, status);
CREATE INDEX IF NOT EXISTS ix_com_autor  ON comentarios (autor_id);

CREATE TABLE IF NOT EXISTS comentarios_auditoria (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    comentario_id  INTEGER NOT NULL REFERENCES comentarios(id) ON DELETE CASCADE,
    acao           TEXT    NOT NULL,   -- criado | editado | arquivado | reativado | excluido
    texto_anterior TEXT,
    texto_novo     TEXT,
    ator_id        INTEGER NOT NULL,
    ator_nome      TEXT    NOT NULL,
    ator_papel     TEXT    NOT NULL,
    em             TEXT    NOT NULL,   -- ISO-8601 UTC
    ip             TEXT,
    user_agent     TEXT
);
CREATE INDEX IF NOT EXISTS ix_aud_com ON comentarios_auditoria (comentario_id, em DESC);
```

Decisões e o porquê:

- **`ON DELETE RESTRICT` no autor** — o `DELETE /usuarios/{uid}` existente
  passaria a falhar com `IntegrityError` para quem tem comentários. Ajuste
  necessário em `routes_auth.py`: capturar e responder 409 *"Este usuário possui
  comentários; desative-o em vez de excluir."* Ata de reunião não pode perder o autor.
- **Snapshot de nome/papel/cargo** — o histórico mostra quem era a pessoa
  *naquele momento*; renomear o usuário não reescreve a ata.
- **Arquivar, não deletar** — `status='arquivado'` some da timeline padrão mas
  permanece auditável.
- **`versao`** — o `PUT` exige a versão lida; divergiu, 409. Duas pessoas editando
  na mesma reunião não se sobrescrevem em silêncio.
- **Campos derivados desnormalizados** (`ano`/`mes`/`unidade`) — permitem
  `WHERE ano=? AND mes=?` para a ata mensal e para o PDF, sem `json_extract`.

Migração dos usuários (para o avatar/cargo pedidos no requisito):

```sql
ALTER TABLE usuarios ADD COLUMN cargo TEXT;        -- "Diretor Comercial"
ALTER TABLE usuarios ADD COLUMN avatar_url TEXT;   -- opcional; fallback = iniciais
```

`ALTER TABLE ADD COLUMN` é idempotente via checagem em `PRAGMA table_info(usuarios)`
— manter no `init_db()`, no mesmo estilo sem-ORM já adotado.

Ligar WAL no `_conectar()` (`PRAGMA journal_mode=WAL`): leitura concorrente durante
a reunião sem travar em escrita.

---

## 4. Especificação da API

Prefixo `/api`, router `routes_comentarios.py`, incluído em `main.py` **fora** da
lista `_protegido` (ele declara as próprias dependencies por verbo).

### `GET /api/comentarios/resumo`
Uma requisição por página → alimenta todos os badges.

```
?pagina=visao-executiva &ano=2026 &mes=7 &unidade=1 &equipe=3
200 → { "itens": [
          {"visualId":"kpi-vendas","total":3,"ultimoEm":"2026-08-10T18:22:05Z","ultimoAutor":"Ana Ribeiro"},
          {"visualId":"dre-linha-17","total":1,"ultimoEm":"...","ultimoAutor":"Marcos T."}
        ],
        "contextoHash": {"kpi-vendas":"9f2c...","dre-linha-17":"1ab8..."} }
ETag: "resumo-visao-executiva-9f2c-7-2026-08-10T18:22:05Z"
```
Visuais sem comentário são omitidos. Responde `304` com `If-None-Match`.

### `GET /api/comentarios`
```
?visualId=kpi-vendas &ano=2026 &mes=7 &unidade=1 &cursor= &limit=20 &incluirArquivados=false
200 → { "itens":[ Comentario... ], "proximoCursor":"MTcyMzMyNDgwMHwxNw==", "total":3 }
```
Ordenação `criado_em DESC, id DESC`; cursor = base64 de `criado_em|id` (keyset,
estável mesmo com inserções durante a paginação).

### `POST /api/comentarios` — 201 · `exigir_comentarista`
```jsonc
{ "visualId": "dre-linha-17", "pagina": "dre",
  "texto": "Queda vs. junho explicada pelo rateio comercial extraordinário.",
  "threadPaiId": null }
// filtros vão nos query params, como nos GETs — servidor deriva contexto_hash
```
Erros: `403` papel sem escrita · `422` texto vazio/>4000 ou `visualId` desconhecido.

### `PUT /api/comentarios/{id}` — `exigir_comentarista` + posse
```jsonc
{ "texto": "...", "versao": 1 }
```
`409` se `versao` divergir (*"Este comentário foi alterado por outra pessoa."*) ·
`403` se não for autor nem admin · `410` se fora da janela de edição (se ligada).

### `POST /api/comentarios/{id}/arquivar` · `POST /api/comentarios/{id}/reativar`
`exigir_comentarista` + posse. Alterna `status`, grava auditoria, devolve o item.

### `GET /api/comentarios/{id}/auditoria` — `exigir_admin`
Linha do tempo completa de alterações (inclui texto anterior).

### `GET /api/comentarios/periodo?ano=2026&mes=7` — autenticado
Todos os comentários ativos do período, agrupados por página/visual. Alimenta a ata
da reunião e o anexo do PDF gerado por `app/jobs/pdf_export.py`.

### `DELETE /api/comentarios/{id}` — `exigir_admin`
Hard delete + registro `excluido` na auditoria. Não exposto na UI padrão.

Forma do recurso devolvido:

```jsonc
{ "id": 42, "visualId": "dre-linha-17", "pagina": "dre",
  "contextoHash": "1ab8c9d0e1f2a3b4",
  "contexto": {"ano":2026,"mes":7,"unidade":1},
  "contextoRotulo": "Julho/2026 · Matriz",     // legível, montado no servidor
  "texto": "...", "status": "ativo",
  "autor": {"id":3,"nome":"Ana Ribeiro","papel":"gestor","cargo":"Diretora Comercial","iniciais":"AR"},
  "criadoEm": "2026-08-10T18:22:05Z", "editadoEm": null, "versao": 1,
  "podeEditar": true                            // calculado p/ o usuário da requisição
}
```

`podeEditar` vindo do servidor evita replicar a regra de posse no front.

---

## 5. Interface e histórico

### 5.1 Sinalização no card

Componente `<CommentBadge visualId="kpi-vendas" />`, ancorado assim:

- **`ChartCard`** — direto no slot `acoes` que já existe (`ChartCard.tsx:36`).
  Zero mudança estrutural.
- **`KpiCard`** — nova prop opcional `visualId`; badge no canto superior direito,
  ao lado do `Icone`.
- **`DreTable`** — coluna estreita à esquerda do `#`; badge por linha
  (`dre-linha-{num}`), visível no hover da `<tr>` quando vazio.

Estados visuais:

| Situação | Aparência |
|---|---|
| Sem comentários, gestor | ícone `MessageSquarePlus` fantasma, `opacity-0 group-hover:opacity-100` |
| Sem comentários, leitor | nada |
| Com comentários | pílula `MessageSquare` + contagem, `bg-primary/10 text-primary` |
| Novo desde o último acesso | ponto `bg-gold` com `animate-ping` sobre a pílula |

`aria-label="3 comentários neste visual"`, `title` com autor e data do último.
O ponto pulsante usa `animate-ping` só por ~4 s (classe removida por timeout) —
numa reunião projetada, animação infinita atrapalha.

### 5.2 Drawer da linha do tempo

Drawer lateral direito, 420 px, `role="dialog"` + `aria-modal`, Esc fecha, foco
inicial no composer (gestor) ou no primeiro item (leitor). Drawer, não modal: o
executivo continua vendo o gráfico enquanto lê o histórico.

```
┌──────────────────────────────────────────────┐
│ Resultado antes IR e CSLL            ✕       │
│ Julho/2026 · Matriz · Todas as equipes       │  ← contextoRotulo
├──────────────────────────────────────────────┤
│  ┃  (AR)  Ana Ribeiro · Diretora Comercial   │
│  ┃        10/08/2026 15:22 · há 2 dias       │
│  ┃  Queda vs. junho explicada pelo rateio     │
│  ┃  comercial extraordinário.                 │
│  ┃                        Editar  Arquivar   │  ← só autor/admin
│  ┃                                            │
│  ┃  (MT)  Marcos T. · Controller  (editado)  │
│  ┃        08/08/2026 09:10 · há 4 dias       │
│  ┃  Confirmado com o financeiro.              │
│  │                                            │
│  ▾ Mostrar 2 arquivados                       │
│  ⟳ Carregar mais                              │
├──────────────────────────────────────────────┤
│ ┌──────────────────────────────────────────┐ │
│ │ Escreva um comentário…                   │ │  gestor/admin
│ └──────────────────────────────────────────┘ │
│ Ctrl+Enter para enviar          [ Comentar ] │
└──────────────────────────────────────────────┘
     ── ou, para leitor ──
│ 🔒 Somente gestores podem comentar.          │
```

Detalhes que sustentam a reunião:

- **Cabeçalho carrega o contexto** — quem abre a ata precisa saber a que recorte
  o comentário se refere, sem inferir da tela.
- **Data dupla**: relativa em destaque ("há 2 dias"), absoluta em `title` e abaixo.
  Fuso: armazenar UTC, exibir em `America/Sao_Paulo` via `Intl.DateTimeFormat`.
- **Avatar**: `avatar_url` quando existir; senão iniciais sobre cor derivada
  determinísticamente do `autor_id` (hash → índice na paleta do tema).
- **Chip do papel** ao lado do cargo, para distinguir gestor de admin.
- **Edição in-place** com o mesmo `Textarea`; botões Salvar/Cancelar; marca
  "(editado)" após o `PUT`.
- **Arquivados** colapsados atrás de um disclosure, texto esmaecido — presentes
  para auditoria, ausentes do fluxo de leitura.
- **Optimistic UI**: o comentário aparece imediatamente com opacidade reduzida;
  o `POST` confirma (substitui pelo item do servidor) ou reverte com toast.

### 5.3 Componentes novos

```
frontend/src/components/comments/
  CommentBadge.tsx       # pílula + contagem, abre o drawer
  CommentDrawer.tsx      # shell, cabeçalho de contexto, foco/Esc
  CommentTimeline.tsx    # lista, agrupamento por dia, "carregar mais"
  CommentItem.tsx        # avatar, autor, datas, ações, modo edição
  CommentComposer.tsx    # textarea + Ctrl+Enter + contador 4000
frontend/src/components/ui/
  sheet.tsx  textarea.tsx  avatar.tsx     # seguindo o padrão dos ui/ atuais
frontend/src/context/CommentsContext.tsx  # resumo da página + cache + invalidação
frontend/src/hooks/useComentarios.ts      # timeline paginada de um visual
```

---

## 6. Performance e caching

**O caminho crítico é intocável.** Os `useApi` dos gráficos continuam exatamente
como estão. O resumo de comentários é uma requisição independente, disparada em
`useEffect` próprio; enquanto não responde, os badges simplesmente não existem —
nenhum `Suspense`, nenhum skeleton bloqueante, nenhum layout shift (o badge ocupa
espaço reservado de 24 px no header do card).

1. **Uma requisição por página, não uma por visual.** `/resumo` devolve a contagem
   de todos os visuais da rota de uma vez: 12 badges = 1 request, não 12.
2. **Timeline sob demanda.** O texto dos comentários só é buscado ao abrir o
   drawer. O carregamento inicial da página nunca carrega corpo de comentário.
3. **Paginação por keyset**, 20 itens, cursor `base64(criado_em|id)` — sem `OFFSET`,
   estável sob inserção concorrente.
4. **Cache no cliente**: `Map<"pagina|hashDoFiltro", Resumo>` no `CommentsContext`,
   TTL de 60 s. Voltar para uma página já visitada no mesmo mês é instantâneo.
   Invalidação otimista: `POST`/`PUT`/arquivar atualizam a entrada em memória
   antes mesmo do refetch.
5. **ETag + `If-None-Match`** no `/resumo`: em reunião, o filtro vai e volta entre
   os mesmos recortes; `304` sem corpo custa quase nada.
6. **Abort ao trocar filtro** — o `AbortController` do `useApi` já é o padrão da
   casa; o hook de comentários replica.
7. **Prefetch oportunista** (opcional, ligar se o volume permanecer baixo): ao
   carregar `/filters`, buscar `/api/comentarios/periodo?ano&mes` com contagens
   apenas — payload de poucos KB que preenche os badges de **todas** as páginas
   antecipadamente. Desligar se passar de ~500 comentários/mês.
8. **Banco**: índice `ix_com_ctx` cobre a consulta do resumo (`contexto_hash IN (...)
   AND status='ativo'`); WAL para leitura concorrente; conexão por operação, como
   já faz `auth/db.py`.
9. **Atualização durante a reunião**: enquanto o drawer estiver aberto, `poll` de
   30 s no `/resumo` (visível apenas se `document.visibilityState === "visible"`).
   SSE só se a demanda por tempo real aparecer — não vale a complexidade agora.
10. **Limite de escrita**: 30 `POST`/min por usuário, contador em memória no
    backend. Protege contra duplo clique e loop acidental.

---

## Faseamento

| Fase | Entrega | Arquivos |
|------|---------|----------|
| 1 ✅ | Persistência + contexto | `app/db.py`, `app/comments/{contexto,models,db}.py` |
| 2 ✅ | API + RBAC | `app/api/routes_comentarios.py`, `exigir_comentarista` em `auth/deps.py`, registro em `main.py`, 409 no delete de usuário com comentários |
| 3 ✅ | Testes backend | `tests/test_comentarios.py` (36 testes) + fixtures `client_gestor`/`client_gestor2`/`client_cliente` |
| 4 | Base do front | `CommentsContext`, `useComentarios`, `ui/{sheet,textarea,avatar}` |
| 5 | UI | `CommentBadge` no `ChartCard`/`KpiCard`/`DreTable`, `CommentDrawer` + timeline + composer |
| 6 | Extras | `cargo`/`avatarUrl` na tela de Usuários (o backend já aceita); anexo de comentários no PDF (`jobs/pdf_export.py`) |

Nota operacional: o uvicorn sobe **sem** `--reload` (`run_backend.bat`) — as rotas
novas só aparecem no navegador depois de reiniciar o backend.
