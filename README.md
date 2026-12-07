# REX — The Campus Guide

Find colleges and get around their campuses: search by name or area, see which colleges are near you, get contact details and directions, and ask REX questions in plain English.

| Part | Stack | Folder |
|------|-------|--------|
| API | FastAPI (Python) | `backend/` |
| Web app | React + Vite | `frontend/` |
| Mobile app | Flutter (list, map, campus maps) | `mobile_flutter/` |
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

## Deploy online (free, on Render)

The `Dockerfile` builds the web app and serves it from the API server, so the whole site is one service at one URL. `render.yaml` tells Render how to run it.

1. Sign in at https://render.com with your GitHub account.
2. Choose **New → Blueprint** and select this repository. Render reads `render.yaml`.
3. Click **Apply**. The first build takes a few minutes, then the site is live at `https://rex-campus-guide.onrender.com` (or a similar name, if that one is taken).

Every push to `main` redeploys the site automatically.

Things to know about the free plan:

- **It sleeps when idle.** After 15 minutes without visitors, the first request takes about a minute while the server wakes up.
- **Edits made on the live site are lost.** The server's disk is reset on every restart and deploy. Leave `REX_EDIT_TOKEN` unset on Render. Edit campus maps on your own computer, then commit and push the JSON file.
- **Gemini answers are optional.** To enable them, set `GEMINI_API_KEY` in the Render dashboard (Environment).
- **The Android app needs the live URL.** Set the GitHub secret `API_BASE` to the Render URL so release APKs use the live server.

To try the production build locally without Docker:

```bash
cd frontend && npm run build && cd ..
uvicorn backend.app.main:app --port 8000   # site and API at http://localhost:8000
```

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

| GET | `/api/campuses` | List campuses that have a map |
| GET | `/api/campuses/{id}?q=&category=` | Campus map data with its places, optionally filtered |
| POST | `/api/campuses/{id}/places` | Add a place (requires `X-Edit-Token`) |
| PUT / DELETE | `/api/campuses/{id}/places/{place_id}` | Update or delete a place (requires `X-Edit-Token`) |

### Campus maps

Each campus with a map has a JSON file in `backend/data/campuses/`. The data format is described in `backend/data/campuses/README.md`. In the web app, a college with a campus gets a **Campus map** link (for example `http://localhost:5173/#/campus/karunya`). The campus page shows:

- an OpenStreetMap map with the campus boundary, building outlines and color-coded places
- search and category filters
- your live location
- a **Walk here** link that opens Google Maps walking directions to the chosen place

Ask REX also answers campus questions such as "Where is the library at Karunya?"

**Import a campus from OpenStreetMap (free, no API key):**

```bash
python backend/scripts/import_osm_campus.py --relation 7908019 --id karunya   --name "Karunya Institute of Technology and Sciences" --city Coimbatore
```

To find a campus's id, search for it on openstreetmap.org and click its outline: the page shows "Relation 123" or "Way 123". If a campus has no outline, draw one on OpenStreetMap first, or create its JSON file by hand. Re-running the import refreshes the OpenStreetMap places and keeps places added or edited by hand.

**Edit places from the app:** set `REX_EDIT_TOKEN` in `backend/.env` and restart the backend. Then click **Edit map** on a campus page and enter the token. In edit mode you can:

- click the map to add a place
- select a place to rename it, move it or delete it

Edits are saved to the campus JSON file. Commit that file to keep them.

Karunya Institute of Technology and Sciences (Coimbatore) is imported from OpenStreetMap: 29 places and 61 building outlines. It is marked unverified until someone checks it on the ground.

Map data © OpenStreetMap contributors, available under the ODbL. Keep the attribution visible when you show the data.

### Ask REX (AI with web search)

Ask REX is a chat assistant. It uses Google's Gemini with **Google Search grounding**, so it can answer questions about courses, admissions, fees, placements, rankings and more from the live web, and it lists its sources. It also uses REX's own data (contacts and campus places). Follow-up questions like "what about its hostels?" keep the context.

To turn it on:

1. Get a free API key at https://aistudio.google.com/apikey.
2. Put it in `backend/.env` as `GEMINI_API_KEY=...` (copy `backend/.env.example` first). On Render, set it under **Environment** in the service settings.
3. Restart the backend.

Without a key, or if Gemini fails, Ask REX answers from REX's own data and says so.

Protecting your free quota on a public site:

- **Caching.** Identical questions are answered from a cache for 6 hours.
- **Rate limit.** Each visitor gets 30 web answers per hour. Change this with `REX_ASK_LIMIT_PER_HOUR`.

Optional settings:

- `GEMINI_MODEL` chooses the model (default `gemini-2.5-flash`).
- Search grounding has its own daily free allowance. Check the current limits at https://ai.google.dev/pricing.

## Mobile

- **Flutter:** see `mobile_flutter/README.md`. Copy `.env.example` to `.env` and set `API_BASE`. The GitHub Actions workflow `.github/workflows/flutter_build_apk.yml` builds a release APK. It generates the Android platform files if they aren't committed.
- **Expo:** see `mobile/README.md`.

## Database

The API uses the CSV in memory and needs no database. `database/schema.sql` contains a matching PostgreSQL schema and a `\copy` command for loading the CSV, for when you move to a database.
