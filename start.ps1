param(
    [switch]$Demo
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$logDir = Join-Path $root "logs"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null

function Write-Step([string]$text) {
    Write-Host "[sec-trainer] $text"
}

function Test-Port([int]$port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

function Test-Url([string]$url) {
    try {
        Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Get-BasePython {
    $candidates = @("python", "py")
    foreach ($name in $candidates) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

function Ensure-EnvFile {
    if (Test-Path (Join-Path $root ".env")) { return }
    $example = Join-Path $root ".env.example"
    if (Test-Path $example) {
        Copy-Item -LiteralPath $example -Destination (Join-Path $root ".env")
        Write-Step "已生成 .env（请填写 OPENCODE_SERVER_PASSWORD）"
    } else {
        Write-Step "缺少 .env，AI 功能将不可用"
    }
}

function Import-DotEnv {
    $envFile = Join-Path $root ".env"
    if (-not (Test-Path $envFile)) { return }
    Get-Content -LiteralPath $envFile -Encoding UTF8 | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
            $name = $Matches[1]
            $value = $Matches[2].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
}

function Ensure-Venv {
    $python = Join-Path $root ".venv\Scripts\python.exe"
    if (Test-Path $python) { return $python }

    $base = Get-BasePython
    if (-not $base) {
        throw "未找到 Python。请安装 Python 3.11+ 并勾选 Add to PATH。"
    }
    Write-Step "创建 Python 虚拟环境 .venv ..."
    & $base -m venv (Join-Path $root ".venv")
    if (-not (Test-Path $python)) {
        throw "虚拟环境创建失败，请手动执行：$base -m venv .venv"
    }
    return $python
}

function Ensure-PythonDeps([string]$python) {
    & $python -c "import fastapi, uvicorn, pydantic, dotenv" 2>$null
    if ($LASTEXITCODE -eq 0) { return }
    Write-Step "安装后端依赖（首次运行可能需要 1-2 分钟）..."
    & $python -m pip install --upgrade pip | Out-Null
    & $python -m pip install fastapi "uvicorn[standard]" pydantic python-dotenv pytest httpx
    if ($LASTEXITCODE -ne 0) {
        throw "后端依赖安装失败，请检查网络或手动安装。"
    }
}

function Ensure-Frontend {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    $dist = Join-Path $root "frontend\dist\main.js"
    $needInstall = -not (Test-Path (Join-Path $root "node_modules")) -or
        -not (Test-Path (Join-Path $root "node_modules\qrcode")) -or
        -not (Test-Path (Join-Path $root "node_modules\@opencode-ai\sdk"))
    if ($needInstall) {
        if (-not $npm) { throw "未找到 npm。请安装 Node.js 18+ 后重试。" }
        Write-Step "安装前端依赖（首次运行可能需要 1-2 分钟）..."
        & $npm.Source install
        if ($LASTEXITCODE -ne 0) { throw "前端依赖安装失败。" }
    }
    $needBuild = -not (Test-Path $dist)
    if (-not $needBuild) {
        $distTime = (Get-Item -LiteralPath $dist).LastWriteTime
        $newer = Get-ChildItem -LiteralPath (Join-Path $root "frontend\ts") -Filter *.ts |
            Where-Object { $_.LastWriteTime -gt $distTime }
        $needBuild = [bool]$newer
    }
    if ($needBuild) {
        if (-not $npm) { throw "前端产物缺失且未找到 npm。" }
        Write-Step "构建前端 ..."
        & $npm.Source run build
        if ($LASTEXITCODE -ne 0) { throw "前端构建失败。" }
    }
}

Write-Host ""
Write-Host "=== 网络攻防实训智能导教系统 ==="
Write-Host ""

Ensure-EnvFile
Import-DotEnv
$python = Ensure-Venv
Ensure-PythonDeps $python
Ensure-Frontend

$password = $env:OPENCODE_SERVER_PASSWORD
$hasPassword = $password -and $password -notmatch "请填写"

if (-not $Demo) {
    if (-not (Test-Port 54321)) {
        if (-not $hasPassword) {
            Write-Step "警告：.env 未填写 OPENCODE_SERVER_PASSWORD，跳过 AI 服务启动"
        } elseif (-not (Get-Command npx -ErrorAction SilentlyContinue)) {
            Write-Step "警告：未找到 npx，跳过 AI 服务启动（请安装 Node.js 18+）"
        } else {
            Write-Step "启动 OpenCode AI 服务（127.0.0.1:54321）..."
            Start-Process -FilePath "cmd.exe" `
                -ArgumentList "/c", "npx -y opencode-ai serve --port 54321 --cors http://localhost:8000 --print-logs" `
                -WindowStyle Hidden `
                -RedirectStandardOutput (Join-Path $logDir "opencode.log") `
                -RedirectStandardError (Join-Path $logDir "opencode-err.log")
        }
    } else {
        Write-Step "OpenCode 已在运行（54321）"
    }
} else {
    Write-Step "离线演示模式：不启动 AI 服务"
}

if (-not (Test-Port 8000)) {
    Write-Step "启动后端（0.0.0.0:8000）..."
    Start-Process -FilePath $python `
        -ArgumentList "-m", "uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000" `
        -WorkingDirectory $root `
        -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir "backend.log") `
        -RedirectStandardError (Join-Path $logDir "backend-err.log")
} else {
    Write-Step "后端已在运行（8000）"
}

Write-Step "等待后端就绪 ..."
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Url "http://127.0.0.1:8000/api/health") {
        $ready = $true
        break
    }
}
if (-not $ready) {
    Write-Host ""
    Write-Host "后端未就绪。请查看 logs\backend-err.log，常见原因："
    Write-Host "  - 端口 8000 被其他程序占用"
    Write-Host "  - Python 依赖未装好"
    Write-Host "  - data.db 被占用"
    exit 1
}

Write-Host ""
Write-Host "后端已就绪：http://localhost:8000"
if ($Demo) {
    Write-Host "模式：离线演示（不连接 AI）"
} elseif (Test-Port 54321) {
    Write-Host "AI 服务：已就绪（54321）"
} else {
    Write-Host "AI 服务：未启动，生成新目标会失败；已缓存目标仍可演示"
}
Write-Host "手机访问：登录后点右上角「手机访问」"
Write-Host ""

if ($Demo) {
    $target = [uri]::EscapeDataString("SQL注入")
    Start-Process "http://localhost:8000/?demo=1&target=$target&scene=web"
} else {
    Start-Process "http://localhost:8000"
}
exit 0
