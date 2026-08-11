# Dashboard Web Lutiner — FastAPI + React

Dashboard corporativo que replica e expande o relatório Power BI
(`pbip/projeto_lutiner.pbip`), lendo os mesmos 19 CSVs do star schema em
`planilhas_padrao/` e disparando a automação do `gerar_resultado_matriz.bat`
(ETL → Excel → PDF) pela interface.

## Arquitetura

```
Navegador ── http://localhost:5173 (React/Vite, proxy /api)
                     │  Authorization: Bearer <JWT>
             http://localhost:8000 (FastAPI)
                     ├── auth: SQLite (usuarios.db) + bcrypt + JWT
                     │        rotas de dados exigem token; /usuarios exige admin
                     ├── pandas lê planilhas_padrao/*.csv (cache por mtime)
                     ├── camada semântica: 17 linhas da DRE + rateio da Verba
                     └── job em thread: etl_planilhas_padrao.py →
                         gerar_resultado_matriz.py → PDF (Excel COM,
                         fallback reportlab)
```

## Autenticação e perfis

Todo o dashboard fica atrás de login. No **primeiro** startup a API cria um
admin inicial (`admin` / `admin123`) — **troque a senha após o primeiro
acesso** (Usuários → editar). Os usuários ficam em `backend/usuarios.db`
(SQLite); as senhas são guardadas só como hash bcrypt e o login devolve um
token JWT (validade padrão de 8h).

| Perfil | Pode |
|---|---|
| **cliente** | apenas visualizar o dashboard |
| **gestor** | visualizar + comentar (comentários ainda não implementados) |
| **admin** | tudo do gestor + criar/editar/excluir usuários (menu Usuários) |

Regras de segurança embutidas: senha mínima de 8 caracteres; login
case-insensitive e único; usuário inativo não entra; não é possível excluir a
própria conta nem rebaixar/desativar/excluir o último admin ativo.

Variáveis de ambiente opcionais (backend): `LUTINER_JWT_SECRET` (senão é gerado
e salvo em `.jwt_secret`), `LUTINER_JWT_EXPIRA_HORAS`, `LUTINER_ADMIN_USUARIO`,
`LUTINER_ADMIN_SENHA`, `LUTINER_ADMIN_NOME`.

## Instalação e execução

Backend (Python 3.12; o venv já fica em `backend/.venv`):

```powershell
cd dashboard\backend
python -m venv .venv                      # só na primeira vez
.venv\Scripts\python -m pip install -r requirements.txt
.\run_backend.bat                         # sobe em http://localhost:8000
```

Frontend (Node 18+):

```powershell
cd dashboard\frontend
npm install                               # só na primeira vez
npm run dev                               # sobe em http://localhost:5173
```

Abra http://localhost:5173. Docs da API em http://localhost:8000/docs.

## Páginas

| Rota | Conteúdo |
|---|---|
| `/` Visão Executiva | 4 KPIs, cascata da DRE, resultado por equipe, evolução, Matriz × Filial |
| `/equipes` | Indicadores por equipe, composição de custos (L8–L10, L13–L14, L16), vendas × margem |
| `/custos` | Treemap por conta (fDespesa/fDespesaEquipe), centros de custo, detalhe |
| `/dre` | As 17 linhas por Matriz/Filial/Grupo ou por equipe; margem por departamento |
| `/relatorios` | Botão da automação com progresso, log e downloads Excel/PDF |
| `/usuarios` | Gestão de usuários (só admin): criar, editar, ativar/inativar, excluir |

Filtros globais (Ano, Mês, Unidade, Equipe) e modo claro/escuro no topo.
Rodapé da barra lateral mostra o usuário logado e o botão Sair.

## Validação

`backend/tests/` (21 testes) bate a camada semântica contra os valores
confirmados pelo cliente (abril/2026, Grupo): Vendas 24.986.500,36 ·
Margem 5.749.994,66 · Resultado antes IR e CSLL 160.299,02 — além das
invariantes Matriz + Filial == Grupo (17 linhas), waterfall fechando na L17 e
Σ verba rateada == Σ fVerba. Cobre também autenticação/RBAC (login, 401 sem
token, 403 de não-admin em /usuarios, CRUD e trava do último admin) com um
banco SQLite temporário isolado do real.

```powershell
cd dashboard\backend
.venv\Scripts\python -m pytest tests -q
```

## Notas importantes

- **Verba (linha 3) Matriz × Filial**: o dashboard usa o rateio por
  departamento do Power BI (medidas `Verba Matriz`/`Verba Filial`). O Excel
  gerado pela automação atribui 100% da verba à Matriz (alerta documentado no
  próprio `gerar_resultado_matriz.py`). O total do Grupo é idêntico nos dois;
  as aberturas Matriz/Filial das linhas 3, 5, 7, 11, 15 e 17 divergem entre
  dashboard e Excel por essa premissa.
- **PDF**: com Microsoft Excel instalado, o PDF sai por automação COM (3 abas
  de Resultado, fidelidade total). Sem Excel, um PDF próprio da DRE é gerado
  via reportlab (aviso registrado no log do job).
- **Durante a geração**, o ETL apaga e regrava os CSVs; a API continua
  servindo o snapshot anterior dos dados até a regeneração terminar.
- Células vazias nos CSVs valem 0 (mesma semântica do gerador).
