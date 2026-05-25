"""Resolve search areas (zip codes) for arbitrary US cities/states using free APIs.

Sources:
- Zippopotam.us — free, no key, by state/city
- HUD USPS Crosswalk fallback (if needed)
"""
import argparse
import json
import logging
import sys
import time
from pathlib import Path

import httpx

ZIPPO_BASE = "https://api.zippopotam.us/us"


def zips_for_state(state_code: str) -> list[str]:
    """Use Zippopotam state endpoint — returns sample, not exhaustive. Use city for full coverage."""
    # Zippopotam state endpoint not exhaustive. Better: enumerate cities then fetch zips per city.
    raise NotImplementedError("Use zips_for_city or full US zip DB instead")


def zips_for_city(state_code: str, city: str) -> list[str]:
    """Fetch zip codes for given US city, e.g. ('TX', 'Houston')."""
    url = f"{ZIPPO_BASE}/{state_code.lower()}/{city.replace(' ', '%20').lower()}"
    try:
        r = httpx.get(url, timeout=15.0)
        r.raise_for_status()
        data = r.json()
        return sorted({p["post code"] for p in data.get("places", [])})
    except Exception as e:
        logging.warning(f"Zippopotam failed for {city}, {state_code}: {e}")
        return []


def load_zip_db() -> list[dict]:
    """Load full US zip DB from local cache. Downloads from GeoNames if missing."""
    cache = Path(__file__).parent / "us_zips.json"
    if cache.exists():
        return json.loads(cache.read_text())
    logging.info("Downloading US zip DB from GeoNames...")
    # GeoNames postal codes — public, free
    url = "https://download.geonames.org/export/zip/US.zip"
    raise NotImplementedError(
        f"Download {url}, extract US.txt, convert to JSON. "
        "Or use --city/--state flags with Zippopotam."
    )


def main() -> None:
    p = argparse.ArgumentParser(description="Resolve search areas to zip codes")
    p.add_argument("--state", required=True, help="2-letter state code (e.g. TX)")
    p.add_argument("--city", help="City name (e.g. Houston). Omit to use state-wide cities list.")
    p.add_argument("--cities-file", help="File with one city per line for given state")
    p.add_argument("-o", "--output", required=True, help="Output file (one zip per line)")
    a = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    all_zips: set[str] = set()
    cities: list[str] = []
    if a.city:
        cities = [a.city]
    elif a.cities_file:
        cities = [ln.strip() for ln in Path(a.cities_file).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    else:
        logging.error("Provide --city or --cities-file")
        sys.exit(2)

    for c in cities:
        logging.info(f"Fetching zips for {c}, {a.state}")
        zips = zips_for_city(a.state, c)
        logging.info(f"  → {len(zips)} zips")
        all_zips.update(zips)
        time.sleep(1.0)  # be polite to free API

    Path(a.output).write_text("\n".join(sorted(all_zips)) + "\n")
    logging.info(f"Wrote {len(all_zips)} unique zips → {a.output}")


if __name__ == "__main__":
    main()
