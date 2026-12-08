# Chautari Atlas · चौतारी एटलस

A living, open map of Nepal's **chautaris**: the raised stone resting platforms built around bar (*Ficus benghalensis*) and pipal (*Ficus religiosa*) trees. It shows which are **intact**, **threatened** or **cut down**, so their loss to road widening and neglect can be seen and, where possible, prevented.

Live at **https://nareshkhanal.com.np/chautari-atlas/** (GitHub Pages, served under the custom domain of `Nishani53.github.io`).

## How it works

- Static site, no build step: `index.html`, `assets/`, `data/`. Leaflet 1.9.4 and Leaflet.markercluster 1.5.3 are vendored in `assets/vendor/`.
- Basemaps: OpenStreetMap, Esri World Imagery, or plain district outlines.
- Pins load from two files and are merged:
  - `data/chautaris.geojson`: community and field-verified pins (curated).
  - `data/osm_seed.geojson`: points pulled from OpenStreetMap by `scripts/fetch_osm.py`.
  - `data/commons_photos.geojson`: geotagged chautari photos from Wikimedia Commons (`scripts/fetch_commons.py`). A photo within 80 m of a pin is shown on that pin.
  - If both are empty the map shows `data/demo.geojson` with a clear "sample pins" banner.
- `.github/workflows/daily-refresh.yml` runs both imports every day at 00:17 UTC (and on demand from the Actions tab) and commits any changes. Pages redeploys on each commit, so the site updates itself with no manual work.

## Pin schema (GeoJSON Point properties)

| field | values |
|---|---|
| `id` | unique string (`osm-n123`, `c-0001`, …) |
| `name`, `name_ne` | English / Nepali name, may be empty |
| `kind` | `chautari` or `tree_candidate` (a mapped bar/pipal tree not yet confirmed as a chautari) |
| `status` | `intact`, `threatened`, `cut_down` |
| `species` | `bar_pipal`, `pipal`, `bar`, `unknown` |
| `district` | one of the 77 districts |
| `verified` | `true` once someone has visited and photographed it |
| `source` | `osm`, `community`, `demo` |
| `osm_url`, `note` | optional |

## Run locally

```sh
python3 scripts/fetch_osm.py      # refresh OSM points (needs internet)
python3 scripts/fetch_commons.py  # refresh Commons photos
python3 -m http.server 8000       # then open http://localhost:8000
```

## Roadmap

1. **Week 1** – map, filters, daily OSM and Commons import (this release).
2. **Week 2** – "Add a chautari / report a loss" form with location, status, tree, village, story and photo, moderated before publishing.
3. **Week 3** – seed 50–100 field-verified pins and launch to forestry, trekking and diaspora groups.

## Data and licences

- OpenStreetMap data © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/).
- District outlines from [nepal-geojson](https://github.com/aashishmanandhar/nepal-geojson) (MIT), simplified.
- Esri World Imagery © Esri, Maxar, Earthstar Geographics.
- Code: MIT.
