"""Check whether a username exists across many sites, Sherlock-style.

The classification (exists / not / unsure) is pure and tested. The actual HTTP requests
run from your machine (the CLI), not from footprint's sandbox — a static web page can't
make these cross-site requests because browsers block reading the responses (CORS).
"""
from __future__ import annotations

import concurrent.futures
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data.json").read_text())
SITES = DATA["sites"]

NOT_FOUND_MARKERS = ("not found", "page isn't available", "page not found", "doesn't exist",
                     "no results", "sorry, this page", "user not found", "couldn't find this account")


@dataclass
class SiteResult:
    name: str
    url: str
    cat: str
    status: str  # "found" | "available" | "unsure" | "error"


def build_url(template: str, username: str) -> str:
    return template.replace("{}", username)


def classify(http_status: int | None, body: str, error: bool = False) -> str:
    """Decide from a response whether the profile exists. Deliberately cautious."""
    if error or http_status is None:
        return "error"
    if http_status == 404:
        return "available"
    if http_status in (200, 302):
        low = (body or "").lower()
        if any(m in low for m in NOT_FOUND_MARKERS):
            return "available"
        return "found"
    if http_status in (403, 429):
        return "unsure"  # blocked or rate-limited: can't tell
    if 400 <= http_status < 500:
        return "available"
    return "unsure"


def _fetch(site, username, timeout):
    url = build_url(site["url"], username)
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 footprint"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(4000).decode("utf-8", "ignore")
            status = classify(r.status, body)
    except urllib.error.HTTPError as e:
        status = classify(e.code, "")
    except Exception:
        status = "error"
    return SiteResult(site["name"], url, site["cat"], status)


def check(username: str, timeout: int = 12, workers: int = 20, sites=None) -> list[SiteResult]:
    sites = sites or SITES
    out = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_fetch, s, username, timeout) for s in sites]
        for f in concurrent.futures.as_completed(futs):
            out.append(f.result())
    return sorted(out, key=lambda r: (r.status != "found", r.name.lower()))
