#!/usr/bin/env python3
"""Build the static world map used by the ESG law map.

Source: Natural Earth 1:110m admin-0 countries, via the public-domain
GeoJSON mirror maintained by martynafford. The map page does not fetch
this file at runtime. Re-run this script only when you want to refresh
the committed SVG.

Singapore and Malta are smaller than the 110m coastline can show, so
they are added as markers at their geographic centres.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

GEOJSON_URL = (
    "https://raw.githubusercontent.com/martynafford/natural-earth-geojson/"
    "master/110m/cultural/ne_110m_admin_0_countries.json"
)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "projects" / "esg-law-map" / "world.svg"
CACHE = Path("/tmp/ne_110m_admin_0_countries.json")

W, H = 1000, 500
LAT_N, LAT_S = 84, -58
MARKERS = [
    ("SGP", "Singapore", 103.82, 1.35),
    ("MLT", "Malta", 14.51, 35.94),
]


def project(lon: float, lat: float) -> tuple[float, float]:
    x = (lon + 180) / 360 * W
    y = (LAT_N - lat) / (LAT_N - LAT_S) * H
    return x, y


def rings(geom: dict) -> list:
    kind = geom["type"]
    coords = geom["coordinates"]
    if kind == "Polygon":
        return coords
    if kind == "MultiPolygon":
        return [ring for poly in coords for ring in poly]
    return []


def path_for(geom: dict) -> str:
    parts = []
    for ring in rings(geom):
        if len(ring) < 3:
            continue
        cmds = []
        for i, pt in enumerate(ring):
            x, y = project(pt[0], pt[1])
            cmds.append(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}")
        cmds.append("Z")
        parts.append("".join(cmds))
    return "".join(parts)


def esc(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def load_geojson() -> dict:
    if not CACHE.exists():
        urllib.request.urlretrieve(GEOJSON_URL, CACHE)
    return json.loads(CACHE.read_text())


def main() -> None:
    data = load_geojson()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500" role="img" aria-labelledby="mapTitle mapDesc">',
        '<title id="mapTitle">World map of environmental and ESG laws</title>',
        '<desc id="mapDesc">Simplified public-domain country boundaries. Highlighted countries have a curated law entry.</desc>',
        '<rect width="1000" height="500" fill="#e7eef2"/>',
        '<g id="countries" fill="#e6ece7" stroke="#ffffff" stroke-width="0.6" stroke-linejoin="round">',
    ]
    for feature in data["features"]:
        props = feature["properties"]
        iso3 = props.get("ADM0_A3") or ""
        if not iso3 or iso3 == "ATA":
            continue
        d = path_for(feature["geometry"])
        if not d:
            continue
        name = props.get("NAME") or iso3
        lines.append(
            f'<path id="c-{esc(iso3)}" data-iso3="{esc(iso3)}" data-name="{esc(name)}" d="{d}"><title>{esc(name)}</title></path>'
        )
    lines.append("</g>")
    lines.append('<g id="markers" fill="#2f5d4a" stroke="#ffffff" stroke-width="1.5">')
    for iso3, name, lon, lat in MARKERS:
        x, y = project(lon, lat)
        lines.append(
            f'<circle id="c-{iso3}" data-iso3="{iso3}" data-name="{name}" cx="{x:.1f}" cy="{y:.1f}" r="7"><title>{name}</title></circle>'
        )
    lines.append("</g></svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
