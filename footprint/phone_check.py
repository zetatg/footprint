"""Basic phone metadata, offline. No lookup service — just what the number itself reveals:
the country from its calling code, and whether its length is plausible. (Carrier lookup
needs a paid HLR service; footprint doesn't pretend to do it.)"""
from __future__ import annotations

from dataclasses import dataclass

# Calling code -> (country, example national length range). Longest-prefix match.
CODES = {
    "7": "Russia / Kazakhstan", "1": "USA / Canada", "20": "Egypt", "27": "South Africa",
    "30": "Greece", "31": "Netherlands", "32": "Belgium", "33": "France", "34": "Spain",
    "36": "Hungary", "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria",
    "44": "United Kingdom", "45": "Denmark", "46": "Sweden", "47": "Norway", "48": "Poland",
    "49": "Germany", "51": "Peru", "52": "Mexico", "53": "Cuba", "54": "Argentina",
    "55": "Brazil", "56": "Chile", "57": "Colombia", "58": "Venezuela", "60": "Malaysia",
    "61": "Australia", "62": "Indonesia", "63": "Philippines", "64": "New Zealand",
    "65": "Singapore", "66": "Thailand", "81": "Japan", "82": "South Korea", "84": "Vietnam",
    "86": "China", "90": "Turkey", "91": "India", "92": "Pakistan", "93": "Afghanistan",
    "94": "Sri Lanka", "95": "Myanmar", "98": "Iran", "212": "Morocco", "213": "Algeria",
    "233": "Ghana", "234": "Nigeria", "254": "Kenya", "351": "Portugal", "352": "Luxembourg",
    "353": "Ireland", "358": "Finland", "370": "Lithuania", "371": "Latvia", "372": "Estonia",
    "380": "Ukraine", "420": "Czechia", "421": "Slovakia", "421": "Slovakia", "852": "Hong Kong",
    "855": "Cambodia", "880": "Bangladesh", "971": "UAE", "972": "Israel", "994": "Azerbaijan",
    "995": "Georgia", "996": "Kyrgyzstan", "998": "Uzbekistan",
}


@dataclass
class PhoneInfo:
    normalised: str
    country: str | None
    digits: int
    plausible: bool


def inspect(e164_or_digits: str) -> PhoneInfo:
    v = e164_or_digits.strip()
    has_plus = v.startswith("+")
    digits = "".join(c for c in v if c.isdigit())
    country = None
    if has_plus:
        for length in (3, 2, 1):
            if digits[:length] in CODES:
                country = CODES[digits[:length]]
                break
    return PhoneInfo("+" + digits if has_plus else digits, country, len(digits), 7 <= len(digits) <= 15)
