"""Check whether a username exists across many sites, Sherlock-style.

Accuracy rules, in order:
  1. Sites marked reliable:false (login walls, JavaScript apps) can't be judged from a
     plain request, so they come back as "manual" — open them by eye — never as a guess.
  2. A 404 means the profile doesn't exist.
  3. If the site redirected somewhere that no longer contains the username (often the
     home page or a login page), the profile doesn't exist.
  4. A 200 page that contains a known "not found" message (per-site or generic, English
     and Russian) doesn't exist; otherwise it does.
  5. 403/429 mean blocked or rate-limited: "unsure".

The classification is pure and tested. The requests run from your machine (the CLI).
"""
from __future__ import annotations

import concurrent.futures
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data.json").read_text(encoding="utf-8"))
SITES = DATA["sites"]

GENERIC_ABSENT = (
    "page not found", "page isn't available", "this page isn't available", "user not found",
    "profile not found", "doesn't exist", "does not exist", "couldn't find this account",
    "sorry, this page", "no such user", "account suspended",
    "страница не найдена", "пользователь не найден", "не существует", "страница удалена",
)


@dataclass
class SiteResult:
    name: str
    url: str
    cat: str
    status: str  # "found" | "available" | "manual" | "unsure" | "error"
    region: str | None = None


def build_url(template: str, username: str) -> str:
    return template.replace("{}", username)


def classify(http_status, body, site=None, username=None, final_url=None, error=False) -> str:
    site = site or {}
    if site.get("reliable") is False:
        return "manual"
    if error or http_status is None:
        return "error"
    if http_status == 404 or http_status == 410:
        return "available"
    if http_status in (403, 429, 999):
        return "unsure"
    if 400 <= http_status < 500:
        return "available"
    if http_status >= 500:
        return "unsure"
    # 2xx/3xx
    if username and final_url and username.lower() not in final_url.lower():
        return "available"  # redirected away from the profile (home/login page)
    low = (body or "").lower()
    markers = [m.lower() for m in site.get("absent", [])] + list(GENERIC_ABSENT)
    if any(m in low for m in markers):
        return "available"
    return "found"


def _fetch(site, username, timeout):
    url = build_url(site["url"], username)
    if site.get("reliable") is False:
        return SiteResult(site["name"], url, site["cat"], "manual", site.get("region"))
    req = urllib.request.Request(url, headers={
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
        "accept-language": "en-US,en;q=0.9,ru;q=0.8",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(60000).decode("utf-8", "ignore")
            status = classify(r.status, body, site, username, r.geturl())
    except urllib.error.HTTPError as e:
        status = classify(e.code, "", site, username)
    except Exception:
        status = classify(None, "", site, error=True)
    return SiteResult(site["name"], url, site["cat"], status, site.get("region"))


ORDER = {"found": 0, "manual": 1, "unsure": 2, "available": 3, "error": 4}


def check(username: str, timeout: int = 12, workers: int = 24, sites=None, region="cis") -> list[SiteResult]:
    sites = sites or SITES
    out = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_fetch, s, username, timeout) for s in sites]
        for f in concurrent.futures.as_completed(futs):
            out.append(f.result())
    # local sites first within each group when the user is CIS-focused
    return sorted(out, key=lambda r: (ORDER[r.status], 0 if (region == "cis" and r.region == "cis") else 1, r.name.lower()))
