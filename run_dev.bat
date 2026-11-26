@echo off
TITLE Nagpur Rural AI Village Simulator Launcher
echo =====================================================================
echo  Explainable AI-Based Village Development Planning & Simulator
echo  Geographical Scope: Rural Villages of Nagpur District, Maharashtra
echo =====================================================================
echo.

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Nagpur Village AI Backend" cmd /k "python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

echo [2/2] Starting React Vite Frontend on http://localhost:5173 ...
cd frontend
start "Nagpur Village AI Frontend" cmd /k "npm run dev"

echo.
echo =====================================================================
echo System operational!
echo Backend Swagger API Docs: http://127.0.0.1:8000/docs
echo Frontend Interactive UI:  http://localhost:5173
echo =====================================================================
pause
