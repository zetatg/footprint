"""Turn what we found into a prioritised, personal clean-up plan.

Every step is a real, doable action with a link. The plan adapts to what you entered and
what turned up, and points at the companion tools (canary, haystack, lockdown, scrub).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data.json").read_text())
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
    links: list[tuple[str, str]] = field(default_factory=list)


def build(kind: str, *, breaches=None, found_sites=None, gravatar=False, phone_country=None) -> list[Step]:
    breaches = breaches or []
    found_sites = found_sites or []
    steps: list[Step] = []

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
            "Gravatar profiles are public and tie your email to a photo and sometimes a name and links. "
            "Review or minimise it.", [("Gravatar profile", "https://gravatar.com/profile")]))

    if found_sites:
        names = ", ".join(s.name if hasattr(s, "name") else s for s in found_sites[:15])
        steps.append(Step("soon", f"Accounts found under this username ({len(found_sites)})",
            "These profiles are publicly linkable to the same handle, which lets anyone connect them. "
            "Delete the ones you don't use, and consider different handles for separate parts of your life. Found on: " + names,
            [(d["service"], d["url"]) for d in DATA["deletions"][:6]]))
    elif kind == "username":
        steps.append(Step("soon", "Audit accounts under this username",
            "Run the footprint CLI to check it across sites automatically, or open the profile links the web page lists. "
            "Delete accounts you no longer use.", [(d["service"], d["url"]) for d in DATA["deletions"][:6]]))

    if phone_country:
        steps.append(Step("soon", f"Phone number ({phone_country})",
            "If your number is public anywhere, it's a strong identifier for SIM-swap and phishing. "
            "Remove it from social profiles, and use a secondary number for sign-ups where you can."))

    # Always-relevant
    steps.append(Step("now", "Remove yourself from Google results & data brokers",
        "Ask Google to remove pages that expose your contact details, then opt out of the big people-search sites "
        "(these mostly matter in the US).",
        [(b["name"], b["optout"]) for b in DATA["brokers"][:8]]))
    steps.append(Step("ongoing", "Lock down what's left",
        "Turn on 2FA everywhere, use a unique password per site, make social accounts private, and strip metadata "
        "from photos and documents before posting.",
        [TOOLS["lockdown"], TOOLS["haystack"], TOOLS["scrub"]]))
    return steps
