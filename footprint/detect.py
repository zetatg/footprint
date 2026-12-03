"""Work out what kind of identifier the user typed, and validate it."""
from __future__ import annotations

import re

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
# a phone is mostly digits, optionally +, spaces, -, (), at least 7 digits
PHONE_CHARS = re.compile(r"^[+\d][\d\s\-().]{5,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9._\-]{2,40}$")


def kind(value: str) -> str:
    """Return 'email', 'phone', 'username' or 'unknown'."""
    v = value.strip()
    if "@" in v and EMAIL_RE.match(v):
        return "email"
    digits = re.sub(r"\D", "", v)
    if PHONE_CHARS.match(v) and 7 <= len(digits) <= 15:
        return "phone"
    if USERNAME_RE.match(v):
        return "username"
    return "unknown"


def normalise_email(value: str) -> str:
    return value.strip().lower()


def normalise_phone(value: str) -> str:
    v = value.strip()
    plus = v.startswith("+")
    digits = re.sub(r"\D", "", v)
    return ("+" if plus else "") + digits


def normalise_username(value: str) -> str:
    return value.strip().lstrip("@")
