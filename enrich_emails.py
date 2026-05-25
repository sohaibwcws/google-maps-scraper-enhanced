import argparse
import asyncio
import csv
import random
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
CONTACT_PATHS = ["", "contact", "contact-us", "contactus", "about", "about-us"]
BLOCK_DOMAINS = {"sentry.io", "wixpress.com", "example.com", "godaddy.com", "domain.com"}
BLOCK_PREFIXES = ("noreply", "no-reply", "donotreply", "wordpress@", "user@", "name@", "email@")

UAS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]


def clean_url(raw: str) -> str | None:
    if not raw or raw.strip() in {"", "nan"}:
        return None
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    return raw


def filter_emails(emails: set[str]) -> list[str]:
    out = []
    for e in emails:
        el = e.lower()
        if any(el.startswith(p) for p in BLOCK_PREFIXES):
            continue
        domain = el.split("@", 1)[1]
        if domain in BLOCK_DOMAINS:
            continue
        if el.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")):
            continue
        out.append(e)
    return sorted(set(out))


async def fetch(client: httpx.AsyncClient, url: str) -> str:
    try:
        r = await client.get(url, follow_redirects=True, timeout=15.0)
        if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
            return r.text
    except Exception:
        pass
    return ""


async def emails_for_site(client: httpx.AsyncClient, website: str) -> list[str]:
    base = clean_url(website)
    if not base:
        return []
    found: set[str] = set()
    parsed = urlparse(base)
    root = f"{parsed.scheme}://{parsed.netloc}"
    for path in CONTACT_PATHS:
        url = urljoin(root + "/", path)
        html = await fetch(client, url)
        if html:
            for m in EMAIL_RE.findall(html):
                found.add(m)
        await asyncio.sleep(random.uniform(0.4, 1.2))
        if len(found) >= 3:
            break
    return filter_emails(found)


async def run(in_path: Path, out_path: Path, concurrency: int) -> None:
    rows = list(csv.DictReader(in_path.open()))
    sem = asyncio.Semaphore(concurrency)
    headers = {"User-Agent": random.choice(UAS), "Accept": "text/html"}
    async with httpx.AsyncClient(headers=headers, http2=False) as client:
        async def worker(row: dict) -> dict:
            async with sem:
                emails = await emails_for_site(client, row.get("website", ""))
                row["emails"] = "; ".join(emails)
                print(f"[{row.get('name','')[:40]:40}] {len(emails)} email(s)")
                return row

        enriched = await asyncio.gather(*(worker(r) for r in rows))

    fieldnames = list(rows[0].keys()) if rows else []
    if "emails" not in fieldnames:
        fieldnames.append("emails")
    with out_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(enriched)
    print(f"\nWrote {len(enriched)} rows → {out_path}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("-i", "--input", default="result.csv")
    p.add_argument("-o", "--output", default="result_with_emails.csv")
    p.add_argument("-c", "--concurrency", type=int, default=5)
    a = p.parse_args()
    asyncio.run(run(Path(a.input), Path(a.output), a.concurrency))


if __name__ == "__main__":
    sys.exit(main())
