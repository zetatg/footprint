"""Email checks that are real and respectful: a Gravatar lookup (public by design), and,
if you supply your own Have I Been Pwned API key, a breach check. No key, no breach call —
footprint won't fabricate breaches."""
from __future__ import annotations

import hashlib
import json
import urllib.request
from dataclasses import dataclass, field


def gravatar_hash(email: str) -> str:
    return hashlib.md5(email.strip().lower().encode()).hexdigest()


def gravatar_url(email: str) -> str:
    return f"https://gravatar.com/avatar/{gravatar_hash(email)}"


@dataclass
class EmailInfo:
    email: str
    gravatar_exists: bool | None = None  # None = not checked
    breaches: list[str] = field(default_factory=list)
    breach_checked: bool = False


def check_gravatar(email: str, opener=urllib.request.urlopen, timeout=15) -> bool:
    """A profile picture exists for this email (so the address is used on Gravatar)."""
    url = gravatar_url(email) + "?d=404"
    try:
        with opener(url, timeout=timeout) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return e.code == 200
    except OSError:
        return False


def check_hibp(email: str, api_key: str, opener=urllib.request.urlopen, timeout=20) -> list[str]:
    """Breach names from Have I Been Pwned. Requires the caller's own API key."""
    url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{urllib.parse.quote(email)}?truncateResponse=true"
    req = urllib.request.Request(url, headers={"hibp-api-key": api_key, "user-agent": "footprint"})
    try:
        with opener(req, timeout=timeout) as r:
            return [b["Name"] for b in json.load(r)]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []  # good news: not found in any breach
        raise
