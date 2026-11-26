Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host " Explainable AI-Based Village Development Planning & Simulator" -ForegroundColor Green
Write-Host " Geographical Scope: Rural Villages of Nagpur District, Maharashtra" -ForegroundColor Yellow
Write-Host "=====================================================================" -ForegroundColor Cyan

# 1. Run tests first
Write-Host "`n[1/3] Running Automated Validation Test Suite..." -ForegroundColor White
python -m pytest backend/tests

if ($LASTEXITCODE -ne 0) {
    Write-Host "Automated tests failed! Please check errors before running." -ForegroundColor Red
    exit 1
}

Write-Host "`n[2/3] Starting FastAPI Backend on http://127.0.0.1:8000..." -ForegroundColor White
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

Write-Host "[3/3] Starting React Vite Frontend on http://localhost:5173..." -ForegroundColor White
Start-Process powershell -ArgumentList "-NoExit", "-Command", "npm --prefix frontend run dev"

Write-Host "`n=====================================================================" -ForegroundColor Cyan
Write-Host " Nagpur Village AI Simulator Started Successfully!" -ForegroundColor Green
Write-Host " Frontend: http://localhost:5173" -ForegroundColor White
Write-Host " Backend Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "=====================================================================" -ForegroundColor Cyan
