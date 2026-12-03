"""footprint CLI — see what's exposed about you, and get a plan to clean it up.

  footprint zetatg                 auto-detects: username, email or phone
  footprint you@example.com
  footprint +77001234567
  footprint username zetatg --json
  footprint plan                   just print the clean-up playbook
  footprint zetatg --region global  Kazakhstan/CIS is the default; also: global, us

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
    steps = plan.build("email", region=args.region, breaches=breaches, gravatar=gravatar)
    if args.json:
        return {"kind": "email", "email": addr, "gravatar": gravatar, "breaches": breaches}
    print_plan(steps, out)
    return None


def run_phone(num, args, out):
    info = phone_check.inspect(detect.normalise_phone(num))
    out.write(f"\nPhone: {info.normalised}\n")
    out.write(f"  Country: {info.country or 'unknown (add + and the country code)'}\n")
    out.write(f"  Digits: {info.digits} ({'plausible' if info.plausible else 'unusual length'})\n")
    region = phone_check.region_of(info.country) if info.country else args.region
    steps = plan.build("phone", region=region, phone_country=info.country)
    if args.json:
        return {"kind": "phone", "normalised": info.normalised, "country": info.country,
                "region": region, "plausible": info.plausible}
    print_plan(steps, out)
    return None


def run_username(name, args, out):
    name = detect.normalise_username(name)
    out.write(f"\nUsername: {name}\n")
    found, manual = [], []
    if args.no_net:
        out.write("  (skipping the cross-site check; --no-net)\n")
    else:
        out.write(f"  Checking {len(username_check.SITES)} sites…\n")
        results = username_check.check(name, region=args.region)
        found = [r for r in results if r.status == "found"]
        manual = [r for r in results if r.status == "manual"]
        unsure = [r for r in results if r.status == "unsure"]
        for r in found:
            out.write(f"  {c('FOUND   ', 32)} {r.name:16} {r.url}\n")
        if manual:
            out.write(f"\n  Check by eye ({len(manual)}; these sites block automatic checks):\n")
            for r in manual:
                out.write(f"  {c('manual  ', 36)} {r.name:16} {r.url}\n")
        if unsure:
            out.write(f"\n  Unsure ({len(unsure)}; rate-limited or blocked):\n")
            for r in unsure:
                out.write(f"  {c('unsure  ', 33)} {r.name:16} {r.url}\n")
        if args.verbose:
            for r in results:
                if r.status in ("available", "error"):
                    out.write(f"  {r.status:8} {r.name:16} {r.url}\n")
        out.write(f"\n  -> found on {len(found)} site(s), {len(manual)} to check by eye\n")
    steps = plan.build("username", region=args.region, found_sites=found, manual_sites=manual)
    if args.json:
        return {"kind": "username", "username": name, "region": args.region,
                "found": [{"name": r.name, "url": r.url} for r in found],
                "manual": [{"name": r.name, "url": r.url} for r in manual]}
    print_plan(steps, out)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="footprint", description="See what's exposed about you online and how to clean it up.")
    ap.add_argument("value", nargs="*", help="an email, phone number or username (auto-detected)")
    ap.add_argument("--kind", choices=["email", "phone", "username"], help="force the type")
    ap.add_argument("--region", choices=["cis", "global", "us"], default="cis",
                    help="tailor sites and the plan (default: cis = Kazakhstan/CIS)")
    ap.add_argument("--no-net", action="store_true", help="skip network checks; just show the plan")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true", help="show every site checked, not just hits")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    if args.value == ["plan"]:
        print_plan(plan.build("general", region=args.region), sys.stdout)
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
