# footprint

> ⚠️ **Beta — work in progress, needs improvement.** Early version: the checks and the
> opt-out/deletion links are still being refined and some are US-centric. Treat results as a
> starting point, not the full picture.

See what's exposed about **you** online — from an email, phone number or username — and get
a prioritised, step-by-step plan to clean it up.

> **This is a self-assessment tool.** Use it on your own identifiers to shrink your own
> digital footprint. It is not built for profiling other people, and it **never invents
> results** — if a check can't be done, it tells you so instead of making something up.

**Live page:** https://zetatg.github.io/footprint/ (runs in your browser; nothing you type is stored)

![footprint showing a Gravatar hit, a breached password, and a colour-coded clean-up plan](docs/screenshot.png)

## Two layers

**1. The web page** — paste an email, phone or username and it runs the checks a browser can
safely do, then builds your clean-up plan:
- **Email:** whether a public Gravatar ties your address to a photo/name, plus breach guidance.
- **Password (optional):** checks a password you use against *Have I Been Pwned* using
  k-anonymity — only the first 5 characters of its SHA-1 ever leave your browser.
- **Phone:** the country from its dialing code and a plausibility check.
- **Username:** direct profile links across 38 sites to check by eye (browsers can't read
  cross-site responses — that's what the CLI is for).
- **The plan:** prioritised *now / soon / ongoing* actions with real links — breach response,
  Google "results about you", data-broker opt-outs, account deletions, and the companion tools.

**2. The command-line tool** — the real OSINT engine, run from your own machine:

```
$ footprint zetatg               # auto-detects: username, email or phone
Username: zetatg
  Checking 38 sites…
  FOUND    GitHub           https://github.com/zetatg
  FOUND    Reddit           https://www.reddit.com/user/zetatg
  -> found on 2 site(s)

Your clean-up plan
  [soon] Accounts found under this username (2) ...
  [now]  Remove yourself from Google results & data brokers ...
```

```
footprint you@example.com        # Gravatar + (with a key) breach check
footprint +77001234567           # phone metadata
footprint username zetatg --json
footprint plan                   # just the clean-up playbook
```

A breach check uses the official Have I Been Pwned API and your own key
(`export FOOTPRINT_HIBP_KEY=...`). Without a key, footprint points you to the free site
rather than guessing.

## Why some checks only work in the CLI

A static web page can't query breach APIs (they need a paid key, server-side) or check a
username across sites (browsers block reading cross-origin responses — this is exactly why
tools like Sherlock are command-line). footprint is honest about this split instead of
faking the parts a browser can't do.

## Part of a privacy toolkit

footprint links straight into the other tools in this account:
[canary](https://github.com/zetatg/canary) (password leaks),
[haystack](https://github.com/zetatg/haystack) (strong passwords),
[lockdown](https://github.com/zetatg/lockdown) (privacy checklist),
[scrub](https://github.com/zetatg/scrub) (metadata removal).

## Code

```
footprint/data.json       the dataset: sites, data-broker opt-outs, deletion links (one source of truth)
footprint/detect.py       work out if an input is an email, phone or username
footprint/phone_check.py  offline phone metadata (country from dialing code)
footprint/email_check.py  Gravatar + optional Have I Been Pwned
footprint/username_check.py  cross-site presence check (runs on your machine)
footprint/plan.py         the clean-up plan generator
docs/                     the web page; footprint.js mirrors the logic, data.json is copied from above
tests/                    Python + Node tests, incl. a full Python↔JS parity check
```

```
python -m unittest discover -s tests -v
node --test "tests/*.test.mjs"
```

The web page and the CLI share the same detection, phone and plan logic, and a test checks
they agree (and that `docs/data.json` stays identical to the canonical copy).

## License

MIT
