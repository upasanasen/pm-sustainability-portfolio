# ESG law map

An interactive world map of environmental and ESG laws for sustainability teams. It sits with the other portfolio pieces at `projects/esg-law-map/` and is linked from the homepage navigation and the selected-work list.

## What the page does

- Twenty-nine jurisdictions. The first set is the European Union, the United States, the United Kingdom, India, China, Japan, Australia, Canada, Brazil, Germany, France, Singapore and South Africa. A second set adds New Zealand, Switzerland, Norway, South Korea, Taiwan, Spain, Italy, Mexico, Chile, Colombia, Indonesia, Malaysia, Vietnam, the United Arab Emirates, Kenya and Nigeria.
- A country, or the European Union control, opens a panel. Each record has a plain-language summary (what changed, who it affects, the key deadline), a date, a status, and a link to the official source.
- Countries with an update on or after 1 January 2024 are drawn in dark green. European Union law highlights the member states.
- A gold outline marks laws whose `updatedAt` is later than the last visit stored in `localStorage` (`esg-law-map:lastVisit`). The first visit on a browser flags nothing.
- The free view is the headline and the short summary. Breakdown, obligations and history sit behind a Pro teaser. Nothing is charged and there is no account.
- Two further layers, corporate sustainability news and startups, are visible as “coming soon” toggles. Every record has a `layer` field so those layers can be added in the same file.

## What the data is

`data/laws.json` is a curated snapshot dated 30 November 2026. It is not a live feed. Names, dates and thresholds were taken from the official texts linked on each record. If a figure was not on that text, it was left out. The page is not legal advice. National transposition, and later amendments, can change who is actually in scope.

The second set uses the official statute pages linked on each new record, including legislation.govt.nz, Fedlex, Lovdata, the Korea Legislation Research Institute, Taiwan’s Ministry of Environment, the Spanish BOE, the Italian Official Gazette, Chile’s Library of Congress, Indonesia’s Audit Board, the Securities Commission Malaysia, Vietnam’s environmental ministry, the UAE legislation portal, and Kenya Law.

Primary sources used for the first set:

- EUR-Lex, for the CSRD, CSDDD, EU Deforestation Regulation and CBAM, including the 2025 and 2026 amending acts.
- California Legislative Information, CARB and the Ninth Circuit opinion in *Chamber of Commerce v. Sanchez* (9 November 2026), for SB 253 and SB 261.
- The FCA (PS23/16 and FG24/3) and legislation.gov.uk / GOV.UK, for the UK anti-greenwashing rule and biodiversity net gain.
- SEBI’s circular of 28 March 2025, and Gazette S.O. 2825(E), for India.
- The Chinese State Council and Ministry of Finance notice Cai Kuai [2024] No. 17.
- The SSBJ note of 5 March 2025, the FSA working-group roadmap of 17 July 2025, METI’s emissions-trading page, and the National Diet Library record of Act No. 52 of 2025.
- The Australian Federal Register of Legislation and ASIC’s 24-205MR.
- Justice Laws, for Canada’s supply-chain statute.
- Planalto, for Brazil’s Law No. 15.042.
- Gesetze im Internet and the Federal Environment Ministry, for the German LkSG.
- Légifrance, for Ordonnance n° 2023-1142.
- Singapore’s National Environment Agency and Singapore Statutes Online, for the carbon tax.
- South African Government, for the Climate Change Act 22 of 2024 and Proclamation 251 of 2025.

The United States entries are California statutes. They are labelled as such. They are not federal rules.

## How to open it locally

From the repository root:

```bash
python3 -m http.server 8080
```

Then open `http://localhost:8080/projects/esg-law-map/`. Fetching the JSON and the map SVG needs a local server. Opening the HTML file directly will not load them.

Check the data file with:

```bash
python3 scripts/validate_laws.py
```

There is no separate JavaScript bundler or lint package in this repository. That script is the check for this feature.

## How updates work

The map reads only `data/laws.json`.

`scripts/fetch_eurlex_candidates.py` queries the public EUR-Lex CELLAR SPARQL endpoint for recent English titles that mention sustainability, climate, deforestation, due diligence, the carbon border, taxonomy or emissions. It writes unverified rows to `data/incoming/eurlex-candidates.json`. It does not edit `laws.json`.

`.github/workflows/esg-law-updates.yml` runs that script on Monday mornings and on demand, and commits the candidate file only. A person still has to read the act on EUR-Lex and copy a checked record into `laws.json`.

To add a law by hand, append an object to `items` with `layer` set to `"laws"`, a `jurisdictionId` from `jurisdictions`, an `updatedAt` of `YYYY-MM-DD`, and at least one `https` source. Set `updatedAt` to the date the legal position last changed. Visitors whose last visit is earlier than that date will see the “new” mark.

## Plugging in a live source later

Keep `laws.json` as the file the page renders. Point a new fetcher at the same `data/incoming/` folder, still with `reviewStatus: "unverified"`, and promote rows only after a person has opened the official text. Public feeds that fit the same shape:

- EUR-Lex is already wired, through CELLAR.
- US Federal Register API: `https://www.federalregister.gov/api/v1/documents.json`
- legislation.gov.uk Atom feeds, for new UK instruments.
- legislation.gov.au, for new Commonwealth Acts.

Do not write those feeds straight onto the map. A search hit is not a checked summary.
