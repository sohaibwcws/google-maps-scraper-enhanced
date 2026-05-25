"""Loop search across multiple areas/zips, append to one master CSV, dedupe across runs."""
import argparse
import logging
import random
import subprocess
import sys
import time
from pathlib import Path


def run_one(query: str, total: int, output: str, seen_file: str) -> int:
    cmd = [
        sys.executable, "main.py",
        "-s", query,
        "-t", str(total),
        "-o", output,
        "--append",
        "--seen-file", seen_file,
    ]
    logging.info("RUN: %s", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=Path(__file__).parent)
    return proc.returncode


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--template", required=True, help='Search template with {area}, e.g. "roofing companies in {area}"')
    p.add_argument("--areas-file", required=True, help="File with one area/zip per line")
    p.add_argument("-t", "--total", type=int, default=120, help="Per-area cap (Google maxes ~120)")
    p.add_argument("-o", "--output", default="master.csv")
    p.add_argument("--seen-file", default="seen.json")
    p.add_argument("--min-pause", type=float, default=45.0, help="Min seconds between searches")
    p.add_argument("--max-pause", type=float, default=120.0, help="Max seconds between searches")
    p.add_argument("--start-at", type=int, default=0, help="Resume index (0-based) if interrupted")
    a = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    areas = [ln.strip() for ln in Path(a.areas_file).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    logging.info("Loaded %d areas. Starting at %d", len(areas), a.start_at)

    for idx, area in enumerate(areas[a.start_at:], start=a.start_at):
        query = a.template.format(area=area)
        logging.info("[%d/%d] %s", idx + 1, len(areas), query)
        rc = run_one(query, a.total, a.output, a.seen_file)
        if rc != 0:
            logging.warning("main.py exit code %d for area %s", rc, area)
        if idx < len(areas) - 1:
            pause = random.uniform(a.min_pause, a.max_pause)
            logging.info("Sleeping %.1fs before next area", pause)
            time.sleep(pause)


if __name__ == "__main__":
    main()
