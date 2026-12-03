"""Turn what we found into a prioritised, personal clean-up plan.

Region-aware: Kazakhstan/CIS by default (caller-ID apps, eGov/Kaspi, classified ads, VK/OK),
US data brokers only up-front for US users. Every step is a doable action with a link.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data.json").read_text(encoding="utf-8"))
TOOLS = {
    "canary": ("Check your passwords for leaks", "https://zetatg.github.io/canary/"),
    "haystack": ("Generate new strong passwords", "https://zetatg.github.io/haystack/"),
    "lockdown": ("Work through a full privacy checklist", "https://zetatg.github.io/lockdown/"),
    "scrub": ("Strip metadata from files before you post them", "https://zetatg.github.io/scrub/"),
}


@dataclass
class Step:
    priority: str  # "now" | "soon" | "ongoing"
    title: str
    detail: str
    links: list = field(default_factory=list)


def _deletion_links(region):
    dels = DATA["deletions"]
    local = [d for d in dels if d.get("region") == region]
    rest = [d for d in dels if d.get("region") != region]
    return [(d["service"], d["url"]) for d in (local + rest)[:8]]


def _name(s):
    return s.name if hasattr(s, "name") else s


def build(kind, *, region="cis", breaches=None, found_sites=None, manual_sites=None,
          gravatar=False, phone_country=None):
    breaches = breaches or []
    found_sites = found_sites or []
    manual_sites = manual_sites or []
    steps = []

    if breaches:
        steps.append(Step("now", f"Your email is in {len(breaches)} known breach(es)",
            "Change the password on each breached site, and anywhere you reused that password. "
            "Turn on two-factor authentication. Breaches: " + ", ".join(breaches[:12]) + (" …" if len(breaches) > 12 else ""),
            [TOOLS["canary"], TOOLS["haystack"]]))
    elif kind == "email":
        steps.append(Step("now", "Check this email against known breaches",
            "footprint only does this with your own Have I Been Pwned API key. Either add one, or check free at the site below. "
            "If it shows up anywhere, change those passwords.",
            [("Have I Been Pwned", "https://haveibeenpwned.com/"), TOOLS["canary"]]))

    if gravatar:
        steps.append(Step("soon", "This email has a public Gravatar",
            "Gravatar profiles are public and tie your email to a photo and sometimes a name and links. Review or minimise it.",
            [("Gravatar profile", "https://gravatar.com/profile")]))

    manual_note = (f" {len(manual_sites)} more sites block automatic checks — open those by eye." if manual_sites else "")
    if found_sites:
        names = ", ".join(_name(s) for s in found_sites[:15])
        steps.append(Step("soon", f"Accounts found under this username ({len(found_sites)})",
            "These profiles are publicly linkable to the same handle, which lets anyone connect them. Delete the ones you "
            "don't use, and consider different handles for separate parts of your life. Found on: " + names + "." + manual_note,
            _deletion_links(region)))
    elif kind == "username":
        steps.append(Step("soon", "Audit accounts under this username",
            "Run the footprint CLI to check it across sites automatically, or open the profile links. "
            "Delete accounts you no longer use." + manual_note, _deletion_links(region)))

    if phone_country and region != "cis":
        steps.append(Step("soon", f"Phone number ({phone_country})",
            "If your number is public anywhere, it's a strong identifier for SIM-swap and phishing. Remove it from social "
            "profiles, and use a secondary number for sign-ups where you can."))

    for r in DATA.get("regional", {}).get(region, []):
        if r["kind"] == "any" or r["kind"] == kind or kind == "general":
            steps.append(Step(r["priority"], r["title"], r["detail"], [tuple(l) for l in r["links"]]))

    google = [b for b in DATA["brokers"] if b.get("region") == "global"]
    us = [b for b in DATA["brokers"] if b.get("region") == "us"]
    if region == "us":
        steps.append(Step("now", "Remove yourself from Google results & data brokers",
            "Ask Google to remove pages that expose your contact details, then opt out of the big people-search sites.",
            [(b["name"], b["optout"]) for b in google + us]))
    else:
        steps.append(Step("now", "Remove your details from Google results",
            "Ask Google to remove search results that show your phone number, address or email. It also alerts you "
            "when new ones appear.", [(b["name"], b["optout"]) for b in google]))
        steps.append(Step("ongoing", "If you've lived in the US: opt out of data brokers",
            "US people-search sites sell profiles built from public records. They rarely cover Kazakhstan, but if you've "
            "lived or studied in the US, opt out of the big ones.", [(b["name"], b["optout"]) for b in us[:8]]))

    steps.append(Step("ongoing", "Lock down what's left",
        "Turn on 2FA everywhere, use a unique password per site, make social accounts private, and strip metadata "
        "from photos and documents before posting.",
        [TOOLS["lockdown"], TOOLS["haystack"], TOOLS["scrub"]]))
    rank = {"now": 0, "soon": 1, "ongoing": 2}
    return sorted(steps, key=lambda s: rank[s.priority])
