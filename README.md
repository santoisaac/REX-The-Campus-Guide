# REX Campus Guide (Minimal Local Setup)

This repository contains a minimal working full-stack demo: a FastAPI backend and a React frontend (Vite).

## Quick start (local)

1. Create and activate a Python virtual environment, then install backend dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# or on Unix
source .venv/bin/activate
pip install -r backend/requirements.txt
```

2. Run the backend (from repo root):

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

3. Install and run the frontend:

```bash
cd frontend
npm install
npm run dev
```

4. Open the frontend app at `http://localhost:5173` (Vite default) or `http://localhost:3000` if configured.

## Notes
- The backend loads sample colleges from `backend/data/colleges.csv` at startup and exposes these endpoints:
  - `GET /api` - API info
  - `GET /api/colleges` - list all colleges
  - `GET /api/colleges/{id}` - college detail
  - `GET /api/search?q=...` - search colleges by name

- This minimal setup does not require PostgreSQL or other external services.

If you want, I can now run quick local tests or add CSV import scripts and richer endpoints.
