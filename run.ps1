# PowerShell Launcher Script for FinanceAI Assistant

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "      Initializing FinanceAI Virtual Personal Assistant    " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Check Python Installation
if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not found in system Path. Please install Python 3.10+ to run this server."
    Exit 1
}

# Get Python version
$pyVer = & python --version
Write-Host "Detected Python: $pyVer" -ForegroundColor Green

# 2. Setup Local Python Virtual Environment (.venv)
if (!(Test-Path ".venv")) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    & python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to build Python virtual environment (.venv)."
        Exit 1
    }
}

# 3. Activate Virtual Environment and Install dependencies
Write-Host "Activating Virtual Environment..." -ForegroundColor Yellow
$activateScript = ".venv\Scripts\Activate.ps1"
if (Test-Path $activateScript) {
    # Set execution policy for the session to run script
    Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force
    . $activateScript
} else {
    Write-Warning "Activation script not found. Installing packages globally or using path execution."
}

Write-Host "Checking/Installing required packages (FastAPI, Scikit-Learn, Pandas)..." -ForegroundColor Yellow
& python -m pip install --upgrade pip
& pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Error "Dependency installation failed."
    Exit 1
}

Write-Host "Dependencies successfully verified." -ForegroundColor Green

# 4. Open Default Web Browser
Write-Host "Starting Web Application Browser view..." -ForegroundColor Yellow
Start-Process "http://127.0.0.1:8000/"

# 5. Start Uvicorn FastAPI Server
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   FinanceAI Server Running on http://127.0.0.1:8000     " -ForegroundColor Green
Write-Host "   Press Ctrl+C in this terminal window to stop.          " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

& python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
