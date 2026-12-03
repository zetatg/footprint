"""Basic phone metadata, offline: the country from the calling code and whether the length is
plausible. +7 is shared by Russia and Kazakhstan; Kazakh numbers continue with 6 or 7
(e.g. +7 701…, +7 747…, +7 727…), Russian ones with 3, 4, 8 or 9. Carrier lookup needs a
paid HLR service, so footprint doesn't pretend to do it."""
from __future__ import annotations

from dataclasses import dataclass

CODES = {
    "1": "USA / Canada", "20": "Egypt", "27": "South Africa", "30": "Greece", "31": "Netherlands",
    "32": "Belgium", "33": "France", "34": "Spain", "36": "Hungary", "39": "Italy", "40": "Romania",
    "41": "Switzerland", "43": "Austria", "44": "United Kingdom", "45": "Denmark", "46": "Sweden",
    "47": "Norway", "48": "Poland", "49": "Germany", "51": "Peru", "52": "Mexico", "53": "Cuba",
    "54": "Argentina", "55": "Brazil", "56": "Chile", "57": "Colombia", "58": "Venezuela",
    "60": "Malaysia", "61": "Australia", "62": "Indonesia", "63": "Philippines", "64": "New Zealand",
    "65": "Singapore", "66": "Thailand", "81": "Japan", "82": "South Korea", "84": "Vietnam",
    "86": "China", "90": "Turkey", "91": "India", "92": "Pakistan", "93": "Afghanistan",
    "94": "Sri Lanka", "95": "Myanmar", "98": "Iran", "212": "Morocco", "213": "Algeria",
    "233": "Ghana", "234": "Nigeria", "254": "Kenya", "351": "Portugal", "352": "Luxembourg",
    "353": "Ireland", "358": "Finland", "370": "Lithuania", "371": "Latvia", "372": "Estonia",
    "373": "Moldova", "374": "Armenia", "375": "Belarus", "380": "Ukraine", "420": "Czechia",
    "421": "Slovakia", "852": "Hong Kong", "855": "Cambodia", "880": "Bangladesh", "971": "UAE",
    "972": "Israel", "992": "Tajikistan", "993": "Turkmenistan", "994": "Azerbaijan",
    "995": "Georgia", "996": "Kyrgyzstan", "998": "Uzbekistan",
}
CIS = {"Kazakhstan", "Russia", "Kyrgyzstan", "Uzbekistan", "Tajikistan", "Turkmenistan",
       "Belarus", "Armenia", "Azerbaijan", "Moldova", "Georgia", "Ukraine"}


@dataclass
class PhoneInfo:
    normalised: str
    country: str | None
    digits: int
    plausible: bool


def country_of(digits: str) -> str | None:
    if digits.startswith("7"):
        if len(digits) > 1 and digits[1] in "67":
            return "Kazakhstan"
        return "Russia"
    for length in (3, 2, 1):
        if digits[:length] in CODES:
            return CODES[digits[:length]]
    return None


def inspect(value: str) -> PhoneInfo:
    v = value.strip()
    has_plus = v.startswith("+")
    digits = "".join(c for c in v if c.isdigit())
    country = country_of(digits) if has_plus else None
    return PhoneInfo("+" + digits if has_plus else digits, country, len(digits), 7 <= len(digits) <= 15)


def region_of(country: str | None) -> str:
    if country in CIS:
        return "cis"
    if country == "USA / Canada":
        return "us"
    return "global" if country else "cis"
