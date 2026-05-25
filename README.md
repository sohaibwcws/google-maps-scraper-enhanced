# Google Maps Scraper (Enhanced)

Enhanced fork of [zohaibbashir/Google-Maps-Scrapper](https://github.com/zohaibbashir/Google-Maps-Scrapper) with anti-ban, persistent deduplication, email enrichment, and nationwide multi-area scraping.

**Maintained by:** Sohaib Khan
**Original author:** [Zohaib Bashir](https://github.com/zohaibbashir) — all credit for base scraper goes to him. Licensed under MIT (see [LICENSE](./LICENSE)).

---

## What's New in This Fork

| Feature | File | Purpose |
|---|---|---|
| Anti-ban hardening | `main.py` | Random user agents, viewport jitter, human-like pauses, cooldowns every 15 listings |
| Persistent dedup cache | `main.py` `--seen-file` | Skips already-scraped listings on re-runs (phone-normalized keys) |
| Nationwide zip-loop runner | `zip_runner.py` | Loops areas/zips, appends to master CSV, resumable |
| Dynamic zip resolver | `area_resolver.py` | Auto-fetches zip codes for any US city via Zippopotam.us (no API key) |
| Email enrichment | `enrich_emails.py` | Visits each business website + `/contact`, `/about` and extracts emails |

---

## Original Features (from upstream)

- Scrapes Google Maps listings: name, address, website, phone, reviews count + average, business type, hours, intro
- Detects in-store shopping, pickup, delivery flags
- CSV export

---

## Installation

```bash
git clone https://github.com/sohaibwcws/google-maps-scraper-enhanced.git
cd google-maps-scraper-enhanced

python3.12 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt
pip install httpx           # required for enrich_emails.py + area_resolver.py
playwright install chromium
```

> Use Python 3.12. Python 3.10 and below may also work; 3.14+ breaks pinned numpy/pandas.

---

## Usage

### 1. Single search (basic)

```bash
python main.py -s "roofing companies in houston tx" -t 50
```

Flags:
- `-s` / `--search` — search query
- `-t` / `--total` — max results (Google caps ~120 per query)
- `-o` / `--output` — output CSV (default `result.csv`)
- `--append` — append instead of overwrite
- `--seen-file` — JSON cache of seen listings to dedup across runs

### 2. Nationwide / multi-area

Resolve zips for any US city:

```bash
python area_resolver.py --state TX --city Houston -o areas.txt
# 193 zip codes written

python area_resolver.py --state CA --city "Los Angeles" -o areas.txt
python area_resolver.py --state NY --city "New York" -o areas.txt
```

Multi-city per state:

```bash
cat > cities.txt <<EOF
Houston
Dallas
Austin
San Antonio
EOF

python area_resolver.py --state TX --cities-file cities.txt -o areas.txt
```

Then loop the scraper:

```bash
python zip_runner.py \
  --template "roofing companies in {area}" \
  --areas-file areas.txt \
  -t 120 \
  -o master.csv \
  --seen-file seen.json
```

`zip_runner.py` flags:
- `--template` — search template, `{area}` is replaced per zip
- `--areas-file` — list of zips/areas
- `-t` — per-area cap
- `--seen-file` — persistent dedup cache (survives across runs)
- `--min-pause` / `--max-pause` — jitter between searches (default 45–120s)
- `--start-at N` — resume at index N if interrupted

### 3. Email enrichment

```bash
python enrich_emails.py -i master.csv -o master_with_emails.csv
```

Visits each `website` field + common contact paths and regex-extracts emails. Filters generic placeholders (noreply, user@, godaddy.com, etc.).

---

## Dedup Logic

Listings are keyed by:
1. **Normalized phone number** (digits only) — handles `(555) 123-4567` vs `555-123-4567` as same
2. **Fallback** — lowercase `name + address` if phone missing

Cache stored in `--seen-file` (JSON). Persists across runs. To start fresh, delete the file.

---

## Anti-Ban Tactics

Built into `main.py` and `zip_runner.py`:
- Random user agent per session (4 variants)
- Random viewport (1280/1366/1440/1536 × 720/800/900)
- `slow_mo` 80–180ms between Playwright actions
- Human-like pauses (1.5–4.2s) between listing visits
- Cooldown 8–15s every 15 listings
- 45–120s random pause between search areas
- Stagnant-scroll detection (waits 3 cycles before declaring done)

**Recommended:**
- Don't run more than 2–3 sessions per hour from same IP
- Vary search queries
- If blocked, wait 1–2 hours; consider VPN/proxy rotation

---

## Output Schema

CSV columns:
- `name`, `address`, `website`, `phone_number`
- `reviews_count`, `reviews_average`
- `store_shopping`, `in_store_pickup`, `store_delivery`
- `place_type`, `opens_at`, `introduction`
- `emails` (added by `enrich_emails.py`)

---

## Notes

- Visible browser window (not headless) — required for Google Maps to render listings reliably
- Google Maps DOM may change without notice. If XPaths break, update them in `main.py`
- Scraping Google Maps violates Google's ToS. Use at your own risk. This repo is provided for educational and personal-research purposes.

---

## License

MIT — see [LICENSE](./LICENSE)

Copyright (c) 2023 Zohaib Bashir (original author)
Modifications © 2026 Sohaib Khan

---

## Original Author

<a href="https://www.upwork.com/freelancers/~01dbb4d47d167c2d43" target="_blank">
<img src=https://img.shields.io/badge/Upwork-6FDA44?&style=for-the-badge&logo=medium&logoColor=white alt=upwork style="margin-bottom: 5px;" />
</a>

<a href="https://www.linkedin.com/in/zohaibbashir" target="_blank">
<img src="https://img.shields.io/badge/LinkedIn-0077B5?&style=for-the-badge&logo=linkedin&logoColor=white" alt="linkedin" style="margin-bottom: 5px;" />
</a>
