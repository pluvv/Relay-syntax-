param(
    [ValidateSet("setup", "api", "web", "test", "e2e", "seed", "benchmark", "help")]
    [string]$Command = "help"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Web = Join-Path $Root "web"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

function Require-Venv {
    if (-not (Test-Path $VenvPython)) {
        throw "Backend environment not found. Run: .\relay.ps1 setup"
    }
}

switch ($Command) {
    "setup" {
        Set-Location $Backend
        if (-not (Test-Path ".venv")) { py -m venv .venv }
        & $VenvPython -m pip install --upgrade pip
        & $VenvPython -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed." }
        Set-Location $Web
        npm install
        if ($LASTEXITCODE -ne 0) { throw "Web dependency installation failed." }
        Write-Host "RELAY setup complete." -ForegroundColor Green
    }
    "api" {
        Require-Venv
        Set-Location $Backend
        $env:RELAY_DB_PATH = Join-Path $Backend "relay-dev.sqlite3"
        & $VenvPython -m uvicorn app.main:app --reload
    }
    "web" {
        Set-Location $Web
        npm run dev
    }
    "test" {
        Require-Venv
        Set-Location $Backend
        & $VenvPython -m pytest -q
        if ($LASTEXITCODE -ne 0) { throw "Backend tests failed." }
        & $VenvPython -m benchmarks.run_relationship_benchmark
        if ($LASTEXITCODE -ne 0) { throw "Relationship benchmark failed." }
        Set-Location $Web
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Web production build failed." }
        Write-Host "All local checks passed." -ForegroundColor Green
    }
    "e2e" {
        Set-Location $Web
        npx playwright install chromium
        if ($LASTEXITCODE -ne 0) { throw "Playwright browser installation failed." }
        npm run test:e2e
        if ($LASTEXITCODE -ne 0) { throw "Browser end-to-end tests failed." }
    }
    "seed" {
        Require-Venv
        Set-Location $Backend
        $env:RELAY_DB_PATH = Join-Path $Backend "relay-dev.sqlite3"
        & $VenvPython -m scripts.seed_demo
    }
    "benchmark" {
        Require-Venv
        Set-Location $Backend
        & $VenvPython -m benchmarks.run_relationship_benchmark
    }
    default {
        Write-Host "RELAY local commands"
        Write-Host "  .\relay.ps1 setup      Install Python and web dependencies"
        Write-Host "  .\relay.ps1 api        Start the local API"
        Write-Host "  .\relay.ps1 web        Start the web client (separate terminal)"
        Write-Host "  .\relay.ps1 seed       Add synthetic demo reports to an empty DB"
        Write-Host "  .\relay.ps1 test       Run backend tests, benchmark, and web build"
        Write-Host "  .\relay.ps1 e2e        Run browser end-to-end tests"
        Write-Host "  .\relay.ps1 benchmark  Run the synthetic relationship benchmark"
    }
}
