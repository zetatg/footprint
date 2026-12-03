"""Regenerate tests/parity.json from the Python implementation (run after changing logic)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from footprint import detect, phone_check, plan  # noqa: E402

KINDS = ["me@example.com", "first.last+tag@sub.domain.co", "+7 702 893 1377", "+442079460958",
         "07700900123", "zetatg", "cool_dev-99", "not a thing!!", "a"]
PHONES = ["+77028931377", "+77272501234", "+79161234567", "+996555123456", "+998901234567",
          "+442079460958", "+14155550123", "77028931377", "+12", "+37444123456"]
sig = lambda steps: [[s.priority, s.title] for s in steps]
plans = {}
for region in ("cis", "global", "us"):
    plans[region] = {
        "email_breached": sig(plan.build("email", region=region, breaches=["Adobe", "LinkedIn"], gravatar=True)),
        "username": sig(plan.build("username", region=region)),
        "phone": sig(plan.build("phone", region=region, phone_country="Kazakhstan")),
        "general": sig(plan.build("general", region=region)),
    }
out = {
    "kinds": [{"v": v, "kind": detect.kind(v)} for v in KINDS],
    "phones": [dict(v=v, **vars(phone_check.inspect(v)), region=phone_check.region_of(phone_check.inspect(v).country)) for v in PHONES],
    "plans": plans,
}
(ROOT / "tests" / "parity.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote tests/parity.json")
