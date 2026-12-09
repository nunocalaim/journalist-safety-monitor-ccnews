import csv
import json
import sqlite3
from datetime import datetime, timedelta

from database import CANDIDATES_INDEX_SQL, CANDIDATES_TABLE_SQL, IncidentDatabase


def _incident(url, days_ago, title=None, description=None):
    date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    title = title or f"Journalist incident {url}"
    return {
        "url": url,
        "title": title,
        "date": date,
        "domain": "example.com",
        "country": "US",
        "severity": "HIGH",
        "incident_type": "DETENTION",
        "description": description or title,
        "language": "English",
        "source_country": "US",
    }


def test_purge_old_data_removes_incidents_outside_window(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_incidents([
            _incident("https://example.com/recent", days_ago=5, title="Reporter detained at protest"),
            _incident("https://example.com/old", days_ago=200, title="Editor arrested after investigation"),
        ])

        deleted = db.purge_old_data(days=180)
        stats = db.get_statistics(days=365)

        assert deleted == 1
        assert stats["total_incidents"] == 1
    finally:
        db.close()


def test_export_to_csv_respects_days_window(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_incidents([
            _incident("https://example.com/recent", days_ago=5),
            _incident("https://example.com/older", days_ago=20),
        ])
        export_path = tmp_path / "incidents_10d.csv"

        db.export_to_csv(str(export_path), days=10)

        exported = export_path.read_text()
        assert "https://example.com/recent" in exported
        assert "https://example.com/older" not in exported
    finally:
        db.close()


def test_statistics_and_exports_can_filter_validated_rows(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        validated = _incident("https://example.com/validated", days_ago=1, title="Reporter detained")
        legacy = _incident("https://example.com/legacy", days_ago=1, title="Unrelated person killed")
        legacy["validation_status"] = "legacy"
        db.bulk_insert_incidents([validated, legacy])

        stats = db.get_statistics(days=10, validation_status="validated")
        export_path = tmp_path / "validated.csv"
        db.export_to_csv(str(export_path), days=10, validation_status="validated")
        exported = export_path.read_text()

        assert stats["total_incidents"] == 1
        assert "https://example.com/validated" in exported
        assert "https://example.com/legacy" not in exported
    finally:
        db.close()


def test_candidate_export_writes_review_candidates(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_candidates([
            {
                "url": "https://example.com/candidate",
                "title": "Periodista asesinado en Mexico",
                "published_date": datetime.now().strftime("%Y-%m-%d"),
                "domain": "example.com",
                "source_country": "MX",
                "language": "Spanish",
                "matched_query": 'near10:"journalist killed"',
                "validation_status": "candidate",
                "validation_reason": "media subject found but no clear harm action in returned text",
                "evidence_text": "Periodista asesinado en Mexico",
            }
        ])
        export_path = tmp_path / "candidates_10d.csv"

        db.export_candidates_to_csv(str(export_path), days=10)

        exported = export_path.read_text()
        assert "https://example.com/candidate" in exported
        assert "media subject found but no clear harm action" in exported
    finally:
        db.close()


def test_candidate_export_skips_urls_already_promoted_to_incidents(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        db.bulk_insert_candidates([
            {"url": f"https://example.com/{name}", "title": name, "published_date": today,
             "language": "es", "validation_status": "candidate"}
            for name in ("promoted", "still-candidate")
        ])
        db.bulk_insert_incidents([_incident("https://example.com/promoted", days_ago=0)])
        export_path = tmp_path / "candidates_full.csv"

        db.export_candidates_to_csv(str(export_path))

        exported = export_path.read_text()
        assert "https://example.com/still-candidate" in exported
        assert "https://example.com/promoted" not in exported
    finally:
        db.close()


def test_candidate_full_export_includes_older_review_candidates(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_candidates([
            {
                "url": "https://example.com/old-candidate",
                "title": "Periodista asesinado en Mexico",
                "published_date": (datetime.now() - timedelta(days=40)).strftime("%Y-%m-%d"),
                "domain": "example.com",
                "source_country": "MX",
                "language": "Spanish",
                "matched_query": "historical_backfill",
                "validation_status": "candidate",
                "validation_reason": "media subject found but no clear harm action in returned text",
                "evidence_text": "Periodista asesinado en Mexico",
            }
        ])
        full_export_path = tmp_path / "candidates_full.csv"
        rolling_export_path = tmp_path / "candidates_10d.csv"

        db.export_candidates_to_csv(str(full_export_path))
        db.export_candidates_to_csv(str(rolling_export_path), days=10)

        assert "https://example.com/old-candidate" in full_export_path.read_text()
        assert "https://example.com/old-candidate" not in rolling_export_path.read_text()
    finally:
        db.close()


def _write_candidate_to_month_file(candidates_dir, month, url, published_days_ago):
    """Directly populate an older month's candidates file, simulating one
    left behind by a previous month's live runs (bulk_insert_candidates
    only ever writes to the CURRENT month, so tests need this to set up a
    multi-month scenario)."""
    candidates_dir.mkdir(parents=True, exist_ok=True)
    path = candidates_dir / f"candidates_{month}.db"
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(CANDIDATES_TABLE_SQL)
        for index_sql in CANDIDATES_INDEX_SQL:
            conn.execute(index_sql)
        published_date = (datetime.now() - timedelta(days=published_days_ago)).strftime("%Y-%m-%d")
        conn.execute(
            '''
            INSERT INTO article_candidates
            (url, title, published_date, domain, source_country, language,
             matched_query, validation_status, validation_reason, evidence_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (url, f"Journalist story {url}", published_date, "example.com", "MX",
             "Spanish", "historical", "candidate", "media subject found but no clear harm action",
             "Journalist story"),
        )
        conn.commit()
    finally:
        conn.close()
    return path


def test_bulk_insert_candidates_writes_a_fragment_under_the_current_month(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        old_month = (datetime.now() - timedelta(days=90)).strftime("%Y-%m")
        old_path = _write_candidate_to_month_file(
            tmp_path / "candidates", old_month, "https://example.com/old-month", 90
        )

        db.bulk_insert_candidates([{
            "url": "https://example.com/this-month",
            "title": "Reporter detained",
            "published_date": datetime.now().strftime("%Y-%m-%d"),
            "domain": "example.com",
            "source_country": "US",
            "language": "English",
            "matched_query": "live",
            "validation_status": "candidate",
            "validation_reason": "media subject found but no clear harm action",
            "evidence_text": "Reporter detained",
        }])

        current_month = datetime.now().strftime("%Y-%m")
        fragment_dir = tmp_path / "candidates" / f"candidates_{current_month}"
        fragments = list(fragment_dir.glob("*.jsonl"))
        assert len(fragments) == 1
        fragment_rows = [json.loads(line) for line in fragments[0].read_text().splitlines()]
        assert [r["url"] for r in fragment_rows] == ["https://example.com/this-month"]

        # The old month's (pre-fragment-format) file is untouched -- still
        # exactly the one row written directly into it, nothing from this
        # run leaked in, and no fragment directory was created for it.
        conn = sqlite3.connect(str(old_path))
        try:
            rows = conn.execute("SELECT url FROM article_candidates").fetchall()
        finally:
            conn.close()
        assert rows == [("https://example.com/old-month",)]
        assert not (tmp_path / "candidates" / f"candidates_{old_month}").exists()
    finally:
        db.close()


def test_export_candidates_merges_across_months(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        old_month = (datetime.now() - timedelta(days=60)).strftime("%Y-%m")
        _write_candidate_to_month_file(
            tmp_path / "candidates", old_month, "https://example.com/old-month-candidate", 60
        )
        db.bulk_insert_candidates([{
            "url": "https://example.com/current-month-candidate",
            "title": "Reporter detained",
            "published_date": datetime.now().strftime("%Y-%m-%d"),
            "domain": "example.com",
            "source_country": "US",
            "language": "English",
            "matched_query": "live",
            "validation_status": "candidate",
            "validation_reason": "media subject found but no clear harm action",
            "evidence_text": "Reporter detained",
        }])

        export_path = tmp_path / "candidates_full.csv"
        db.export_candidates_to_csv(str(export_path))

        exported = export_path.read_text()
        assert "https://example.com/old-month-candidate" in exported
        assert "https://example.com/current-month-candidate" in exported
    finally:
        db.close()


def test_export_candidates_skips_unpulled_lfs_pointer_file(tmp_path):
    """Real failure, 2026-10-09: the scheduled workflow's scoped `git lfs
    pull` only fetches the current + previous month's candidates file;
    actions/checkout still writes every OTHER month's path too, left as a
    small LFS pointer stub (not real SQLite content). Querying it crashed
    the whole export with sqlite3.DatabaseError: file is not a database.
    """
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        candidates_dir = tmp_path / "candidates"
        candidates_dir.mkdir(parents=True, exist_ok=True)
        stub_month = (datetime.now() - timedelta(days=90)).strftime("%Y-%m")
        stub_path = candidates_dir / f"candidates_{stub_month}.db"
        stub_path.write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:0000000000000000000000000000000000000000000000000000000000000000\n"
            "size 123456\n"
        )

        db.bulk_insert_candidates([{
            "url": "https://example.com/current-month-candidate",
            "title": "Reporter detained",
            "published_date": datetime.now().strftime("%Y-%m-%d"),
            "domain": "example.com",
            "source_country": "US",
            "language": "English",
            "matched_query": "live",
            "validation_status": "candidate",
            "validation_reason": "media subject found but no clear harm action",
            "evidence_text": "Reporter detained",
        }])

        export_path = tmp_path / "candidates_full.csv"
        db.export_candidates_to_csv(str(export_path))  # must not raise

        exported = export_path.read_text()
        assert "https://example.com/current-month-candidate" in exported
    finally:
        db.close()


def test_export_candidates_writes_header_only_csv_when_nothing_matches(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        export_path = tmp_path / "candidates_10d.csv"
        db.export_candidates_to_csv(str(export_path), days=10)

        assert export_path.exists()
        assert export_path.read_text().strip() != ""
    finally:
        db.close()


def _write_expired_fragment_dir(candidates_dir, month):
    """A fragment-format (2026-10-12+) month directory, as if this code
    had already been running for a few months."""
    month_dir = candidates_dir / f"candidates_{month}"
    month_dir.mkdir(parents=True, exist_ok=True)
    (month_dir / "20260101T000000Z_aaaaaaaa.jsonl").write_text(
        json.dumps({"url": "https://example.com/expired-fragment", "validation_status": "candidate"}) + "\n"
    )
    return month_dir


def test_purge_old_data_deletes_expired_month_data_but_not_current(tmp_path):
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        candidates_dir = tmp_path / "candidates"
        # 250 days, not just past the 180-day cutoff -- purge is
        # whole-month granularity, so a month only qualifies once its LAST
        # day is past the cutoff too; a date only ~20 days past the cutoff
        # can still share a month with dates still inside the window. 250
        # days leaves enough margin that the entire month is unambiguously
        # expired.
        expired_month = (datetime.now() - timedelta(days=250)).strftime("%Y-%m")
        # 40 days ago rather than 10 -- needs to land in a calendar month
        # distinct from both "now" (the active data) and the expired
        # month, so this test actually exercises separate months.
        recent_month = (datetime.now() - timedelta(days=40)).strftime("%Y-%m")
        # A third, distinct expired month for the fragment-directory case
        # below (310 days keeps it in a different calendar month from
        # both expired_month and recent_month).
        expired_fragment_month = (datetime.now() - timedelta(days=310)).strftime("%Y-%m")
        expired_path = _write_candidate_to_month_file(
            candidates_dir, expired_month, "https://example.com/expired", 250
        )
        recent_path = _write_candidate_to_month_file(
            candidates_dir, recent_month, "https://example.com/recent", 40
        )
        # Old-format expired month file above; also cover an expired month
        # that's already in the newer fragment-directory format.
        expired_fragment_dir = _write_expired_fragment_dir(candidates_dir, expired_fragment_month)
        # Touch the current month so it exists on disk too.
        db.bulk_insert_candidates([{
            "url": "https://example.com/today",
            "title": "Reporter detained",
            "published_date": datetime.now().strftime("%Y-%m-%d"),
            "domain": "example.com", "source_country": "US", "language": "English",
            "matched_query": "live", "validation_status": "candidate",
            "validation_reason": "x", "evidence_text": "x",
        }])
        current_month = datetime.now().strftime("%Y-%m")
        current_fragment_dir = candidates_dir / f"candidates_{current_month}"

        db.purge_old_data(days=180)

        assert not expired_path.exists()
        assert not expired_fragment_dir.exists()
        assert recent_path.exists()
        assert current_fragment_dir.exists()
        assert any(current_fragment_dir.glob("*.jsonl"))
    finally:
        db.close()


def test_manually_removed_url_is_not_reinserted_or_exported_as_candidate(tmp_path):
    review_dir = tmp_path / "manual_review"
    review_dir.mkdir()
    (review_dir / "reviews.csv").write_text(
        "url,reviewed_on,decision,original_type,final_type,reason_code,note\n"
        "https://example.com/removed,2026-12-08,remove,KILLING,,OLD,old case\n"
        "https://example.com/kept,2026-12-08,keep,DETENTION,DETENTION,,\n",
        encoding="utf-8",
    )
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        new, skipped = db.bulk_insert_incidents([
            _incident("https://example.com/removed", days_ago=0, title="Removed journalist story"),
            _incident("https://example.com/kept", days_ago=0, title="Kept journalist story"),
        ])
        assert (new, skipped) == (1, 1)
        urls = {r[0] for r in db.conn.execute("SELECT url FROM incidents")}
        assert urls == {"https://example.com/kept"}

        db.bulk_insert_candidates([
            {"url": "https://example.com/removed", "title": "Removed", "language": "en",
             "published_date": datetime.now().strftime("%Y-%m-%d"), "validation_status": "candidate"}
        ])
        export_path = tmp_path / "candidates_full.csv"
        db.export_candidates_to_csv(str(export_path))
        assert "https://example.com/removed" not in export_path.read_text()
    finally:
        db.close()


def test_reviewed_only_export_lists_just_hand_reviewed_incidents(tmp_path):
    review_dir = tmp_path / "manual_review"
    review_dir.mkdir()
    (review_dir / "reviews.csv").write_text(
        "url,reviewed_on,decision,original_type,final_type,reason_code,note\n"
        "https://example.com/reviewed,2026-12-08,keep,DETENTION,DETENTION,,\n",
        encoding="utf-8",
    )
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_incidents([
            _incident("https://example.com/reviewed", days_ago=0, title="Reviewed journalist detention"),
            _incident("https://example.com/new", days_ago=0, title="Brand new unrelated journalist arrest story"),
        ])
        full, curated = tmp_path / "full.csv", tmp_path / "reviewed.csv"
        db.export_to_csv(str(full))
        db.export_to_csv(str(curated), reviewed_only=True)

        full_text, curated_text = full.read_text(), curated.read_text()
        assert "manually_reviewed_on" in full_text.splitlines()[0]
        assert "https://example.com/new" in full_text
        assert "https://example.com/reviewed" in curated_text
        assert "https://example.com/new" not in curated_text
        assert "2026-12-08" in curated_text
    finally:
        db.close()


def test_export_includes_event_id_from_article_events(tmp_path):
    review_dir = tmp_path / "manual_review"
    review_dir.mkdir()
    (review_dir / "article_events.csv").write_text(
        "url,event_id,assigned_on\nhttps://example.com/a,mx-2026-06-11-test,2026-12-09\n", encoding="utf-8"
    )
    db = IncidentDatabase(db_path=str(tmp_path / "incidents.db"))
    try:
        db.bulk_insert_incidents([
            _incident("https://example.com/a", days_ago=0, title="Journalist A detained"),
            _incident("https://example.com/b", days_ago=0, title="Totally different reporter arrested elsewhere"),
        ])
        out = tmp_path / "full.csv"
        db.export_to_csv(str(out))
        rows = list(csv.DictReader(open(out, encoding="utf-8")))
        by_url = {r["url"]: r["event_id"] for r in rows}
        assert by_url == {"https://example.com/a": "mx-2026-06-11-test", "https://example.com/b": ""}
    finally:
        db.close()
