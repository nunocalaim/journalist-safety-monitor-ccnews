#!/usr/bin/env python3
"""
Checks a "Suggest a news source" issue (.github/ISSUE_TEMPLATE/
suggest-source.yml) and prints a Markdown comment for the issue: whether the
site is already configured, how the monitor could read it (CC-NEWS or RSS,
using the same checks as scripts/discover_sources.py), and a config.yaml
entry ready to paste. Never edits config.yaml itself: a maintainer adds the
entry.

Run by .github/workflows/source-suggestion.yml with the issue body in the
ISSUE_BODY environment variable. Locally:

    ISSUE_BODY="$(cat body.md)" python3 scripts/check_source_suggestion.py

The issue body is written by whoever opened the issue, so it is treated as
untrusted: only a plain public hostname is accepted, only that host (and an
http(s) feed URL, if given) is fetched, and none of the submitter's
free text is echoed back into the comment.
"""

from __future__ import annotations

import ipaddress
import os
import re
import sys
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlparse

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

_HOSTNAME_RE = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_NO_RESPONSE = "_No response_"


def parse_issue_form(body: str) -> Dict[str, str]:
    """GitHub renders an issue form as '### <label>' headings, each followed
    by the answer ('_No response_' when left empty)."""
    fields: Dict[str, str] = {}
    current: Optional[str] = None
    lines: list[str] = []
    for line in (body or "").splitlines():
        if line.startswith("### "):
            if current is not None:
                fields[current] = "\n".join(lines).strip()
            current, lines = line[4:].strip(), []
        elif current is not None:
            lines.append(line)
    if current is not None:
        fields[current] = "\n".join(lines).strip()
    return {k: ("" if v == _NO_RESPONSE else v) for k, v in fields.items()}


def normalize_domain(website: str) -> Optional[str]:
    """'https://www.Example.com/news?x=1' -> 'www.example.com'. None unless
    it is a plain public hostname (no IPs, no localhost, no ports)."""
    text = (website or "").strip().split()[0] if (website or "").strip() else ""
    if not text:
        return None
    if "://" not in text:
        text = "https://" + text
    parsed = urlparse(text)
    if parsed.scheme not in ("http", "https") or parsed.port or parsed.username:
        return None
    host = (parsed.hostname or "").lower().rstrip(".")
    try:
        ipaddress.ip_address(host)
        return None
    except ValueError:
        pass
    if not _HOSTNAME_RE.match(host) or host.endswith((".local", ".internal", ".localhost")):
        return None
    return host


def normalize_feed_url(feed_url: str) -> Optional[str]:
    text = (feed_url or "").strip()
    if not text:
        return None
    parsed = urlparse(text if "://" in text else "https://" + text)
    if parsed.scheme not in ("http", "https") or not normalize_domain(parsed.hostname or ""):
        return None
    return parsed.geturl()


def _bare(host: str) -> str:
    return host[4:] if host.startswith("www.") else host


def existing_entry(domain: str, config: Dict) -> Optional[str]:
    """How the domain (with or without 'www.') is already configured."""
    for country, entries in (config.get("ccnews_domains") or {}).items():
        for entry in entries:
            if _bare(entry.get("domain", "")) == _bare(domain):
                via = "its RSS feed" if entry.get("source") == "rss" else "Common Crawl News"
                return f"already monitored through {via} (country {country})"
    for entry in config.get("uncovered_domains") or []:
        if _bare(entry.get("domain", "")) == _bare(domain):
            return f"already listed as a known gap that can't be monitored ({entry.get('reason')})"
    return None


def country_code(text: str, config_text: str) -> Optional[str]:
    """Two-letter code from 'MX' or from a country name, using the
    '- "MX"  # Mexico' comments in config.yaml's priority_countries."""
    text = (text or "").strip()
    if re.fullmatch(r"[A-Za-z]{2}", text):
        return text.upper()
    names = {
        name.strip().lower(): code
        for code, name in re.findall(r'-\s*"([A-Z]{2})"\s*#\s*([^\n#]+)', config_text)
    }
    return names.get(text.lower())


def build_comment(domain: Optional[str], fields: Dict[str, str], config: Dict, config_text: str, classify=None, validate_feed=None) -> str:
    out = ["### Automatic source check", ""]
    if not domain:
        out += [
            "Couldn't read a website address from the **Website** field. Please edit the issue "
            "and enter the site's address, e.g. `https://www.example-news.com`.",
        ]
        return "\n".join(out)

    already = existing_entry(domain, config)
    if already:
        out += [f"`{domain}` is {already}. No change needed."]
        return "\n".join(out)

    code = country_code(fields.get("Country", ""), config_text)
    report = classify(domain, code or "")
    given_feed = normalize_feed_url(fields.get("RSS or Atom feed (optional)", ""))
    if report.recommended_source != "ccnews" and given_feed:
        entries = validate_feed(given_feed)
        if entries > 0:
            report.feed_url, report.feed_entry_count = given_feed, entries

    robots = {
        True: "blocks Common Crawl's crawler (CCBot)",
        False: "allows Common Crawl's crawler (CCBot)",
        None: "has no reachable robots.txt",
    }[report.ccbot_blocked]
    out += [f"**Site:** `{domain}`, which {robots}.", ""]

    country_key = code or "XX  # TODO: set the two-letter country code"
    if report.recommended_source == "ccnews":
        out += [
            "**Result: can be monitored through Common Crawl News (CC-NEWS).** Articles from this "
            "site will be picked up whenever Common Crawl's news crawl includes it, which isn't "
            "guaranteed for every site.",
            "",
            f"Entry to add under `ccnews_domains:` → `{country_key}` in `config.yaml`:",
            "```yaml",
            f'    - domain: "{domain}"',
            '      source: "ccnews"',
            "```",
        ]
    elif report.recommended_source == "rss":
        full_text = "true" if report.generic_agent_blocked is False else "false"
        out += [
            f"**Result: can be monitored through its RSS feed** ({report.feed_entry_count} "
            f"entries found at `{report.feed_url}`).",
            "",
            f"Entry to add under `ccnews_domains:` → `{country_key}` in `config.yaml`:",
            "```yaml",
            f'    - domain: "{domain}"',
            '      source: "rss"',
            f'      feed_url: "{report.feed_url}"',
            f"      fetch_full_text: {full_text}",
            "```",
        ]
    else:
        out += [
            "**Result: can't be monitored directly yet.** The site blocks Common Crawl's crawler "
            "(or its robots.txt is unreachable) and no working RSS/Atom feed was found"
            + (" (the feed given in the form returned no entries)" if given_feed else "")
            + ". If you know a feed address, edit the issue and add it. Its articles may still "
            "appear through the GDELT keyword search, which covers sites the other two can't.",
            "",
            "Entry to record it as a known gap under `uncovered_domains:` in `config.yaml`:",
            "```yaml",
            f'  - domain: "{domain}"',
            '    reason: "suggested via issue; CCBot-blocked or robots.txt unreachable, no working feed"',
            "```",
        ]
    if not code:
        out += ["", "Couldn't match the **Country** field to a two-letter code; the maintainer will set it."]
    out += ["", "_A maintainer will review this and add the entry. This check doesn't change the configuration._"]
    return "\n".join(out)


def main() -> int:
    from discover_sources import classify, validate_feed

    fields = parse_issue_form(os.environ.get("ISSUE_BODY", ""))
    config_path = ROOT / "config.yaml"
    config_text = config_path.read_text(encoding="utf-8")
    config = yaml.safe_load(config_text)
    domain = normalize_domain(fields.get("Website", ""))
    print(build_comment(domain, fields, config, config_text, classify, validate_feed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
