<#
.SYNOPSIS
    Migra o dashboard BI de `pipeline-bi-v2` para a estrutura multi-tenant
    `code_data_app`, com copia seletiva e limpa.

.DESCRIPTION
    A ORIGEM E TRATADA COMO SOMENTE LEITURA. O script nunca escreve, move ou
    apaga nada nela: usa robocopy sem /MOV|/MIR e Copy-Item de leitura.

    O que ele faz:
      1. valida origem/destino (e recusa destino aninhado na origem);
      2. cria a arvore multi-tenant;
      3. copia so o que interessa, excluindo dependencias, builds e caches;
      4. recoloca cada arquivo no seu novo lugar (core x cliente);
      5. reescreve os imports afetados pela mudanca de pastas;
      6. corrige o bloco de caminhos do config.py para a nova raiz;
      7. gera .env, .env.example e .gitignore.

    Os arquivos de estado (.jwt_secret, usuarios.db) SAO copiados de proposito:
    sem eles o app sobe sem usuarios e invalidando todas as sessoes.

.PARAMETER DryRun
    Simula: robocopy roda com /L e nenhuma escrita acontece no destino.

.PARAMETER Force
    Permite prosseguir com destino nao vazio (sobrescreve arquivo a arquivo).

.EXAMPLE
    .\migrar_para_code_data_app.ps1 -DryRun
    .\migrar_para_code_data_app.ps1
#>
[CmdletBinding()]
param(
    [string]$Origem  = "C:\Users\DATAPBI\Documents\Code Consultoria\power bi mcp\pipeline-bi-v2",
    [string]$Destino = "C:\Users\DATAPBI\Documents\Code Consultoria\code_data_app",
    [string]$Cliente = "lutiner",
    [switch]$DryRun,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProgressPreference    = "SilentlyContinue"

# ============================================================== 0. Validacoes
function Resolver([string]$p) { [System.IO.Path]::GetFullPath($p).TrimEnd('\') }

$Origem  = Resolver $Origem
$Destino = Resolver $Destino

if (-not (Test-Path -LiteralPath $Origem)) { throw "Origem nao encontrada: $Origem" }

# aninhamento em qualquer direcao levaria a copia recursiva infinita
if ($Destino.StartsWith("$Origem\", 'OrdinalIgnoreCase')) { throw "O destino esta dentro da origem." }
if ($Origem.StartsWith("$Destino\", 'OrdinalIgnoreCase')) { throw "A origem esta dentro do destino." }
if ($Origem -eq $Destino) { throw "Origem e destino sao a mesma pasta." }

if ((Test-Path -LiteralPath $Destino) -and
    (Get-ChildItem -LiteralPath $Destino -Force | Measure-Object).Count -gt 0 -and
    -not $Force) {
    throw "Destino nao esta vazio: $Destino  (use -Force para prosseguir)"
}

Write-Host ""
Write-Host "  Origem  (somente leitura) : $Origem"   -ForegroundColor DarkGray
Write-Host "  Destino                   : $Destino"  -ForegroundColor DarkGray
Write-Host "  Cliente inicial           : $Cliente"  -ForegroundColor DarkGray
if ($DryRun) { Write-Host "  MODO SIMULACAO (-DryRun): nada sera escrito" -ForegroundColor Yellow }
Write-Host ""

# =========================================================== 1. Regras de limpeza
$DirsExcluidos = @(
    "node_modules", ".venv", "venv", "env",          # dependencias
    "dist", "build", ".next", "out",                 # builds
    ".cache", ".turbo", ".parcel-cache", "coverage", # caches de build/teste
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".git", ".svn", ".idea", ".vscode",
    ".pbi",                                          # cache local do Power BI (cache.abf)
    ".tmp.drivedownload", ".tmp.driveupload"         # temporarios do Google Drive
)

$ArquivosExcluidos = @(
    "*.log", "npm-debug.log*", "yarn-error.log*", "pnpm-debug.log*",
    "*.pyc", "*.pyo", "*.pyd",
    "*.abf",                       # cache do modelo semantico
    "localSettings.json",          # config de maquina do Power BI Desktop
    "*.tsbuildinfo",
    "Thumbs.db", "desktop.ini", ".DS_Store",
    '~$*',                         # arquivos temporarios do Excel
    "settings.local.json"          # permissoes locais de ferramentas
)

# =============================================================== 2. Utilidades
$script:Copiados = 0

function Novo-Diretorio([string]$caminho) {
    if ($DryRun) { return }
    if (-not (Test-Path -LiteralPath $caminho)) {
        New-Item -ItemType Directory -Path $caminho -Force | Out-Null
    }
}

function Copiar-Arvore([string]$de, [string]$para) {
    if (-not (Test-Path -LiteralPath $de)) {
        Write-Host "    (ausente, ignorado) $de" -ForegroundColor DarkYellow
        return
    }
    Novo-Diretorio $para
    $argumentos = @($de, $para, "/E", "/R:1", "/W:1", "/NP", "/NFL", "/NDL", "/NJH", "/NJS")
    if ($DryRun) { $argumentos += "/L" }
    $argumentos += "/XD"; $argumentos += $DirsExcluidos
    $argumentos += "/XF"; $argumentos += $ArquivosExcluidos

    & robocopy @argumentos | Out-Null
    # robocopy: 0-7 = sucesso (8+ = falha real)
    if ($LASTEXITCODE -ge 8) { throw "robocopy falhou ($LASTEXITCODE): $de -> $para" }
    $global:LASTEXITCODE = 0
    Write-Host "    $de" -ForegroundColor DarkGray
}

function Copiar-Arquivo([string]$de, [string]$para) {
    if (-not (Test-Path -LiteralPath $de -PathType Leaf)) {
        Write-Host "    (ausente, ignorado) $de" -ForegroundColor DarkYellow
        return
    }
    Novo-Diretorio (Split-Path -Parent $para)
    if (-not $DryRun) { Copy-Item -LiteralPath $de -Destination $para -Force }
    $script:Copiados++
}

function Copiar-Padrao([string]$pastaDe, [string]$padrao, [string]$pastaPara) {
    if (-not (Test-Path -LiteralPath $pastaDe)) { return }
    Get-ChildItem -LiteralPath $pastaDe -Filter $padrao -File -Force |
        ForEach-Object { Copiar-Arquivo $_.FullName (Join-Path $pastaPara $_.Name) }
}

$O = { param($r) Join-Path $Origem  $r }
$D = { param($r) Join-Path $Destino $r }

# ========================================================= 3. Arvore do destino
Write-Host "[1/6] Criando a arvore multi-tenant..." -ForegroundColor Cyan
@(
    "backend\app\core\auth", "backend\app\core\comments", "backend\app\core\data",
    "backend\app\core\api",
    "backend\app\clients\$Cliente\api", "backend\app\clients\$Cliente\semantic",
    "backend\app\clients\$Cliente\scripts", "backend\app\clients\$Cliente\jobs",
    "backend\tests", "backend\var",
    "frontend\src\auth\pages",
    "frontend\src\core\components\ui", "frontend\src\core\components\charts",
    "frontend\src\core\components\comments", "frontend\src\core\components\layout",
    "frontend\src\core\components\kpi",
    "frontend\src\core\context", "frontend\src\core\hooks", "frontend\src\core\lib",
    "frontend\src\core\types", "frontend\src\styles",
    "frontend\src\clients\$Cliente\pages", "frontend\src\clients\$Cliente\components",
    "clients\$Cliente\data", "clients\$Cliente\bi",
    "docs", "scripts", "pipeline"
) | ForEach-Object { Novo-Diretorio (& $D $_) }

# ============================================================== 4. Backend
Write-Host "[2/6] Copiando o backend (core x cliente)..." -ForegroundColor Cyan

$bkOrigem = & $O "dashboard\backend"

# 4.1 plataforma (agnostica de cliente)
Copiar-Arvore (Join-Path $bkOrigem "app\auth")     (& $D "backend\app\core\auth")
Copiar-Arvore (Join-Path $bkOrigem "app\comments") (& $D "backend\app\core\comments")
Copiar-Arvore (Join-Path $bkOrigem "app\data")     (& $D "backend\app\core\data")

# 4.2 modulo do cliente: a semantica E os jobs sao do negocio dele
Copiar-Arvore (Join-Path $bkOrigem "app\semantic") (& $D "backend\app\clients\$Cliente\semantic")
Copiar-Arvore (Join-Path $bkOrigem "app\jobs")     (& $D "backend\app\clients\$Cliente\jobs")

# 4.3 rotas: auth/comentarios sao da plataforma; o resto e do cliente
@("__init__.py", "deps.py", "routes_auth.py", "routes_comentarios.py") | ForEach-Object {
    Copiar-Arquivo (Join-Path $bkOrigem "app\api\$_") (& $D "backend\app\core\api\$_")
}
@("routes_dre.py", "routes_series.py", "routes_despesas.py", "routes_meta.py", "routes_jobs.py") |
    ForEach-Object {
        Copiar-Arquivo (Join-Path $bkOrigem "app\api\$_") (& $D "backend\app\clients\$Cliente\api\$_")
    }

# 4.4 raiz do pacote + testes + manifesto de dependencias
@("__init__.py", "main.py", "config.py", "db.py") | ForEach-Object {
    Copiar-Arquivo (Join-Path $bkOrigem "app\$_") (& $D "backend\app\$_")
}
Copiar-Arvore  (Join-Path $bkOrigem "tests")            (& $D "backend\tests")
Copiar-Arquivo (Join-Path $bkOrigem "requirements.txt") (& $D "backend\requirements.txt")
Copiar-Arquivo (Join-Path $bkOrigem "run_backend.bat")  (& $D "backend\run_backend.bat")

# 4.5 ESTADO: sem isto o app sobe sem usuarios e derruba todas as sessoes
Copiar-Arquivo (Join-Path $bkOrigem ".jwt_secret")  (& $D "backend\var\.jwt_secret")
Copiar-Arquivo (Join-Path $bkOrigem "usuarios.db")  (& $D "backend\var\app.db")

# 4.6 scripts de ETL do cliente
@("etl_planilhas_padrao.py", "gerar_resultado_matriz.py", "inventario.py", "extrai_formulas.py") |
    ForEach-Object {
        Copiar-Arquivo (& $O "artefatos\scripts\$_") (& $D "backend\app\clients\$Cliente\scripts\$_")
    }

# pacotes Python precisam de __init__.py em cada nivel novo
if (-not $DryRun) {
    @(
        "backend\app\core", "backend\app\core\api", "backend\app\clients",
        "backend\app\clients\$Cliente", "backend\app\clients\$Cliente\api",
        "backend\app\clients\$Cliente\scripts", "backend\app\clients\$Cliente\jobs"
    ) | ForEach-Object {
        $ini = Join-Path (& $D $_) "__init__.py"
        if (-not (Test-Path -LiteralPath $ini)) { New-Item -ItemType File -Path $ini | Out-Null }
    }
}

# ============================================================== 5. Frontend
Write-Host "[3/6] Copiando o frontend (auth x core x cliente)..." -ForegroundColor Cyan

$feOrigem = & $O "dashboard\frontend"
$feSrc    = Join-Path $feOrigem "src"

# 5.1 configuracao do projeto
@("package.json", "package-lock.json", "index.html", "vite.config.ts", "tsconfig.json",
  "tailwind.config.ts", "postcss.config.js", "PRODUCT.md") | ForEach-Object {
    Copiar-Arquivo (Join-Path $feOrigem $_) (& $D "frontend\$_")
}

# 5.2 LOGIN GLOBAL — fora de qualquer cliente
Copiar-Arquivo (Join-Path $feSrc "context\AuthContext.tsx") (& $D "frontend\src\auth\AuthContext.tsx")
Copiar-Arquivo (Join-Path $feSrc "pages\Login.tsx")         (& $D "frontend\src\auth\pages\Login.tsx")
Copiar-Arquivo (Join-Path $feSrc "pages\Usuarios.tsx")      (& $D "frontend\src\auth\pages\Usuarios.tsx")

# 5.3 plataforma reusavel
@("ui", "comments", "layout", "kpi") | ForEach-Object {
    Copiar-Arvore (Join-Path $feSrc "components\$_") (& $D "frontend\src\core\components\$_")
}
# do charts/, so as molduras genericas ficam no core
@("ChartCard.tsx", "ChartTooltip.tsx") | ForEach-Object {
    Copiar-Arquivo (Join-Path $feSrc "components\charts\$_") (& $D "frontend\src\core\components\charts\$_")
}
@("FiltersContext.tsx", "ThemeContext.tsx", "CommentsContext.tsx") | ForEach-Object {
    Copiar-Arquivo (Join-Path $feSrc "context\$_") (& $D "frontend\src\core\context\$_")
}
@("hooks", "lib", "types", "styles") | ForEach-Object {
    # cuidado: PowerShell nao diferencia maiusculas — nomear isto de $destino
    # sobrescreveria o parametro $Destino do script
    $alvoRelativo = if ($_ -eq "styles") { "frontend\src\styles" } else { "frontend\src\core\$_" }
    Copiar-Arvore (Join-Path $feSrc $_) (& $D $alvoRelativo)
}
Copiar-Arquivo (Join-Path $feSrc "main.tsx") (& $D "frontend\src\main.tsx")
Copiar-Arquivo (Join-Path $feSrc "App.tsx")  (& $D "frontend\src\App.tsx")

# 5.4 modulo do cliente: paginas e visuais presos ao negocio dele
@("VisaoExecutiva.tsx", "ResultadoEquipe.tsx", "Custos.tsx", "DreCompleta.tsx", "Relatorios.tsx") |
    ForEach-Object {
        Copiar-Arquivo (Join-Path $feSrc "pages\$_") (& $D "frontend\src\clients\$Cliente\pages\$_")
    }
@("dre", "relatorios") | ForEach-Object {
    Copiar-Arvore (Join-Path $feSrc "components\$_") (& $D "frontend\src\clients\$Cliente\components\$_")
}
# graficos concretos: presos as formas de dado do cliente
Copiar-Padrao (Join-Path $feSrc "components\charts") "*.tsx" (& $D "frontend\src\clients\$Cliente\components\charts")
@("ChartCard.tsx", "ChartTooltip.tsx") | ForEach-Object {
    $duplicado = & $D "frontend\src\clients\$Cliente\components\charts\$_"
    if (-not $DryRun -and (Test-Path -LiteralPath $duplicado)) { Remove-Item -LiteralPath $duplicado }
}

# =================================================== 6. Dados e artefatos do cliente
Write-Host "[4/6] Copiando dados e artefatos de BI do cliente..." -ForegroundColor Cyan

Copiar-Arvore (& $O "planilhas_origem")  (& $D "clients\$Cliente\data\origem")
Copiar-Arvore (& $O "planilhas_padrao")  (& $D "clients\$Cliente\data\padrao")
Copiar-Arvore (& $O "planilhas_curadas") (& $D "clients\$Cliente\data\curadas")
Copiar-Arvore (& $O "planilhas_geradas") (& $D "clients\$Cliente\data\geradas")
Copiar-Arvore (& $O "pbip")              (& $D "clients\$Cliente\bi\pbip")
Copiar-Arvore (& $O "artefatos")         (& $D "clients\$Cliente\bi\artefatos")

# metodologia do pipeline (agentes/skills) — global, nao pertence a um cliente
Copiar-Arvore  (& $O ".claude")   (& $D "pipeline\.claude")
Copiar-Arquivo (& $O "CLAUDE.md") (& $D "pipeline\CLAUDE.md")

# documentacao
Copiar-Arquivo (& $O "dashboard\PLANO_COMENTARIOS.md") (& $D "docs\comentarios.md")
Copiar-Arquivo (& $O "dashboard\README.md")            (& $D "docs\dashboard-original.md")

# o proprio script vai junto, para a migracao ser reproduzivel
Copiar-Arquivo $PSCommandPath (& $D "scripts\migrar_para_code_data_app.ps1")

# ==================================================== 7. Reescrita de imports
Write-Host "[5/6] Reescrevendo imports afetados pela nova arvore..." -ForegroundColor Cyan

# ordem importa: o mais especifico primeiro
$MapaPython = [ordered]@{
    "from app.auth"      = "from app.core.auth"
    "from app.comments"  = "from app.core.comments"
    "from app.data"      = "from app.core.data"
    "from app.jobs"      = "from app.clients.$Cliente.jobs"
    "from app.api.deps"  = "from app.core.api.deps"
    "from app.api"       = "from app.core.api"
    "from app.semantic"  = "from app.clients.$Cliente.semantic"
    "import app.semantic" = "import app.clients.$Cliente.semantic"
}

$MapaTypeScript = [ordered]@{
    '@/components/charts/ChartCard'    = '@/core/components/charts/ChartCard'
    '@/components/charts/ChartTooltip' = '@/core/components/charts/ChartTooltip'
    '@/components/charts/'             = "@/clients/$Cliente/components/charts/"
    '@/components/dre/'                = "@/clients/$Cliente/components/dre/"
    '@/components/relatorios/'         = "@/clients/$Cliente/components/relatorios/"
    '@/components/'                    = '@/core/components/'
    '@/context/AuthContext'            = '@/auth/AuthContext'
    '@/context/'                       = '@/core/context/'
    '@/hooks/'                         = '@/core/hooks/'
    '@/lib/'                           = '@/core/lib/'
    '@/types/'                         = '@/core/types/'
    '@/pages/Login'                    = '@/auth/pages/Login'
    '@/pages/Usuarios'                 = '@/auth/pages/Usuarios'
    '@/pages/'                         = "@/clients/$Cliente/pages/"
    './context/AuthContext'            = './auth/AuthContext'
    './context/'                       = './core/context/'
    # os graficos concretos ficavam na mesma pasta das molduras genericas;
    # as molduras foram para o core, entao o caminho relativo quebra
    './ChartTooltip'                   = '@/core/components/charts/ChartTooltip'
    './ChartCard'                      = '@/core/components/charts/ChartCard'
}

function Reescrever([string]$raiz, [string]$filtro, $mapa) {
    if ($DryRun -or -not (Test-Path -LiteralPath $raiz)) { return 0 }
    $tocados = 0
    Get-ChildItem -LiteralPath $raiz -Filter $filtro -Recurse -File | ForEach-Object {
        $texto = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8
        # arquivo vazio (os __init__.py) devolve $null em -Raw
        if ([string]::IsNullOrEmpty($texto)) { return }
        $novo = $texto
        foreach ($par in $mapa.GetEnumerator()) {
            $novo = $novo.Replace($par.Key, $par.Value)
        }
        if ($novo -ne $texto) {
            [System.IO.File]::WriteAllText($_.FullName, $novo, (New-Object System.Text.UTF8Encoding $false))
            $tocados++
        }
    }
    return $tocados
}

$py = Reescrever (& $D "backend") "*.py"  $MapaPython
$ts = (Reescrever (& $D "frontend\src") "*.tsx" $MapaTypeScript) +
      (Reescrever (& $D "frontend\src") "*.ts"  $MapaTypeScript)
Write-Host "    $py arquivo(s) .py e $ts arquivo(s) .ts/.tsx reescritos" -ForegroundColor DarkGray

# 7.1 config.py: o bloco de caminhos aponta para a arvore antiga
$configNovo = & $D "backend\app\config.py"
if (-not $DryRun -and (Test-Path -LiteralPath $configNovo)) {
    $texto = Get-Content -LiteralPath $configNovo -Raw -Encoding UTF8

    $blocoAntigo = @'
BACKEND_DIR = Path(__file__).resolve().parent.parent      # dashboard/backend
ROOT = BACKEND_DIR.parent.parent                          # pipeline-bi-v2
DIR_PADRAO = ROOT / "planilhas_padrao"
DIR_GERADAS = ROOT / "planilhas_geradas"
SCRIPT_ETL = ROOT / "artefatos" / "scripts" / "etl_planilhas_padrao.py"
SCRIPT_GERADOR = ROOT / "artefatos" / "scripts" / "gerar_resultado_matriz.py"
'@

    $blocoNovo = @"
BACKEND_DIR = Path(__file__).resolve().parent.parent      # code_data_app/backend
ROOT = BACKEND_DIR.parent                                 # code_data_app
APP_DIR = BACKEND_DIR / "app"

# Estado de runtime fora do codigo (banco e segredo do JWT).
VAR_DIR = BACKEND_DIR / "var"
VAR_DIR.mkdir(exist_ok=True)

# Multi-tenant: dados e artefatos vivem em clients/<slug>/, nunca no pacote.
CLIENTES_DIR = ROOT / "clients"
CLIENTE_ATIVO = os.environ.get("APP_CLIENTE", "$Cliente")


def dir_cliente(slug: str = CLIENTE_ATIVO) -> Path:
    return CLIENTES_DIR / slug


DIR_PADRAO = dir_cliente() / "data" / "padrao"
DIR_GERADAS = dir_cliente() / "data" / "geradas"
_SCRIPTS_CLIENTE = APP_DIR / "clients" / CLIENTE_ATIVO / "scripts"
SCRIPT_ETL = _SCRIPTS_CLIENTE / "etl_planilhas_padrao.py"
SCRIPT_GERADOR = _SCRIPTS_CLIENTE / "gerar_resultado_matriz.py"
"@

    if ($texto.Contains($blocoAntigo)) {
        $texto = $texto.Replace($blocoAntigo, $blocoNovo)
    } else {
        Write-Host "    AVISO: bloco de caminhos do config.py mudou — ajuste manual necessario" -ForegroundColor Yellow
    }

    # estado de runtime passa a viver em backend/var/
    $texto = $texto.Replace('DB_USUARIOS = BACKEND_DIR / "usuarios.db"', 'DB_USUARIOS = VAR_DIR / "app.db"')
    $texto = $texto.Replace('_ARQUIVO_SEGREDO = BACKEND_DIR / ".jwt_secret"', '_ARQUIVO_SEGREDO = VAR_DIR / ".jwt_secret"')

    [System.IO.File]::WriteAllText($configNovo, $texto, (New-Object System.Text.UTF8Encoding $false))
}

# ======================================================= 8. Arquivos de ambiente
Write-Host "[6/6] Gerando .env, .env.example e .gitignore..." -ForegroundColor Cyan

function Escrever-Texto([string]$caminho, [string]$conteudo) {
    if ($DryRun) { return }
    Novo-Diretorio (Split-Path -Parent $caminho)
    [System.IO.File]::WriteAllText($caminho, $conteudo, (New-Object System.Text.UTF8Encoding $false))
}

$envBackend = @"
# Backend — code_data_app
# O segredo real continua em backend/var/.jwt_secret (copiado da origem).
# Definir LUTINER_JWT_SECRET aqui sobrepoe o arquivo.
APP_CLIENTE=$Cliente
LUTINER_JWT_EXPIRA_HORAS=8
LUTINER_ADMIN_USUARIO=admin
LUTINER_ADMIN_NOME=Administrador
# Trocada no primeiro login; so vale na primeira subida com banco vazio.
LUTINER_ADMIN_SENHA=admin123
# 0 = sem limite de tempo para editar comentario
LUTINER_COMENTARIO_JANELA_EDICAO_HORAS=0
"@

$envFrontend = @"
# Frontend — code_data_app (Vite expoe apenas variaveis VITE_*)
VITE_API_BASE=/api
VITE_CLIENTE_PADRAO=$Cliente
"@

Escrever-Texto (& $D "backend\.env")           $envBackend
Escrever-Texto (& $D "backend\.env.example")   $envBackend
Escrever-Texto (& $D "frontend\.env")          $envFrontend
Escrever-Texto (& $D "frontend\.env.example")  $envFrontend

$gitignore = @"
# dependencias
node_modules/
.venv/

# builds e caches
dist/
build/
.cache/
*.tsbuildinfo
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/

# estado de runtime e segredos (NAO versionar)
backend/var/
.env

# Power BI (cache local de maquina)
**/.pbi/

# sistema
Thumbs.db
desktop.ini
.DS_Store
~`$*
*.log
"@
Escrever-Texto (& $D ".gitignore") $gitignore

# =================================================================== Relatorio
$arquivos = if (Test-Path -LiteralPath $Destino) {
    (Get-ChildItem -LiteralPath $Destino -Recurse -File -Force | Measure-Object).Count
} else { 0 }

Write-Host ""
Write-Host "  Concluido." -ForegroundColor Green
Write-Host "  Arquivos no destino : $arquivos"
Write-Host "  Origem preservada   : $Origem" -ForegroundColor DarkGray
Write-Host ""
Write-Host "  Proximo passo:" -ForegroundColor Cyan
Write-Host "    cd `"$Destino\backend`"; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
Write-Host "    cd `"$Destino\frontend`"; npm install"
Write-Host ""
