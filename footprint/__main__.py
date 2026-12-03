"""footprint CLI — see what's exposed about you, and get a plan to clean it up.

  footprint zetatg                 auto-detects: username, email or phone
  footprint you@example.com
  footprint +77001234567
  footprint username zetatg --json
  footprint plan                   just print the clean-up playbook

Checks that use the network run from YOUR machine. A breach check needs your own Have I
Been Pwned key in FOOTPRINT_HIBP_KEY. footprint never invents results.
"""
import argparse
import json
import os
import sys

from . import __version__, detect, email_check, phone_check, plan, username_check


def c(text, code):
    return text if not sys.stdout.isatty() else f"\033[{code}m{text}\033[0m"


def print_plan(steps, out):
    colour = {"now": 31, "soon": 33, "ongoing": 36}
    out.write("\n" + c("Your clean-up plan", "1") + "\n")
    for s in steps:
        tag = c(f"[{s.priority}]", colour.get(s.priority, 0))
        out.write(f"\n{tag} {c(s.title, '1')}\n  {s.detail}\n")
        for label, url in s.links:
            out.write(f"    - {label}: {url}\n")


def run_email(addr, args, out):
    addr = detect.normalise_email(addr)
    out.write(f"\nEmail: {addr}\n")
    gravatar = False
    breaches = []
    if not args.no_net:
        gravatar = email_check.check_gravatar(addr)
        out.write(f"  Gravatar: {'public profile exists' if gravatar else 'none found'}\n")
        key = os.environ.get("FOOTPRINT_HIBP_KEY")
        if key:
            try:
                breaches = email_check.check_hibp(addr, key)
                out.write(f"  Breaches: {len(breaches)} ({', '.join(breaches[:8])})\n" if breaches else "  Breaches: none found\n")
            except Exception as e:
                out.write(f"  Breaches: couldn't check ({e})\n")
        else:
            out.write("  Breaches: set FOOTPRINT_HIBP_KEY to check, or use haveibeenpwned.com\n")
    steps = plan.build("email", breaches=breaches, gravatar=gravatar)
    if args.json:
        return {"kind": "email", "email": addr, "gravatar": gravatar, "breaches": breaches}
    print_plan(steps, out)
    return None


def run_phone(num, args, out):
    info = phone_check.inspect(detect.normalise_phone(num))
    out.write(f"\nPhone: {info.normalised}\n")
    out.write(f"  Country: {info.country or 'unknown (add + and the country code)'}\n")
    out.write(f"  Digits: {info.digits} ({'plausible' if info.plausible else 'unusual length'})\n")
    steps = plan.build("phone", phone_country=info.country)
    if args.json:
        return {"kind": "phone", "normalised": info.normalised, "country": info.country, "plausible": info.plausible}
    print_plan(steps, out)
    return None


def run_username(name, args, out):
    name = detect.normalise_username(name)
    out.write(f"\nUsername: {name}\n")
    found = []
    if args.no_net:
        out.write("  (skipping the cross-site check; --no-net)\n")
    else:
        out.write(f"  Checking {len(username_check.SITES)} sites…\n")
        results = username_check.check(name)
        found = [r for r in results if r.status == "found"]
        for r in results:
            mark = {"found": c("FOUND   ", 32), "available": "free    ", "unsure": c("unsure  ", 33), "error": "error   "}[r.status]
            if r.status in ("found", "unsure") or args.verbose:
                out.write(f"  {mark} {r.name:16} {r.url}\n")
        out.write(f"  -> found on {len(found)} site(s)\n")
    steps = plan.build("username", found_sites=found)
    if args.json:
        return {"kind": "username", "username": name,
                "found": [{"name": r.name, "url": r.url} for r in found]}
    print_plan(steps, out)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="footprint", description="See what's exposed about you online and how to clean it up.")
    ap.add_argument("value", nargs="*", help="an email, phone number or username (auto-detected)")
    ap.add_argument("--kind", choices=["email", "phone", "username"], help="force the type")
    ap.add_argument("--no-net", action="store_true", help="skip network checks; just show the plan")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true", help="show every site checked, not just hits")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    if args.value == ["plan"]:
        print_plan(plan.build("general"), sys.stdout)
        return 0
    if not args.value:
        ap.print_help()
        return 0

    value = " ".join(args.value)
    k = args.kind or detect.kind(value)
    if k == "unknown":
        print(f"footprint: couldn't tell if '{value}' is an email, phone or username. Use --kind.", file=sys.stderr)
        return 2
    try:
        runner = {"email": run_email, "phone": run_phone, "username": run_username}[k]
        result = runner(value, args, sys.stdout)
        if args.json:
            print(json.dumps(result, indent=2))
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
