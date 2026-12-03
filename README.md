# footprint

> ⚠️ **Beta — work in progress, needs improvement.** v1.1.0-beta: the site checks and
> clean-up links are still being refined. Treat results as a starting point, not the full picture.

See what's exposed about **you** online — from an email, phone number or username — and get
a prioritised, step-by-step plan to clean it up. **Built Kazakhstan/CIS-first**: VK, OK,
Telegram, Habr and other local sites, caller-ID apps like GetContact, eGov/Kaspi, OLX/Kolesa/Krisha
ads, and Kazakhstan's personal-data law — with a global and a US mode too.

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
- **Phone:** the country from its dialing code — including telling Kazakhstan (+7 6xx/7xx)
  apart from Russia — and a plausibility check.
- **Username:** profile links across 98 sites, local ones first (browsers can't read
  cross-site responses — that's what the CLI is for).
- **The plan:** prioritised *now / soon / ongoing* actions with real links, tailored to where you
  live (pick *Kazakhstan / CIS*, *Elsewhere* or *USA*):
  - **Kazakhstan / CIS:** hide your number in GetContact/Truecaller, secure eGov and Kaspi,
    delete old OLX/Kolesa/Krisha ads, lock down VK/OK/Mail.ru/Yandex, and use your right to
    deletion under the Law on Personal Data.
  - **Everywhere:** breach response, Google "results about you", account deletions, the companion tools.
  - **USA:** data-broker opt-outs up front (elsewhere they're an "if you've lived in the US" step).

**2. The command-line tool** — the real OSINT engine, run from your own machine:

```
$ footprint zetatg               # auto-detects: username, email or phone
Username: zetatg
  Checking 98 sites…
  FOUND    Habr             https://habr.com/ru/users/zetatg/
  FOUND    GitHub           https://github.com/zetatg

  Check by eye (32; these sites block automatic checks):
  manual   Telegram         https://t.me/zetatg
  ...
  -> found on 2 site(s), 32 to check by eye

Your clean-up plan
  [now]  Secure eGov and banking apps ...
  [soon] Accounts found under this username (2) ...
```

```
footprint you@example.com        # Gravatar + (with a key) breach check
footprint +77001234567           # phone metadata
footprint username zetatg --json
footprint plan                   # just the clean-up playbook
footprint zetatg --region global # cis (default), global or us
```

### How the username check stays accurate

Many sites answer `200 OK` even for accounts that don't exist, so a status code alone lies.
footprint decides per site:

- **404 / 410**, or a redirect away from the profile → *not there*.
- A page containing that site's own "not found" text (English or Russian, e.g. VK's
  *«Страница удалена либо ещё не создана»*) → *not there*.
- **403 / 429 / 999** (bot walls, rate limits) → *unsure*, never a false "found".
- Sites behind a login wall or rendered entirely in JavaScript (Telegram, Instagram, Dzen, …)
  are marked **check by eye** instead of guessed. You get the link; you look.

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
footprint/data.json       the dataset: 98 sites, opt-outs, deletion links, regional steps (one source of truth)
footprint/detect.py       work out if an input is an email, phone or username
footprint/phone_check.py  offline phone metadata (country from dialing code, KZ vs RU, region)
footprint/email_check.py  Gravatar + optional Have I Been Pwned
footprint/username_check.py  cross-site presence check (runs on your machine)
footprint/plan.py         the clean-up plan generator
docs/                     the web page; footprint.js mirrors the logic, data.json is copied from above
tests/                    Python + Node tests, incl. a full Python↔JS parity check (make_parity.py regenerates it)
```

```
python -m unittest discover -s tests -v
node --test "tests/*.test.mjs"
```

The web page and the CLI share the same detection, phone and plan logic, and a test checks
they agree (and that `docs/data.json` stays identical to the canonical copy).

## License

MIT
