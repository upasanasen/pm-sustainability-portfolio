#!/usr/bin/env python3
"""Check the curated law file and the map page that reads it.

This is the project's check. The site is static HTML, so there is no
separate bundler or ESLint config. Run from the repository root:

    python3 scripts/validate_laws.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "esg-law-map" / "data" / "laws.json"
SVG = ROOT / "projects" / "esg-law-map" / "world.svg"
PAGE = ROOT / "projects" / "esg-law-map" / "index.html"
APP = ROOT / "projects" / "esg-law-map" / "app.js"
CSS = ROOT / "projects" / "esg-law-map" / "styles.css"

REQUIRED_ITEM = (
    "id",
    "layer",
    "jurisdictionId",
    "name",
    "citation",
    "headline",
    "summary",
    "date",
    "dateLabel",
    "updatedAt",
    "status",
    "statusLabel",
    "sources",
    "detail",
)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO3 = re.compile(r"^[A-Z]{3}$")


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    for path in (DATA, SVG, PAGE, APP, CSS):
        if not path.exists():
            fail(errors, f"missing {path.relative_to(ROOT)}")
    if errors:
        print("\n".join(errors))
        return 1

    data = json.loads(DATA.read_text())
    layers = {layer["id"]: layer for layer in data.get("layers", [])}
    if "laws" not in layers or layers["laws"].get("status") != "available":
        fail(errors, "laws layer must be available")
    for layer in data.get("layers", []):
        if layer["id"] != "laws" and layer.get("status") != "coming_soon":
            fail(errors, f"layer {layer['id']} should be coming_soon until it has records")

    jurisdictions = {entry["id"]: entry for entry in data.get("jurisdictions", [])}
    if not 10 <= len(jurisdictions) <= 15:
        fail(errors, f"expected 10 to 15 jurisdictions, found {len(jurisdictions)}")
    if "eu" not in jurisdictions:
        fail(errors, "missing the European Union jurisdiction")

    svg_ids = set(re.findall(r'data-iso3="([A-Z]{3})"', SVG.read_text()))
    seen_ids: set[str] = set()
    for entry in jurisdictions.values():
        if entry["kind"] not in ("country", "supranational"):
            fail(errors, f"{entry['id']} has an unknown kind")
        for iso in entry.get("mapIds", []):
            if not ISO3.match(iso):
                fail(errors, f"{entry['id']} has a bad map id {iso}")
            elif iso not in svg_ids:
                fail(errors, f"{entry['id']} map id {iso} is not on the map")
        for related in entry.get("alsoSee", []):
            if related not in jurisdictions:
                fail(errors, f"{entry['id']} alsoSee {related} is missing")

    for item in data.get("items", []):
        for key in REQUIRED_ITEM:
            if key not in item or item[key] in ("", None, []):
                fail(errors, f"{item.get('id')} missing {key}")
        item_id = item.get("id", "")
        if item_id in seen_ids:
            fail(errors, f"duplicate id {item_id}")
        seen_ids.add(item_id)
        if item.get("layer") not in layers:
            fail(errors, f"{item_id} has an unknown layer")
        if item.get("jurisdictionId") not in jurisdictions:
            fail(errors, f"{item_id} has an unknown jurisdiction")
        for field in ("date", "updatedAt"):
            if not DATE.match(str(item.get(field, ""))):
                fail(errors, f"{item_id} {field} is not YYYY-MM-DD")
        if str(item.get("updatedAt", "")) < data.get("recentSince", ""):
            # Older instruments are allowed. They simply do not highlight the map.
            pass
        summary = item.get("summary", "")
        for phrase in ("What changed:", "Who it affects:", "Key deadline:"):
            if phrase not in summary:
                fail(errors, f"{item_id} summary is missing “{phrase}”")
        sources = item.get("sources") or []
        if not isinstance(sources, list) or not sources:
            fail(errors, f"{item_id} needs at least one source")
        for source in sources:
            url = source.get("url", "")
            if not url.startswith("https://"):
                fail(errors, f"{item_id} source is not https: {url}")
            if not source.get("label"):
                fail(errors, f"{item_id} source is missing a label")
        detail = item.get("detail") or {}
        if not detail.get("breakdown"):
            fail(errors, f"{item_id} detail.breakdown is empty")
        if not detail.get("obligations"):
            fail(errors, f"{item_id} detail.obligations is empty")
        for event in detail.get("history") or []:
            if not DATE.match(str(event.get("date", ""))):
                fail(errors, f"{item_id} history date is not YYYY-MM-DD")
            if not event.get("event"):
                fail(errors, f"{item_id} history event is empty")

    covered = {item["jurisdictionId"] for item in data.get("items", []) if item.get("layer") == "laws"}
    for entry_id, entry in jurisdictions.items():
        if entry_id not in covered:
            fail(errors, f"{entry_id} has no laws")

    page = PAGE.read_text()
    for needed in ("styles.css", "app.js", "data/laws.json", "world.svg", "localStorage"):
        blob = page + APP.read_text()
        if needed not in blob:
            fail(errors, f"page does not reference {needed}")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"ok: {len(data['items'])} laws, {len(jurisdictions)} jurisdictions, {len(svg_ids)} map shapes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
