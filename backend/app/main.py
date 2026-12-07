from contextlib import asynccontextmanager
from typing import Optional
import csv
import math
import os
import re

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "colleges.csv"))

colleges = []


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
                "location": row.get('Location') or row.get('location') or ''
            })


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


class AskRequest(BaseModel):
    question: str


STOPWORDS = {
    "a", "an", "the", "is", "of", "in", "for", "to", "and", "or", "what", "where",
    "which", "who", "how", "me", "about", "tell", "give", "college", "colleges",
    "university", "institute", "bangalore", "bengaluru", "number", "phone", "website",
    "contact", "located", "location", "there", "are", "any", "list", "all", "show",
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


@app.post("/api/ask")
def ask(req: AskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")

    matches = _match_colleges(question)

    # Use Gemini when it's installed and configured; otherwise answer from the dataset.
    if os.getenv("GEMINI_API_KEY"):
        try:
            from backend.app.services.gemini_service import ask_gemini
            context = "\n".join(
                f"- {c['name']} | {c['location']} | phone: {c['phone']} | website: {c['website']} "
                f"| lat/lon: {c['latitude']}, {c['longitude']}"
                for c in colleges
            )
            prompt = (
                "You are REX, a friendly campus guide for colleges in Bangalore. "
                "Answer the question using only the college data below. If the answer isn't "
                "in the data, say so briefly.\n\n"
                f"College data:\n{context}\n\nQuestion: {question}"
            )
            answer = ask_gemini(prompt)
            if answer:
                return {"answer": answer.strip(), "source": "gemini", "colleges": matches}
        except Exception:
            pass

    return {"answer": _fallback_answer(question, matches), "source": "dataset", "colleges": matches}
