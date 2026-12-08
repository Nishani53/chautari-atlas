#!/usr/bin/env python3
"""Find geotagged chautari photos on Wikimedia Commons and write data/commons_photos.geojson.

Each photo becomes a pin. When a photo sits within 80 m of an OpenStreetMap pin,
the map shows the photo on that pin instead of adding a second one.
Standard library only.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_osm import load_districts, district_of, species_of, safe_write  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "commons_photos.geojson"
API = "https://commons.wikimedia.org/w/api.php"
UA = "chautari-atlas/0.1 (https://github.com/Nishani53/chautari-atlas)"
SEARCHES = ["chautari", "chautara", "chautaro", "चौतारी", "चौतारा", "chautari pipal", "bar pipal Nepal"]
NEPAL = (80.0, 26.3, 88.3, 30.5)


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def api(params):
    params = {**params, "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print(f"  Commons request failed ({e}), retrying", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("Wikimedia Commons did not answer after 3 tries; keeping the last good data.")


def search(term):
    params = {
        "action": "query", "generator": "search", "gsrsearch": term, "gsrnamespace": "6", "gsrlimit": "50",
        "prop": "coordinates|imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": "640",
        "iiextmetadatafilter": "Artist|LicenseShortName|ImageDescription|ObjectName",
    }
    pages, cont = [], {}
    for _ in range(10):  # up to 500 files per term
        data = api({**params, **cont})
        pages += data.get("query", {}).get("pages", [])
        if "continue" not in data:
            break
        cont = data["continue"]
        time.sleep(1)
    return pages


def main():
    districts = load_districts()
    seen, feats = set(), []
    for term in SEARCHES:
        for p in search(term):
            if p.get("pageid") in seen or not p.get("coordinates") or not p.get("imageinfo"):
                continue
            seen.add(p["pageid"])
            c = p["coordinates"][0]
            lat, lon = c["lat"], c["lon"]
            if not (NEPAL[0] <= lon <= NEPAL[2] and NEPAL[1] <= lat <= NEPAL[3]):
                continue
            dist = district_of(lon, lat, districts)
            if not dist:
                continue
            ii = p["imageinfo"][0]
            meta = ii.get("extmetadata", {})
            title = p["title"].removeprefix("File:")
            caption = strip_html(meta.get("ObjectName", {}).get("value")) or re.sub(r"\.\w+$", "", title)
            desc = strip_html(meta.get("ImageDescription", {}).get("value"))
            text = f"{caption} {desc}"
            # The file name itself must say chautari; descriptions mention it too loosely.
            if not re.search(r"chautar|चौतार", title, re.I) or re.search(r"\.(png|svg|gif|tif|pdf)$", title, re.I):
                continue
            # Martin Chautari is an institute, and Chautara is also a town in Sindhupalchok.
            if re.search(r"martin.chautari|chautara,|chautara bazaa?r|chautara municipality", title, re.I):
                continue
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                "properties": {
                    "id": f"commons-{p['pageid']}",
                    "name": caption[:90],
                    "name_ne": "",
                    "kind": "chautari",
                    "status": "intact",
                    # Only trust strong words for the tree; "bar" alone is too common in captions.
                    "species": species_of({"name": re.sub(r"\\bbar\\b", "", text, flags=re.I)}),
                    "district": dist,
                    "verified": False,
                    "source": "commons",
                    "note": desc[:280],
                    "photo": ii.get("thumburl") or ii.get("url"),
                    "photo_page": ii.get("descriptionurl"),
                    "photo_credit": f"{strip_html(meta.get('Artist', {}).get('value'))[:60]} · {meta.get('LicenseShortName', {}).get('value', '')}".strip(" ·"),
                },
            })
        time.sleep(1)
    # Many photos are of the same spot: keep one pin per ~80 m, the first found.
    kept = []
    for f in feats:
        x, y = f["geometry"]["coordinates"]
        if all(((x - k["geometry"]["coordinates"][0]) * 98000) ** 2 + ((y - k["geometry"]["coordinates"][1]) * 110540) ** 2 > 80 ** 2 for k in kept):
            kept.append(f)
    feats = sorted(kept, key=lambda f: f["properties"]["id"])
    safe_write(OUT, {
        "type": "FeatureCollection",
        "metadata": {"source": "Wikimedia Commons (each photo under its own licence)", "fetched": date.today().isoformat(), "count": len(feats)},
        "features": feats,
    })
    print(f"Wrote {len(feats)} geotagged photos to {OUT.relative_to(ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
