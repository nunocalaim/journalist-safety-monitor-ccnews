#!/usr/bin/env python3
"""
Downloads the lists of journalists killed in a given year from three
external monitors and writes one CSV per source into
analysis/killings_<year>/:

- CPJ (Committee to Protect Journalists): the CSV behind the "Download"
  button of cpj.org/data/killed (full database; filtered to the year here).
- RSF (Reporters Without Borders) Barometer: rsf.org/en/barometer, fetched
  per country, because the page loads each country's names separately.
- UNESCO Observatory of Killed Journalists: the open dataset fej001 on
  data.unesco.org.

These are the three lists used in analysis/killings_<year>/README.md. All
three sites can change their pages without notice; if a parser returns 0
rows, check the site by hand.

Usage:
    python3 scripts/fetch_external_killed.py --year 2026
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import io
import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
HEADERS = {"User-Agent": "Mozilla/5.0 (research; journalist-safety-monitor)"}
FIELDS = ["name", "date", "country", "outlet", "details", "retrieved_on"]


def fetch_cpj(year: int) -> list[dict]:
    url = "https://cpj.org/wp-json/cpj-datamanager/v1/people_list"
    params = {"status": "Killed", "limit": -1, "export": "csv", "sortBy": "date"}
    resp = requests.get(url, params=params, headers=HEADERS, timeout=120)
    resp.raise_for_status()
    rows = []
    for r in csv.DictReader(io.StringIO(resp.text)):
        if not r.get("Date", "").endswith(str(year)):
            continue
        date = dt.datetime.strptime(r["Date"], "%B %d, %Y").strftime("%Y-%m-%d")
        motive = (
            "confirmed" if r.get("Confirmed as work-related") == "Yes"
            else "suspected" if r.get("Suspected as work-related") == "Yes"
            else "unconfirmed"
        )
        rows.append(dict(
            name=r["Name"], date=date, country=r["Country"], outlet=r.get("Organization", ""),
            details=f"{r.get('Journalist or Media Worker', '')}; motive {motive}; {r.get('Type of Death', '')}",
        ))
    return rows


def fetch_rsf(year: int) -> list[dict]:
    base = "https://rsf.org"
    query = f"type%5B0%5D=tue&annee_start={year}&annee_end={year}"
    page = requests.get(f"{base}/en/barometer?{query}", headers=HEADERS, timeout=60).text
    countries = re.findall(r'href="(/en/barometre/update/\d+\?[^"]*)"[^>]*>\s*([^<]+?)\s*<', page)
    rows = []
    for href, label in countries:
        country = re.sub(r"\s*\(\d+\)$", "", html.unescape(label))
        body = requests.get(base + html.unescape(href), headers=HEADERS, timeout=60).text
        try:
            body = " ".join(c.get("data", "") for c in json.loads(body) if isinstance(c, dict) and isinstance(c.get("data"), str))
        except ValueError:
            pass
        lines = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", body)).split("\n") if l.strip()]
        buf: list[str] = []
        for line in lines:
            if re.fullmatch(r"\d{2}/\d{2}/\d{4}", line):
                d, m, y = line.split("/")
                rec = [x for x in buf if x != "Killed"]
                if rec:
                    rows.append(dict(
                        name=" ".join(rec[:2]), date=f"{y}-{m}-{d}", country=country,
                        outlet=rec[2] if len(rec) > 2 else "", details="; ".join(rec[3:]),
                    ))
                buf = []
            else:
                buf.append(line)
        time.sleep(1)
    return rows


def fetch_unesco(year: int) -> list[dict]:
    url = "https://data.unesco.org/api/explore/v2.1/catalog/datasets/fej001/exports/csv"
    resp = requests.get(url, params={"delimiter": ","}, headers=HEADERS, timeout=120)
    resp.raise_for_status()
    rows = []
    for r in csv.DictReader(io.StringIO(resp.content.decode("utf-8-sig"))):
        if not r.get("date", "").startswith(str(year)):
            continue
        rows.append(dict(
            name=r["title_en"], date=r["date"], country=r.get("country_title_en", ""),
            outlet=r.get("media", ""), details=f"{r.get('staff', '')}; {r.get('local', '')}; enquiry: {r.get('enquiry_status', '')}",
        ))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, default=dt.date.today().year)
    args = parser.parse_args()
    out_dir = ROOT / "analysis" / f"killings_{args.year}"
    out_dir.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    for name, fetch in (("cpj", fetch_cpj), ("rsf", fetch_rsf), ("unesco", fetch_unesco)):
        rows = sorted(fetch(args.year), key=lambda r: r["date"])
        path = out_dir / f"{name}_killed_{args.year}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for r in rows:
                writer.writerow({**r, "retrieved_on": today})
        print(f"{name}: {len(rows)} killed in {args.year} -> {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
