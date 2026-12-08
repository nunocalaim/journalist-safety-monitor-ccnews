import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_source_suggestion import (  # noqa: E402
    build_comment,
    country_code,
    existing_entry,
    normalize_domain,
    normalize_feed_url,
    parse_issue_form,
)
from discover_sources import DomainReport  # noqa: E402

ISSUE_BODY = """### Website

https://www.Example-News.com/politica?x=1

### RSS or Atom feed (optional)

_No response_

### Country

Mexico

### Main language

Spanish

### Type of outlet

Independent news outlet

### Why should we monitor it? (optional)

_No response_
"""

CONFIG_TEXT = '''priority_countries:
  - "MX"  # Mexico
  - "TR"  # Turkey
'''
CONFIG = {
    "ccnews_domains": {"MX": [{"domain": "www.jornada.com.mx", "source": "rss"}]},
    "uncovered_domains": [{"domain": "www.reuters.com", "reason": "blocks all bots"}],
}


def test_parse_issue_form_reads_answers_and_blanks_no_response():
    fields = parse_issue_form(ISSUE_BODY)
    assert fields["Website"] == "https://www.Example-News.com/politica?x=1"
    assert fields["Country"] == "Mexico"
    assert fields["RSS or Atom feed (optional)"] == ""


@pytest.mark.parametrize(
    ("website", "expected"),
    [
        ("https://www.Example-News.com/politica?x=1", "www.example-news.com"),
        ("example.com", "example.com"),
        ("http://sub.example.co.uk/", "sub.example.co.uk"),
        ("", None),
        ("not a url", None),
        ("http://127.0.0.1/", None),
        ("http://localhost/", None),
        ("http://example.com:8080/", None),
        ("ftp://example.com/", None),
        ("http://intranet.local/", None),
    ],
)
def test_normalize_domain_accepts_only_plain_public_hostnames(website, expected):
    assert normalize_domain(website) == expected


def test_normalize_feed_url_rejects_non_http_and_ip_hosts():
    assert normalize_feed_url("https://example.com/rss.xml") == "https://example.com/rss.xml"
    assert normalize_feed_url("file:///etc/passwd") is None
    assert normalize_feed_url("http://10.0.0.1/feed") is None


def test_existing_entry_matches_with_or_without_www():
    assert "RSS feed" in existing_entry("jornada.com.mx", CONFIG)
    assert "known gap" in existing_entry("reuters.com", CONFIG)
    assert existing_entry("www.new-site.com", CONFIG) is None


def test_country_code_from_code_or_name():
    assert country_code("mx", CONFIG_TEXT) == "MX"
    assert country_code("Turkey", CONFIG_TEXT) == "TR"
    assert country_code("Atlantis", CONFIG_TEXT) is None


def test_comment_for_rss_source_includes_ready_config_entry():
    def classify(domain, country):
        return DomainReport(domain=domain, country=country, ccbot_blocked=True,
                            generic_agent_blocked=False, feed_url="https://www.example-news.com/rss",
                            feed_entry_count=30)

    fields = parse_issue_form(ISSUE_BODY)
    comment = build_comment("www.example-news.com", fields, CONFIG, CONFIG_TEXT, classify, lambda url: 0)
    assert "can be monitored through its RSS feed" in comment
    assert 'feed_url: "https://www.example-news.com/rss"' in comment
    assert "`MX`" in comment
    assert "fetch_full_text: true" in comment


def test_comment_for_already_configured_site_does_not_check_network():
    def classify(domain, country):
        raise AssertionError("should not be called")

    comment = build_comment("jornada.com.mx", {}, CONFIG, CONFIG_TEXT, classify, None)
    assert "No change needed" in comment


def test_comment_asks_for_website_when_missing():
    comment = build_comment(None, {}, CONFIG, CONFIG_TEXT, None, None)
    assert "Couldn't read a website address" in comment
