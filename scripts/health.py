#!/usr/bin/env python3
"""Write data/status.json (shown on the site as "Checked <date>") and report stale sources.

Exit code 1 when any source has not refreshed for STALE_DAYS, so the workflow
can open a GitHub issue (which emails the repo owner). One bad day is normal
(public APIs blip); a week means something has really changed.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STALE_DAYS = 7
SOURCES = {"OpenStreetMap": "osm_seed.geojson", "Wikimedia Commons": "commons_photos.geojson"}

today = date.today()
report, stale = {}, []
for name, fn in SOURCES.items():
    try:
        meta = json.loads((ROOT / "data" / fn).read_text()).get("metadata", {})
        fetched = meta.get("fetched")
        age = (today - date.fromisoformat(fetched)).days if fetched else None
    except Exception:
        fetched, age, meta = None, None, {}
    report[name] = {"last_success": fetched, "count": meta.get("count", 0)}
    if age is None or age >= STALE_DAYS:
        stale.append(f"{name}: last successful update {fetched or 'never'}")

(ROOT / "data" / "status.json").write_text(json.dumps({"checked": today.isoformat(), "sources": report}, indent=1) + "\n")
out = os.environ.get("GITHUB_OUTPUT")
if out:
    with open(out, "a") as f:
        f.write("stale<<EOF\n" + "\n".join(stale) + "\nEOF\n")
print("\n".join(stale) or "All sources fresh.")
sys.exit(1 if stale else 0)
