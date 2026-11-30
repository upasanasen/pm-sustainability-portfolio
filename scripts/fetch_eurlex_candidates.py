#!/usr/bin/env python3
"""Pull recent EU legal acts from the public EUR-Lex CELLAR endpoint.

This does not update the map. It writes unverified candidates to
projects/esg-law-map/data/incoming/eurlex-candidates.json. A person checks
the title, date and URL, then copies a vetted record into data/laws.json.

The map itself only reads data/laws.json. Nothing in this script marks a
record as live.

Usage:
    python3 scripts/fetch_eurlex_candidates.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "projects" / "esg-law-map" / "data" / "incoming" / "eurlex-candidates.json"

# Titles are matched in the SPARQL endpoint. The list is intentionally
# narrow so the review queue stays about environmental and ESG instruments.
TERMS = (
    "sustainability",
    "climate",
    "deforestation",
    "due diligence",
    "carbon border",
    "taxonomy",
    "emission",
)

QUERY = """
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?celex ?date ?title
WHERE {
  ?work cdm:resource_legal_id_celex ?celex ;
        cdm:work_date_document ?date .
  ?expression cdm:expression_belongs_to_work ?work ;
              cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> ;
              cdm:expression_title ?title .
  FILTER (?date >= "%s"^^xsd:date)
  FILTER (STRSTARTS(STR(?celex), "3"))
  FILTER (
    CONTAINS(LCASE(STR(?title)), "sustainability") ||
    CONTAINS(LCASE(STR(?title)), "climate") ||
    CONTAINS(LCASE(STR(?title)), "deforestation") ||
    CONTAINS(LCASE(STR(?title)), "due diligence") ||
    CONTAINS(LCASE(STR(?title)), "carbon border") ||
    CONTAINS(LCASE(STR(?title)), "taxonomy") ||
    CONTAINS(LCASE(STR(?title)), "emission")
  )
}
LIMIT 40
"""


def since() -> str:
    today = datetime.now(timezone.utc).date()
    year = today.year if today.month > 3 else today.year - 1
    return f"{year}-01-01"


def fetch(date_from: str) -> list[dict]:
    query = QUERY % date_from
    payload = urllib.parse.urlencode({"query": query, "format": "application/sparql-results+json"}).encode()
    request = urllib.request.Request(
        ENDPOINT,
        data=payload,
        headers={
            "Accept": "application/sparql-results+json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "pm-sustainability-portfolio-law-map/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        body = json.loads(response.read().decode())
    rows = []
    for binding in body.get("results", {}).get("bindings", []):
        celex = binding.get("celex", {}).get("value", "").strip()
        title = binding.get("title", {}).get("value", "").strip()
        date = binding.get("date", {}).get("value", "")[:10]
        if not celex or not title:
            continue
        rows.append(
            {
                "reviewStatus": "unverified",
                "layer": "laws",
                "celex": celex,
                "title": title,
                "date": date,
                "sourceUrl": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:" + urllib.parse.quote(celex),
                "note": "Candidate only. Do not copy into laws.json until the title, date and scope have been read on EUR-Lex.",
            }
        )
    rows.sort(key=lambda row: (row["date"], row["celex"]), reverse=True)
    unique = []
    seen = set()
    for row in rows:
        if row["celex"] in seen:
            continue
        seen.add(row["celex"])
        unique.append(row)
    return unique


def main() -> int:
    date_from = since()
    try:
        candidates = fetch(date_from)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as error:
        print(f"EUR-Lex query failed: {error}", file=sys.stderr)
        print("No candidate file was written. The curated laws.json was not touched.", file=sys.stderr)
        return 1
    document = {
        "source": "EUR-Lex CELLAR SPARQL",
        "endpoint": ENDPOINT,
        "queriedFrom": date_from,
        "checkedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "terms": list(TERMS),
        "warning": "These rows are unreviewed search hits. The map does not read this file.",
        "candidates": candidates,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(document, indent=2) + "\n")
    print(f"wrote {len(candidates)} unverified candidates to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
