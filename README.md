# Journalist Safety Monitor (Common Crawl News + GDELT)

Monitors journalist-safety incidents (killings, detentions, attacks, threats,
censorship) from three sources feeding the same validator and database:
[Common Crawl News (CC-NEWS)](https://commoncrawl.org/), RSS feeds, and
GDELT's keyword search. Started as a CC-NEWS-only parallel approach to the
GDELT-based [journalist-safety-monitor](https://github.com/nunocalaim/journalist-safety-monitor)
repo; as of 2026-09-01, GDELT is a third collector here too, so this repo
combines both approaches rather than just comparing them.

See [PLAN.md](PLAN.md) for the full design history and a dated log of every
major decision, including the comparison that led to combining the two.

## Start here: the data

![Last updated](https://img.shields.io/github/last-commit/nunocalaim/journalist-safety-monitor-ccnews/main?path=data%2Fexports&label=last%20updated)
&nbsp; **Last manual quality check:** 9 December 2026

**The incident dataset is
[`data/exports/incidents_full.csv`](data/exports/incidents_full.csv).**
It is updated automatically several times a day: the pipeline collects news
articles from CC-NEWS, RSS feeds and GDELT, and a rule-based validator keeps
the ones that report harm to a journalist, media worker or outlet. Rolling
windows of the same data are in `incidents_10d.csv`, `incidents_30d.csv` and
`incidents_180d.csv`.

On top of the automatic validation, the incidents are periodically checked
by hand as an additional quality-control step: false positives are removed
(and never re-added by later runs), and wrong incident types are corrected.
The `manually_reviewed_on` column shows when an incident passed this check;
it is empty for incidents collected since the last check, which have been
validated automatically only.
[`incidents_reviewed.csv`](data/exports/incidents_reviewed.csv) holds just
the incidents that have passed it.

The quality-check criteria, and the decision and reason for every checked
incident, are in [`data/manual_review/`](data/manual_review/README.md).
Incidents are counted per article (to show how much coverage each received);
the `event_id` column groups articles that report the same incident, for
counting distinct incidents.

Comparisons with other monitors are in [`analysis/`](analysis/), starting
with [journalists killed in 2026 vs CPJ, RSF and UNESCO](analysis/killings_2026/README.md).
A summary of the project's [strengths and current weaknesses](analysis/PROJECT_ASSESSMENT.md)
is kept alongside.

## Suggest a news source or RSS feed

To propose a news website or an RSS feed the monitor should check
regularly, open an issue with the
[**Suggest a news source or RSS feed**](https://github.com/nunocalaim/journalist-safety-monitor-ccnews/issues/new?template=suggest-source.yml)
form (a free GitHub account is needed). Give the site's address, its
country and the type of outlet. A feed address is optional, and can also be
an extra feed for a site that is already monitored (for example a section
feed about press freedom): a site can have several feeds.

Within a few minutes an automatic check comments on the issue with the
result:

- if a feed was given: whether it works and is new, in which case it is
  proposed even for a site already monitored, or one previously listed as
  unreachable;
- whether the site is already monitored, or already known to be
  unreachable;
- whether it can be read through Common Crawl News (it allows Common
  Crawl's crawler) or through a working RSS/Atom feed;
- the exact entry to add to `config.yaml`.

A maintainer then adds the entry. Nothing is added to the configuration
automatically. Sites that block crawlers and have no feed can't be
monitored directly, but their articles may still be found through the GDELT
keyword search.

Maintainers can run the same check locally:
`python3 scripts/discover_sources.py www.example.com:MX`.

## How the three sources differ

- **CC-NEWS** (`ccnews_collector.py`) has no keyword or domain search API —
  every WARC file has to be downloaded and scanned. Streams and filters WARC
  files by a curated domain allowlist (`config.yaml`'s `ccnews_domains`),
  extracts article text from the raw HTML with `trafilatura`.
- **RSS** (`rss_collector.py`) polls feeds for outlets that block CCBot in
  `robots.txt` but publish a public feed instead.
- **GDELT** (`gdelt_collector.py`) runs keyword/proximity queries against
  GDELT's DOC 2.0 API (public, no key needed) — broad reach across sources
  neither of the above track, but the API only ever returns a title, no body
  text, so this collector fetches each hit's full article page itself before
  validating (falling back to GDELT's title if that fetch fails).

All three feed into `incident_validator.py` — a rule-based validator
supporting English, Spanish, Portuguese, Italian, French, Russian, Turkish
and (since 2026-12-09) Arabic — and the same `data/incidents.db`.

## Status

Live: a GitHub Actions workflow (`.github/workflows/monitor.yml`) runs the
pipeline on a schedule, shards CC-NEWS WARC files and GDELT queries across
runs, and commits results (`data/incidents.db`, `data/exports/`, `reports/`)
back to the repo automatically. 306 CC-NEWS/RSS sources across 59 countries,
plus whatever GDELT's live search independently turns up.

## Where the results are

- **`data/incidents.db`** — the source of truth: just the `incidents` table
  (validated incidents) plus small metadata tables. Stays small (~1MB).
- **`data/candidates/candidates_YYYY-MM/`** — one directory per month, each
  holding many small JSONL fragments (one per pipeline run) that together
  make up `article_candidates` (everything the validator examined but
  didn't confirm — kept so false-negative rate can be reviewed). Replaced
  the original single-file-per-month SQLite design on 2026-10-12: Git LFS
  can't diff a binary file, so every insert into that growing file
  re-uploaded (and the next run re-downloaded) the WHOLE file as a new
  object, all month long — the dominant driver behind repeated Git LFS
  storage *and* bandwidth quota exhaustion. A fragment is written once and
  never touched again, so there's nothing to re-upload, and it's small
  enough to stay out of Git LFS entirely. Months from before 2026-10-12
  are still single `candidates_YYYY-MM.db` files, left in place as closed,
  read-only history rather than migrated. See PLAN.md's 2026-10-12 (21)
  entry for the full story. `IncidentDatabase` merges both formats
  transparently for candidate exports/lookups — nothing else needs to know
  about the split.
- **`data/exports/incidents_full.csv`** and `incidents_{10d,30d,180d}.csv` —
  the incident dataset (see "Start here" above); `manually_reviewed_on`
  marks the incidents that have passed the manual quality check;
  validated incidents as flat CSV, full history plus rolling windows. Only
  written once there's at least one validated incident to export.
- **`data/exports/candidates_full.csv`** / `candidates_10d.csv` — borderline
  articles for reviewing validator recall, not the headline results.
  `candidates_full.csv` needs every month's file pulled locally to actually
  be complete — the scheduled workflow only does that on the day's first
  run (see `monitor.yml`), passing `--skip-full-candidates-export` on the
  others so a partial export never gets committed mislabeled as "full".
- **`reports/report_YYYY-MM-DD.md`** — one human-readable summary per day the
  pipeline ran.
- **`data/exports/incidents_reviewed.csv`** — the subset of incidents that
  have already passed the manual quality check.
- **`data/manual_review/`** — the manual quality check: `reviews.csv`
  records a dated keep/retype/remove decision per incident URL, and its
  `README.md` holds the criteria and history. URLs marked "remove" are never
  re-inserted by later runs. Each check only needs to cover incidents whose
  URL isn't in `reviews.csv` yet.

## Running it locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# One collection + validation pass, writes to data/incidents.db and
# regenerates reports/exports:
python3 journalist_safety_monitor.py

# Preview without writing anything:
python3 journalist_safety_monitor.py --dry-run --max-articles 200
```

### Recompiling exports on demand

`scripts/export_reports.py` regenerates every file in `data/exports/`
(validated incidents and candidates, every rolling window) from whatever's
already in `data/incidents.db` and `data/candidates/`, without running a
collection cycle. For a quick, fully up-to-date compile — checking the
current numbers, pulling a figure for a presentation — between scheduled
runs:

```bash
python3 scripts/export_reports.py
```

Needs the real data materialized locally first, not Git LFS pointer stubs
— run `git lfs pull` first if you've just cloned or pulled without it.

### Historical backfill

`scripts/backfill_ccnews.py` replays historical CC-NEWS WARC files through
the *current* collector + validator, rather than re-querying anything live —
useful after language/validator/domain-list improvements, to pick up
incidents the pipeline would have missed before those changes landed. RSS has
no historical archive, so this only covers `source: ccnews` domains.

Meant to run locally, not via GitHub Actions — a multi-month backfill is an
hours-to-a-day-scale job. It's resumable (safe to interrupt and rerun) and
retries transient network failures automatically:

```bash
# Preview first, no writes:
python3 scripts/backfill_ccnews.py --days-back 90 --dry-run --max-files 3

# The real run, in the background so it survives closing the terminal:
nohup python3 scripts/backfill_ccnews.py --days-back 90 > backfill.log 2>&1 &
tail -f backfill.log   # watch progress
```

Running it only updates your **local** `data/incidents.db` — nothing commits
or pushes automatically (that's the point of not using Actions for this).
Once a run finishes, push the result yourself so it becomes part of the
shared dataset:

```bash
git add data/incidents.db data/ccnews_backfill_state.json
git commit -m "Backfill historical CC-NEWS incidents"
git push
```

### Merging in another repo's historical data

`scripts/merge_gdelt_backlog.py` re-validates another journalist-safety-monitor
instance's already-collected data (e.g. `RoyKrovel/journalist-safety-monitor`'s
GDELT backlog) against this repo's *current* validator and merges whatever
confirms into `data/incidents.db` — the committed version of the one-off
analysis described in PLAN.md's 2026-08-26 comparison update. Reads the other
repo's database directly and read-only; never writes to it.

```bash
# Preview first, no writes (defaults to ../Roy/journalist-safety-monitor):
python3 scripts/merge_gdelt_backlog.py --dry-run

# The real run:
python3 scripts/merge_gdelt_backlog.py

# Against a different source database:
python3 scripts/merge_gdelt_backlog.py --source-db /path/to/other/incidents.db
```

Only exact-URL duplicates are skipped automatically — near-duplicate stories
covering the same event from different URLs are not deduplicated. See the
script's own docstring and PLAN.md for why.

### Adding new sources

`scripts/discover_sources.py` classifies candidate domains — checks for a
CCBot block in `robots.txt`, auto-discovers an RSS/Atom feed, and validates it
parses — then prints `config.yaml`-ready entries:

```bash
python3 scripts/discover_sources.py www.example.com:MX
python3 scripts/discover_sources.py --input scripts/candidate_domains.txt
```

## Tests

```bash
python3 -m pytest tests/ -v
```
