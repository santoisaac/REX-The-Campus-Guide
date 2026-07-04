from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import csv
import os
import math

app = FastAPI(title="REX Campus Guide API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "colleges.csv")

colleges = []


def load_colleges():
    global colleges
    colleges = []
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "colleges.csv"))
    if not os.path.exists(path):
        return
    with open(path, newline='', encoding='utf-8') as f:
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


@app.on_event("startup")
def on_startup():
    load_colleges()


@app.get("/api")
def api_root():
    return {"service": "REX Campus Guide API", "status": "ok"}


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