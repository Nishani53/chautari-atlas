#!/usr/bin/env python3
"""Pull chautari and bar/pipal tree points for Nepal from OpenStreetMap.

Writes data/osm_seed.geojson. Uses only the Python standard library, so the
GitHub Action needs no installs. Run locally with:  python scripts/fetch_osm.py

OSM has no settled tag for chautaris yet (amenity=chautari is a 2023 draft),
so this casts a wide net: anything named chautari/chautara, plus shelters and
benches named after pipal/bar trees, plus mapped Ficus religiosa / benghalensis
trees. Named chautaris become "chautari" points; bare trees become
"tree_candidate" points that still need someone to confirm a platform exists.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "osm_seed.geojson"
DISTRICTS = ROOT / "data" / "districts.geojson"

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

NAME_RE = "[Cc]hautar|[Cc]hautaro|चौतार"
QUERY = f"""
[out:json][timeout:240];
area["ISO3166-1"="NP"][admin_level=2]->.np;
(
  nwr["name"~"{NAME_RE}"](area.np);
  nwr["name:en"~"{NAME_RE}"](area.np);
  nwr["name:ne"~"चौतार"](area.np);
  nwr["amenity"="chautari"](area.np);
  nwr["chautari"](area.np);
  nwr["amenity"~"^(shelter|bench)$"]["name"~"[Pp]ipal|[Pp]eepal|[Bb]ar|पिपल|बर|वर"](area.np);
  node["natural"="tree"]["species"~"Ficus religiosa|Ficus benghalensis",i](area.np);
  node["natural"="tree"]["species:en"~"pipal|peepal|banyan|sacred fig",i](area.np);
  node["natural"="tree"]["taxon"~"Ficus religiosa|Ficus benghalensis",i](area.np);
  node["natural"="tree"]["name"~"[Pp]ipal|[Pp]eepal|[Bb]ar ?[Pp]ipal|[Bb]anyan|पिपल|बर|वर"](area.np);
);
out center tags;
"""

# Things that match the name regex but are not chautaris.
SKIP_TAGS = {
    ("place", None), ("boundary", None), ("admin_level", None),
    ("highway", "bus_stop"), ("shop", None), ("office", None),
    ("amenity", "school"), ("amenity", "bank"), ("amenity", "restaurant"),
    ("amenity", "cafe"), ("tourism", "hotel"), ("tourism", "guest_house"),
    ("landuse", None), ("building", None),
}
SKIP_STATUS_PREFIXES = ("razed:", "removed:", "demolished:", "destroyed:", "was:")


def overpass(query):
    body = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for url in ENDPOINTS:
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    url, data=body, headers={"User-Agent": "chautari-atlas/0.1 (open data map)"}
                )
                with urllib.request.urlopen(req, timeout=300) as r:
                    return json.load(r)
            except Exception as e:  # try the next mirror
                last = e
                print(f"  {url} failed ({e}); retrying", file=sys.stderr)
                time.sleep(10 * (attempt + 1))
    raise SystemExit(f"All Overpass endpoints failed: {last}")


def load_districts():
    fc = json.loads(DISTRICTS.read_text())
    out = []
    for f in fc["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        rings = [p[0] for p in polys]
        xs = [x for r in rings for x, _ in r]
        ys = [y for r in rings for _, y in r]
        out.append((f["properties"]["district"], rings, (min(xs), min(ys), max(xs), max(ys))))
    return out


def in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def district_of(lon, lat, districts):
    for name, rings, (a, b, c, d) in districts:
        if a <= lon <= c and b <= lat <= d and any(in_ring(lon, lat, r) for r in rings):
            return name
    return ""


def species_of(tags):
    blob = " ".join(
        str(tags.get(k, "")) for k in ("species", "species:en", "taxon", "genus", "name", "name:en", "description")
    ).lower()
    pipal = bool(re.search(r"religiosa|pipal|peepal|sacred fig|पिपल", blob))
    bar = bool(re.search(r"benghalensis|banyan|\bbar\b|बर|वर", blob))
    if pipal and bar:
        return "bar_pipal"
    if pipal:
        return "pipal"
    if bar:
        return "bar"
    return "unknown"


def skip(tags):
    for k, v in tags.items():
        if k.startswith(SKIP_STATUS_PREFIXES):
            continue
        if (k, None) in SKIP_TAGS or (k, v) in SKIP_TAGS:
            if tags.get("amenity") not in ("chautari", "shelter", "bench") and tags.get("natural") != "tree":
                return True
    return False


def main():
    print("Querying Overpass for Nepal…", file=sys.stderr)
    data = overpass(QUERY)
    districts = load_districts()
    feats, seen = [], set()
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        if lat is None or lon is None or skip(tags):
            continue
        key = (round(lat, 5), round(lon, 5))
        if key in seen:
            continue
        seen.add(key)
        names = " ".join(str(tags.get(k, "")) for k in ("name", "name:en", "name:ne"))
        is_chautari = bool(re.search(NAME_RE, names)) or tags.get("amenity") == "chautari" or "chautari" in tags
        is_cut = any(k.startswith(SKIP_STATUS_PREFIXES) for k in tags)
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": {
                "id": f"osm-{el['type'][0]}{el['id']}",
                "name": tags.get("name:en") or tags.get("name") or "",
                "name_ne": tags.get("name:ne", ""),
                "kind": "chautari" if is_chautari else "tree_candidate",
                "status": "cut_down" if is_cut else "intact",
                "species": species_of(tags),
                "district": district_of(lon, lat, districts),
                "verified": False,
                "source": "osm",
                "osm_url": f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
                "note": tags.get("description", ""),
            },
        })
    feats.sort(key=lambda f: f["properties"]["id"])
    fc = {
        "type": "FeatureCollection",
        "metadata": {
            "source": "OpenStreetMap contributors, ODbL 1.0",
            "fetched": date.today().isoformat(),
            "count": len(feats),
        },
        "features": feats,
    }
    OUT.write_text(json.dumps(fc, ensure_ascii=False, indent=1) + "\n")
    kinds = {}
    for f in feats:
        kinds[f["properties"]["kind"]] = kinds.get(f["properties"]["kind"], 0) + 1
    print(f"Wrote {len(feats)} points to {OUT.relative_to(ROOT)}: {kinds}", file=sys.stderr)


if __name__ == "__main__":
    main()
