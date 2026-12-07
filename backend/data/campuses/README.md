# Campus maps

Each `*.json` file in this folder is one campus. The backend loads them at startup
and links a campus to a college in `../colleges.csv` when `college_name` matches
the CSV's `College Name` exactly.

## File format

| Field | Description |
|-------|-------------|
| `id` | URL-safe identifier, e.g. `karunya` (also used in `/api/campuses/{id}` and `#/campus/{id}`) |
| `name`, `city` | Display name and city |
| `college_name` | Must match the college's name in `colleges.csv` |
| `center` | `{ "latitude", "longitude" }` the map opens on |
| `zoom` | Initial map zoom (16 is a typical campus) |
| `verified` | Set to `true` only after the center and all places have been checked on the ground or against an authoritative map. The app shows a warning while it is `false` |
| `notes` | Shown to users while the campus is unverified |
| `places` | List of places, see below |
| `boundary` | Optional. Campus outline as a list of rings of `[latitude, longitude]` |
| `buildings` | Optional. Building footprints: `{ "name", "outline": [[lat, lon], ...] }` |
| `attribution` | Data credit shown under the map (required for OpenStreetMap data) |

Each place:

```json
{
  "id": "main-library",
  "name": "Central Library",
  "category": "library",
  "latitude": 0.0,
  "longitude": 0.0,
  "description": "Open 8am–8pm",
  "aliases": ["library", "CL"]
}
```

`category` is one of: `academic`, `admin`, `library`, `hostel`, `dining`, `sports`,
`medical`, `worship`, `gate`, `parking`, `transport`, `other`.

`source` is `"osm"` for places imported from OpenStreetMap and `"manual"` for places
added or edited by hand. Re-running `backend/scripts/import_osm_campus.py` replaces
only the `"osm"` places.

`aliases` are extra search terms (abbreviations or nicknames students use).

## Getting the data

The quickest start is to import from OpenStreetMap (see the main README), then fix
and complete it with the app's **Edit map** mode.

## Getting accurate coordinates

- Google Maps: right-click a building → the first menu item copies `latitude, longitude`.
- OpenStreetMap (openstreetmap.org): right-click → "Show address" shows the coordinates;
  many campuses already have building outlines and names mapped there.
- Best: walk the campus with a phone and record coordinates at each entrance.

Use the building's main entrance rather than its middle, since that's where walking directions should end.
