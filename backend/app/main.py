from collections import OrderedDict
from contextlib import asynccontextmanager
from typing import List, Optional
import csv
import glob
import json
import math
import os
import re
import secrets
import threading
import time

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.app.services import gemini_service

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "colleges.csv"))
CAMPUS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "campuses"))
FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))

colleges = []
campuses = {}
campus_paths = {}
_campus_lock = threading.Lock()

PLACE_CATEGORIES = {"academic", "admin", "library", "hostel", "dining", "sports", "medical",
                    "worship", "gate", "parking", "transport", "other"}


def load_colleges():
    global colleges
    colleges = []
    if not os.path.exists(DATA_PATH):
        return
    with open(DATA_PATH, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=1):
            try:
                lat = float(row.get('Latitude') or row.get('lat') or 0)
            except Exception:
                lat = 0.0
            try:
                lon = float(row.get('Longitude') or row.get('lon') or 0)
            except Exception:
                lon = 0.0
            colleges.append({
                "id": i,
                "name": row.get('College Name') or row.get('name') or '',
                "latitude": lat,
                "longitude": lon,
                "phone": row.get('Phone') or row.get('phone') or '',
                "website": row.get('Website') or row.get('website') or '',
                "location": row.get('Location') or row.get('location') or '',
                "campus_id": None,
            })


def load_campuses():
    """Load campus maps from data/campuses/*.json and link them to colleges by name."""
    global campuses
    campuses = {}
    campus_paths.clear()
    for path in sorted(glob.glob(os.path.join(CAMPUS_DIR, "*.json"))):
        with open(path, encoding='utf-8') as f:
            campus = json.load(f)
        campus.setdefault("places", [])
        campus.setdefault("verified", False)
        campuses[campus["id"]] = campus
        campus_paths[campus["id"]] = path
        for c in colleges:
            if c["name"] == campus.get("college_name"):
                c["campus_id"] = campus["id"]


def haversine_km(lat1, lon1, lat2, lon2):
    # Returns distance in kilometers between two lat/lon points
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2.0)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2.0)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_colleges()
    load_campuses()
    yield


app = FastAPI(title="REX Campus Guide API", lifespan=lifespan)

# Enable CORS for frontend/mobile development. Wildcard origins cannot be
# combined with credentials, and the API doesn't use cookies anyway.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/api")
def api_root():
    return {"service": "REX Campus Guide API", "status": "ok", "colleges": len(colleges)}


@app.get("/api/colleges")
def get_colleges():
    return colleges


@app.get("/api/colleges/{college_id}")
def get_college(college_id: int):
    for c in colleges:
        if c['id'] == college_id:
            return c
    raise HTTPException(status_code=404, detail="College not found")


@app.get("/api/search")
def search_colleges(q: Optional[str] = Query(None), lat: Optional[float] = None, lon: Optional[float] = None, radius_km: Optional[float] = 5.0):
    results = colleges
    if q:
        ql = q.lower()
        results = [c for c in results if ql in c['name'].lower() or ql in c.get('location', '').lower()]
    if lat is not None and lon is not None:
        with_dist = []
        for c in results:
            d = haversine_km(lat, lon, c.get('latitude', 0), c.get('longitude', 0))
            if d <= (radius_km or 5.0):
                item = c.copy()
                item['distance_km'] = round(d, 3)
                with_dist.append(item)
        results = sorted(with_dist, key=lambda x: x['distance_km'])
    return results


def _place_matches(place, ql):
    haystack = [place.get("name", ""), place.get("category", ""), *place.get("aliases", [])]
    return any(ql in h.lower() for h in haystack)


@app.get("/api/campuses")
def list_campuses():
    return [
        {k: v for k, v in c.items() if k not in ("places", "buildings", "boundary")}
        | {"place_count": len(c["places"])}
        for c in campuses.values()
    ]


@app.get("/api/campuses/{campus_id}")
def get_campus(campus_id: str, q: Optional[str] = None, category: Optional[str] = None):
    campus = campuses.get(campus_id)
    if campus is None:
        raise HTTPException(status_code=404, detail="Campus not found")
    places = campus["places"]
    if category:
        places = [p for p in places if p.get("category") == category]
    if q:
        ql = q.lower()
        places = [p for p in places if _place_matches(p, ql)]
    return campus | {"places": places}


# --- Editing campus places -------------------------------------------------
# Edits are written back to the campus JSON file. They are only allowed when
# REX_EDIT_TOKEN is set on the server, and the client must send it in the
# X-Edit-Token header.

class PlaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = "other"
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    description: str = Field(default="", max_length=500)
    aliases: List[str] = []


def _require_editor(token: Optional[str]):
    expected = os.getenv("REX_EDIT_TOKEN")
    if not expected:
        raise HTTPException(status_code=403, detail="Editing is disabled. Set REX_EDIT_TOKEN on the server to enable it.")
    if not token or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Invalid edit token")


def _editable_campus(campus_id: str):
    campus = campuses.get(campus_id)
    if campus is None:
        raise HTTPException(status_code=404, detail="Campus not found")
    return campus


def _clean_place(data: PlaceIn):
    if data.category not in PLACE_CATEGORIES:
        raise HTTPException(status_code=422, detail=f"Unknown category '{data.category}'")
    place = {
        "name": data.name.strip(),
        "category": data.category,
        "latitude": round(data.latitude, 7),
        "longitude": round(data.longitude, 7),
    }
    if data.description.strip():
        place["description"] = data.description.strip()
    aliases = [a.strip() for a in data.aliases if a.strip()]
    if aliases:
        place["aliases"] = aliases
    return place


def _save_campus(campus_id: str):
    path = campus_paths[campus_id]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(campuses[campus_id], f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def _find_place(campus, place_id):
    for i, p in enumerate(campus["places"]):
        if p["id"] == place_id:
            return i
    raise HTTPException(status_code=404, detail="Place not found")


@app.post("/api/campuses/{campus_id}/places", status_code=201)
def add_place(campus_id: str, data: PlaceIn, x_edit_token: Optional[str] = Header(None)):
    _require_editor(x_edit_token)
    with _campus_lock:
        campus = _editable_campus(campus_id)
        place = _clean_place(data)
        base = re.sub(r"[^a-z0-9]+", "-", place["name"].lower()).strip("-") or "place"
        existing = {p["id"] for p in campus["places"]}
        place_id, n = base, 2
        while place_id in existing:
            place_id, n = f"{base}-{n}", n + 1
        place = {"id": place_id, **place, "source": "manual"}
        campus["places"].append(place)
        _save_campus(campus_id)
    return place


@app.put("/api/campuses/{campus_id}/places/{place_id}")
def update_place(campus_id: str, place_id: str, data: PlaceIn, x_edit_token: Optional[str] = Header(None)):
    _require_editor(x_edit_token)
    with _campus_lock:
        campus = _editable_campus(campus_id)
        i = _find_place(campus, place_id)
        # Editing an imported place makes it manual so re-importing from OSM won't overwrite it.
        place = {"id": place_id, **_clean_place(data), "source": "manual"}
        if campus["places"][i].get("osm"):
            place["osm"] = campus["places"][i]["osm"]
        campus["places"][i] = place
        _save_campus(campus_id)
    return place


@app.delete("/api/campuses/{campus_id}/places/{place_id}", status_code=204)
def delete_place(campus_id: str, place_id: str, x_edit_token: Optional[str] = Header(None)):
    _require_editor(x_edit_token)
    with _campus_lock:
        campus = _editable_campus(campus_id)
        campus["places"].pop(_find_place(campus, place_id))
        _save_campus(campus_id)


class ChatTurn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=4000)


class AskRequest(BaseModel):
    question: str = Field(max_length=500)
    # Recent conversation, oldest first, so follow-ups like "what are its fees?" work.
    history: List[ChatTurn] = []


STOPWORDS = {
    "a", "an", "the", "is", "of", "in", "for", "to", "and", "or", "what", "where",
    "which", "who", "how", "me", "about", "tell", "give", "college", "colleges",
    "university", "institute", "bangalore", "bengaluru", "coimbatore", "number", "phone", "website",
    "contact", "located", "location", "there", "are", "any", "list", "all", "show",
    "technology", "engineering", "science", "sciences", "campus", "map",
}


def _match_colleges(question: str):
    words = [w for w in re.findall(r"[a-z]+", question.lower()) if w not in STOPWORDS and len(w) > 1]
    matches = []
    for c in colleges:
        name_words = set(re.findall(r"[a-z]+", c['name'].lower()))
        # Acronym such as RVCE / MSRIT / BIT; all-caps words like "RV" are kept whole.
        initials = "".join(
            w.lower() if w.isupper() else w[0].lower()
            for w in c['name'].split() if w.lower() not in {"of", "and"}
        )
        if any(w in name_words or w == initials for w in words):
            matches.append(c)
    return matches


def _match_places(question: str, matches):
    """Find places on the matched colleges' campuses that the question mentions."""
    words = [w for w in re.findall(r"[a-z]+", question.lower()) if w not in STOPWORDS and len(w) > 2]
    by_name, by_category = [], []
    for c in matches:
        campus = campuses.get(c.get("campus_id"))
        if not campus:
            continue
        college_words = set(re.findall(r"[a-z]+", c["name"].lower()))
        terms = [w for w in words if w not in college_words]
        singular = {t[:-1] if t.endswith("s") else t for t in terms}
        for p in campus["places"]:
            names = [p["name"], *p.get("aliases", [])]
            name_words = {w for n in names for w in re.findall(r"[a-z]+", n.lower())}
            place = {"campus_id": campus["id"], **p}
            if any(t in name_words for t in terms):
                by_name.append(place)
            elif p.get("category") in singular:
                by_category.append(place)
    # A specific name ("JMR hostel") beats a whole category ("hostel").
    return (by_name or by_category)[:8]


def _places_answer(places):
    by_campus = {}
    for p in places:
        by_campus.setdefault(p["campus_id"], []).append(p["name"])
    parts = []
    for campus_id, names in by_campus.items():
        parts.append(f"On the {campuses[campus_id]['name']} campus map: {', '.join(names)}. "
                     "Open the campus map to see where it is and get walking directions.")
    return " ".join(parts)


def _fallback_answer(question: str, matches):
    ql = question.lower()
    if not matches:
        if any(k in ql for k in ("list", "all", "how many", "which colleges", "show")):
            names = ", ".join(c['name'] for c in colleges)
            return f"I know about {len(colleges)} colleges: {names}."
        return ("I couldn't match that to a college I know. Try asking about a specific "
                "college, e.g. \"What is the phone number of PES University?\"")
    lines = []
    for c in matches:
        parts = [f"{c['name']} ({c['location']})"]
        if c['phone']:
            parts.append(f"phone {c['phone']}")
        if c['website']:
            parts.append(f"website {c['website']}")
        lines.append(", ".join(parts) + ".")
    return " ".join(lines)


MAX_HISTORY_TURNS = 6
WEB_ANSWERS_PER_HOUR = int(os.getenv("REX_ASK_LIMIT_PER_HOUR", "30"))
CACHE_TTL_SECONDS = 6 * 60 * 60

_answer_cache = OrderedDict()  # question -> (timestamp, result)
_rate_log = {}  # client -> [timestamps]
_ask_lock = threading.Lock()


def _client_id(request: Request):
    # Behind a proxy (e.g. Render) the real client is the first X-Forwarded-For entry.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _allow_web_answer(client):
    now = time.time()
    with _ask_lock:
        recent = [t for t in _rate_log.get(client, []) if now - t < 3600]
        if len(recent) >= WEB_ANSWERS_PER_HOUR:
            _rate_log[client] = recent
            return False
        recent.append(now)
        _rate_log[client] = recent
        return True


def _cached(key):
    with _ask_lock:
        hit = _answer_cache.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
            _answer_cache.move_to_end(key)
            return hit[1]
        return None


def _store(key, result):
    with _ask_lock:
        _answer_cache[key] = (time.time(), result)
        _answer_cache.move_to_end(key)
        while len(_answer_cache) > 200:
            _answer_cache.popitem(last=False)


def _ask_context(matches):
    """REX's own data for the model: all colleges, plus campus places for the ones asked about."""
    lines = ["Colleges in REX:"]
    for c in colleges:
        extra = " | has a REX campus map" if c.get("campus_id") else ""
        lines.append(f"- {c['name']} | {c['location']} | phone: {c['phone'] or 'unknown'} "
                     f"| website: {c['website'] or 'unknown'}{extra}")
    for c in matches:
        campus = campuses.get(c.get("campus_id"))
        if not campus:
            continue
        lines.append(f"\nPlaces on the {campus['name']} campus map (from OpenStreetMap, may be incomplete):")
        for p in campus["places"]:
            aliases = f" (also called {', '.join(p['aliases'])})" if p.get("aliases") else ""
            lines.append(f"- {p['name']}{aliases} [{p['category']}]")
    return "\n".join(lines)


@app.post("/api/ask")
def ask(req: AskRequest, request: Request):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")
    history = [t.model_dump() for t in req.history[-MAX_HISTORY_TURNS:]]

    # Match against earlier user turns too, so "what are its fees?" keeps the college.
    earlier = " ".join(t["content"] for t in history if t["role"] == "user")
    matches = _match_colleges(question) or _match_colleges(earlier)
    places = _match_places(question, matches)
    result = {"colleges": matches, "places": places, "sources": []}

    if gemini_service.is_available():
        cache_key = None if history else question.lower()
        cached = _cached(cache_key) if cache_key else None
        if cached:
            return result | cached
        if _allow_web_answer(_client_id(request)):
            web = gemini_service.ask_with_web(question, _ask_context(matches), history)
            if web:
                answer = {"answer": web["answer"], "sources": web["sources"], "source": "web"}
                if cache_key:
                    _store(cache_key, answer)
                return result | answer
            notice = "Web search is unavailable right now, so this answer comes from REX's own data."
        else:
            notice = "You've reached the hourly limit for web answers. This answer comes from REX's own data."
    else:
        notice = "Web answers are turned off on this server (no GEMINI_API_KEY), so this comes from REX's own data."

    answer = _places_answer(places) if places else _fallback_answer(question, matches)
    return result | {"answer": answer, "source": "dataset", "notice": notice}


# In production the built web app (frontend/dist) is served from the same
# server, so the site and the API share one URL. Mounted last so /api routes
# take precedence. The app uses #/ routes, so no SPA fallback is needed.
if os.path.isdir(FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
