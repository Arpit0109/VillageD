# Production & Staging Deployment Guide
## Nagpur Rural AI Village Simulator

### 1. Local Development (Windows)
Run PowerShell launcher:
```powershell
.\run_dev.ps1
```

### 2. Standalone Service Start
**FastAPI Backend:**
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

**React Vite Frontend:**
```powershell
cd frontend
npm run dev
```

### 3. Containerized Deployment (Docker)
```powershell
docker-compose -f docker-compose.yml up --build
```
- Frontend: `http://localhost:5173`
- Backend API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`
