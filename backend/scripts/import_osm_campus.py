"""Import a campus map from OpenStreetMap into backend/data/campuses/<id>.json.

Usage (from the repository root):

    python backend/scripts/import_osm_campus.py --relation 7908019 --id karunya \
        --name "Karunya Institute of Technology and Sciences" --city Coimbatore

Find a campus's relation/way id by searching for it on openstreetmap.org and
clicking the campus outline. Uses only the public OpenStreetMap API (free, no
key). OSM data is © OpenStreetMap contributors, licensed under ODbL, which is
why the generated file carries an attribution field.

Re-running the import refreshes places whose `source` is "osm" and keeps
places added by hand or through the app's edit mode.
"""
import argparse
import json
import os
import urllib.request

API = "https://api.openstreetmap.org/api/0.6"
USER_AGENT = "REX-Campus-Guide/1.0"
CAMPUS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "campuses"))

ATTRIBUTION = "Map data © OpenStreetMap contributors (ODbL)"

# Separate institutions that sometimes sit inside a campus boundary.
OTHER_INSTITUTIONS = {"school", "kindergarten"}

SKIP_HIGHWAYS = {"primary", "secondary", "tertiary", "unclassified", "residential", "service",
                 "trunk", "track", "path", "footway", "road"}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as res:
        return json.loads(res.read().decode("utf-8"))


def ring_from_way(way, nodes):
    return [(nodes[n]["lat"], nodes[n]["lon"]) for n in way["nodes"] if n in nodes]


def boundary_rings(element_type, element_id):
    """Return the outer rings (lists of (lat, lon)) of a campus way or multipolygon relation."""
    data = fetch_json(f"{API}/{element_type}/{element_id}/full.json")
    nodes = {e["id"]: e for e in data["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in data["elements"] if e["type"] == "way"}
    if element_type == "way":
        return [ring_from_way(ways[element_id], nodes)]

    relation = next(e for e in data["elements"] if e["type"] == "relation" and e["id"] == element_id)
    # Stitch outer member ways into closed rings.
    segments = [ring_from_way(ways[m["ref"]], nodes) for m in relation["members"]
                if m["type"] == "way" and m.get("role", "outer") in ("outer", "") and m["ref"] in ways]
    rings = []
    while segments:
        ring = segments.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, seg in enumerate(segments):
                if seg[0] == ring[-1]:
                    ring += seg[1:]
                elif seg[-1] == ring[-1]:
                    ring += seg[::-1][1:]
                elif seg[-1] == ring[0]:
                    ring = seg[:-1] + ring
                elif seg[0] == ring[0]:
                    ring = seg[::-1][:-1] + ring
                else:
                    continue
                segments.pop(i)
                changed = True
                break
        rings.append(ring)
    return rings


def point_in_ring(lat, lon, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def centroid(ring):
    pts = ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def categorize(tags, aliases=()):
    amenity = tags.get("amenity", "")
    building = tags.get("building", "")
    leisure = tags.get("leisure", "")
    name = " | ".join([tags.get("name", ""), *aliases]).lower()
    if tags.get("highway") == "bus_stop" or tags.get("public_transport"):
        return "transport"
    if amenity in ("library",) or "library" in name:
        return "library"
    if amenity in ("hospital", "clinic", "doctors", "pharmacy"):
        return "medical"
    if amenity in ("restaurant", "cafe", "fast_food", "food_court", "canteen") or "canteen" in name or "mess" in name:
        return "dining"
    if amenity == "place_of_worship" or "chapel" in name or "church" in name:
        return "worship"
    if amenity == "parking":
        return "parking"
    if tags.get("tourism") in ("hostel", "guest_house") or building in ("residential", "dormitory") or "hostel" in name:
        return "hostel"
    if leisure in ("pitch", "stadium", "sports_centre", "track") or "ground" in name or "court" in name:
        return "sports"
    if tags.get("barrier") == "gate" or "entrance" in tags or "gate" in name:
        return "gate"
    if "admin" in name or tags.get("office"):
        return "admin"
    if any(k in name for k in ("dept", "division", "department", "lab", "block", "school of")) or building in ("college", "university"):
        return "academic"
    if "auditorium" in name or "hall" in name:
        return "other"
    return "academic" if amenity == "university" else "other"


def slug(text):
    out = "".join(ch.lower() if ch.isalnum() else "-" for ch in text)
    return "-".join(filter(None, out.split("-")))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--relation", type=int, help="OSM relation id of the campus outline")
    target.add_argument("--way", type=int, help="OSM way id of the campus outline")
    parser.add_argument("--id", required=True, help="campus id, e.g. karunya")
    parser.add_argument("--name", required=True, help="campus name")
    parser.add_argument("--college-name", help="name exactly as in colleges.csv (defaults to --name)")
    parser.add_argument("--city", default="")
    args = parser.parse_args()

    element_type, element_id = ("relation", args.relation) if args.relation else ("way", args.way)
    rings = boundary_rings(element_type, element_id)
    all_pts = [p for r in rings for p in r]
    south, north = min(p[0] for p in all_pts), max(p[0] for p in all_pts)
    west, east = min(p[1] for p in all_pts), max(p[1] for p in all_pts)

    def on_campus(lat, lon):
        return any(point_in_ring(lat, lon, r) for r in rings)

    data = fetch_json(f"{API}/map.json?bbox={west},{south},{east},{north}")
    nodes = {e["id"]: e for e in data["elements"] if e["type"] == "node"}

    places, buildings, labels = [], [], []
    for e in data["elements"]:
        tags = e.get("tags", {})
        if not tags or e["type"] == "relation":
            continue
        if e["type"] == "way":
            ring = ring_from_way(e, nodes)
            if len(ring) < 3:
                continue
            lat, lon = centroid(ring)
            if not on_campus(lat, lon):
                continue
            is_area = ring[0] == ring[-1]
            if "building" in tags and is_area:
                buildings.append({"name": tags.get("name", ""), "outline": [[round(a, 7), round(b, 7)] for a, b in ring]})
            if not tags.get("name") or tags.get("highway") in SKIP_HIGHWAYS or tags.get("natural"):
                continue
            if tags.get("amenity") in OTHER_INSTITUTIONS:
                continue
            places.append({"osm": f"way/{e['id']}", "tags": tags, "lat": lat, "lon": lon, "ring": ring if is_area else None})
        else:
            if not tags.get("name") or not on_campus(e["lat"], e["lon"]):
                continue
            if tags.get("amenity") in OTHER_INSTITUTIONS:
                continue
            if tags.get("natural") or tags.get("amenity") == "university" and tags["name"].lower().startswith(args.name.lower()[:7]):
                continue  # the campus itself / landscape labels
            labels.append({"osm": f"node/{e['id']}", "tags": tags, "lat": e["lat"], "lon": e["lon"]})

    # A POI node that sits inside a named building is usually the same place:
    # keep the building and record the node's name as a search alias.
    for label in labels:
        host = next((p for p in places if p.get("ring") and point_in_ring(label["lat"], label["lon"], p["ring"])), None)
        if host:
            host.setdefault("aliases", []).append(label["tags"]["name"])
        else:
            places.append(label)

    result = []
    seen = set()
    for p in places:
        tags = p["tags"]
        pid = slug(tags["name"])
        while pid in seen:
            pid += "-2"
        seen.add(pid)
        aliases = [a for a in p.get("aliases", []) if a.lower() != tags["name"].lower()]
        place = {
            "id": pid,
            "name": tags["name"],
            "category": categorize(tags, aliases),
            "latitude": round(p["lat"], 7),
            "longitude": round(p["lon"], 7),
            "source": "osm",
            "osm": p["osm"],
        }
        if aliases:
            place["aliases"] = aliases
        result.append(place)

    path = os.path.join(CAMPUS_DIR, f"{args.id}.json")
    existing = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            existing = json.load(f)
    manual = [p for p in existing.get("places", []) if p.get("source") != "osm"]

    lat_c = sum(p[0] for p in all_pts) / len(all_pts)
    lon_c = sum(p[1] for p in all_pts) / len(all_pts)
    campus = {
        "id": args.id,
        "name": args.name,
        "college_name": args.college_name or args.name,
        "city": args.city or existing.get("city", ""),
        "center": {"latitude": round(lat_c, 6), "longitude": round(lon_c, 6)},
        "zoom": existing.get("zoom", 16),
        "verified": existing.get("verified", False),
        "notes": "Imported from OpenStreetMap. Some buildings may be missing, unnamed or out of date.",
        "attribution": ATTRIBUTION,
        "osm_source": f"{element_type}/{element_id}",
        "boundary": [[[round(a, 7), round(b, 7)] for a, b in r] for r in rings],
        "buildings": buildings,
        "places": sorted(result, key=lambda p: (p["category"], p["name"].lower())) + manual,
    }
    os.makedirs(CAMPUS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(campus, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Wrote {path}: {len(result)} OSM places, {len(manual)} manual places, {len(buildings)} building outlines")


if __name__ == "__main__":
    main()
