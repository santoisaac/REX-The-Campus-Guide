# REX — The Campus Guide

Find colleges across Bangalore: search by name or area, see which colleges are near you, get contact details and directions, and ask REX questions in plain English.

| Part | Stack | Folder |
|------|-------|--------|
| API | FastAPI (Python) | `backend/` |
| Web app | React + Vite | `frontend/` |
| Mobile app | Flutter (list + Google Maps) | `mobile_flutter/` |
| Mobile app (alt.) | Expo / React Native | `mobile/` |

## Quick start (local)

1. Create a Python virtual environment and install the backend dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# or on Unix
source .venv/bin/activate
pip install -r backend/requirements.txt
```

2. Start the backend from the repository root:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

3. Install and start the web frontend:

```bash
cd frontend
npm install
npm run dev
```

4. Open http://localhost:5173. In development, Vite forwards `/api` requests to `http://localhost:8000`. To use an API hosted elsewhere, set `VITE_API_BASE` (for example in `frontend/.env.local`).

## API

College data is loaded from `backend/data/colleges.csv` at startup. To add colleges, add rows to the CSV and restart the server.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api` | Health check and college count |
| GET | `/api/colleges` | List all colleges |
| GET | `/api/colleges/{id}` | Get one college |
| GET | `/api/search?q=&lat=&lon=&radius_km=` | Search by name or area. With `lat`/`lon`, results are limited to `radius_km` (default 5) and sorted by distance |
| POST | `/api/ask` | `{"question": "..."}` → `{"answer", "source", "colleges"}` |

Interactive docs are at http://localhost:8000/docs.

### Ask REX (optional AI)

`/api/ask` answers from the dataset by default, and understands college names and acronyms such as RVCE, MSRIT and BIT. To get Gemini-written answers, copy `backend/.env.example` to `backend/.env` (or set the environment variable), set `GEMINI_API_KEY`, and install the SDK:

```bash
pip install google-generativeai
```

If Gemini isn't available or a request fails, the endpoint falls back to the dataset answer.

## Mobile

- **Flutter:** see `mobile_flutter/README.md`. Copy `.env.example` to `.env` and set `API_BASE`. The GitHub Actions workflow `.github/workflows/flutter_build_apk.yml` builds a release APK. It generates the Android platform files if they aren't committed.
- **Expo:** see `mobile/README.md`.

## Database

The API uses the CSV in memory and needs no database. `database/schema.sql` contains a matching PostgreSQL schema and a `\copy` command for loading the CSV, for when you move to a database.
