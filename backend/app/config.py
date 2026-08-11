"""Caminhos e constantes de negocio do dashboard Lutiner."""
import os
import secrets
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent      # code_data_app/backend
ROOT = BACKEND_DIR.parent                                 # code_data_app
APP_DIR = BACKEND_DIR / "app"

# Estado de runtime fora do codigo (banco e segredo do JWT).
VAR_DIR = BACKEND_DIR / "var"
VAR_DIR.mkdir(exist_ok=True)

# Multi-tenant: dados e artefatos vivem em clients/<slug>/, nunca no pacote.
CLIENTES_DIR = ROOT / "clients"
CLIENTE_ATIVO = os.environ.get("APP_CLIENTE", "lutiner")


def dir_cliente(slug: str = CLIENTE_ATIVO) -> Path:
    return CLIENTES_DIR / slug


DIR_PADRAO = dir_cliente() / "data" / "padrao"
DIR_GERADAS = dir_cliente() / "data" / "geradas"
_SCRIPTS_CLIENTE = APP_DIR / "clients" / CLIENTE_ATIVO / "scripts"
SCRIPT_ETL = _SCRIPTS_CLIENTE / "etl_planilhas_padrao.py"
SCRIPT_GERADOR = _SCRIPTS_CLIENTE / "gerar_resultado_matriz.py"

# ------------------------------------------------------------------ Autenticacao
# Banco de usuarios (SQLite, sem infra extra) e parametros do token JWT.
DB_USUARIOS = VAR_DIR / "app.db"
_ARQUIVO_SEGREDO = VAR_DIR / ".jwt_secret"

JWT_ALG = "HS256"
JWT_EXPIRA_HORAS = int(os.environ.get("LUTINER_JWT_EXPIRA_HORAS", "8"))
SENHA_MIN = 8  # politica minima de senha


def _carregar_segredo_jwt() -> str:
    """Segredo do JWT: variavel de ambiente ou arquivo persistido.

    Persistir evita invalidar todas as sessoes a cada restart do uvicorn.
    """
    do_ambiente = os.environ.get("LUTINER_JWT_SECRET")
    if do_ambiente:
        return do_ambiente
    if _ARQUIVO_SEGREDO.exists():
        return _ARQUIVO_SEGREDO.read_text(encoding="utf-8").strip()
    novo = secrets.token_hex(32)
    _ARQUIVO_SEGREDO.write_text(novo, encoding="utf-8")
    return novo


JWT_SECRET = _carregar_segredo_jwt()

# Admin inicial criado no primeiro startup (troque a senha depois de logar).
ADMIN_INICIAL_USUARIO = os.environ.get("LUTINER_ADMIN_USUARIO", "admin")
ADMIN_INICIAL_SENHA = os.environ.get("LUTINER_ADMIN_SENHA", "admin123")
ADMIN_INICIAL_NOME = os.environ.get("LUTINER_ADMIN_NOME", "Administrador")

# ------------------------------------------------------------------ Comentarios
COMENTARIO_TEXTO_MAX = 4000
COMENTARIO_PAGINA_PADRAO = 20      # itens por pagina da timeline
COMENTARIO_PAGINA_MAX = 100
COMENTARIO_MAX_POR_MINUTO = 30     # trava anti-duplo-clique, por usuario

# Janela em que o autor ainda pode editar (horas). 0/ausente = sem limite.
# Ata de reuniao costuma pedir 24h; depois disso, so arquivar.
_JANELA = int(os.environ.get("LUTINER_COMENTARIO_JANELA_EDICAO_HORAS", "0"))
COMENTARIO_JANELA_EDICAO_HORAS: int | None = _JANELA or None

# Mesmas premissas do gerar_resultado_matriz.py / medidas DAX do Power BI
MULT_ENCARGO_13 = 0.0833          # provisao 13o sobre a comissao (linha 6)
TAXA_PROVISAO_PERDAS = 0.0025     # 0,25% sobre Vendas (linha 12)

ID_MATRIZ = 1
ID_FILIAL = 2

# (numero, id, nome de negocio, tipo) — tipo "subtotal" = linha composta/realce
LINHAS_DRE: list[tuple[int, str, str, str]] = [
    (1, "vendas", "Vendas", "subtotal"),
    (2, "cmv_custo_medio", "CMV a Custo Médio", "valor"),
    (3, "verbas_receber", "Verbas a Receber", "valor"),
    (4, "impostos_vendas", "Impostos sobre Vendas", "valor"),
    (5, "cmv_verbas_impostos", "CMV com Verbas e Impostos", "subtotal"),
    (6, "remuneracao_vendedores", "Remunerações c/ Encargos Vendedores", "valor"),
    (7, "margem", "Margem", "subtotal"),
    (8, "remuneracao_gestao", "Remuneração Promotores e Gestão", "valor"),
    (9, "despesas_diretas", "Despesas Diretas das Equipes", "valor"),
    (10, "despesas_reembolsaveis", "Despesas Reembolsáveis", "valor"),
    (11, "resultado_equipes", "Resultado Direto das Equipes", "subtotal"),
    (12, "provisao_perdas", "Provisão de Perdas e Inadimplências", "valor"),
    (13, "logistica_interna", "Custo Logística Interna", "valor"),
    (14, "logistica_externa", "Custo Logística Externa", "valor"),
    (15, "resultado_operacao", "Resultado Direto da Operação", "subtotal"),
    (16, "rateio_comercial", "Rateio Comercial, Adm e Financeiro", "valor"),
    (17, "resultado_antes_ir", "Resultado antes IR e CSLL", "subtotal"),
]
