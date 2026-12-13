# One-command launcher for AtlasMind AI (Backend + Frontend)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $ProjectDir "venv\Scripts\python.exe"

if (-Not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment not found at $VenvPython. Run 'python -m venv venv' first."
    exit 1
}

# Stop any stale local uvicorn / streamlit processes from earlier runs so latest code loads cleanly
Get-CimInstance Win32_Process | Where-Object {
    ($_.Name -match "python|uvicorn|streamlit") -and
    ($_.CommandLine -match "app\.main:app|streamlit_app\.py")
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

Write-Host "Starting AtlasMind AI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ProjectDir'; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --host 127.0.0.1 --port 8000"

Write-Host "Waiting for AI engines and backend API to become ready..." -ForegroundColor Yellow
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 1
    }
}

if ($ready) {
    Write-Host "Backend is ONLINE!" -ForegroundColor Green
} else {
    Write-Host "Backend is still warming up; opening Frontend now..." -ForegroundColor Yellow
}

Write-Host "Starting AtlasMind AI Frontend on http://localhost:8501 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ProjectDir'; .\venv\Scripts\Activate.ps1; streamlit run streamlit_app.py"
