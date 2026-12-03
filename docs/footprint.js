// Shared logic, mirroring the Python package: input detection, phone metadata, and the
// clean-up plan. The big dataset (sites/brokers/deletions) is loaded from data.json so
// there's one source of truth. tests/ checks this agrees with Python.
import { md5 } from "./md5.js";

const EMAIL_RE = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/;
const PHONE_CHARS = /^[+\d][\d\s\-().]{5,}$/;
const USERNAME_RE = /^[A-Za-z0-9._\-]{2,40}$/;

export function kindOf(value) {
  const v = value.trim();
  if (v.includes("@") && EMAIL_RE.test(v)) return "email";
  const digits = v.replace(/\D/g, "");
  if (PHONE_CHARS.test(v) && digits.length >= 7 && digits.length <= 15) return "phone";
  if (USERNAME_RE.test(v)) return "username";
  return "unknown";
}
export const normEmail = (v) => v.trim().toLowerCase();
export const normPhone = (v) => (v.trim().startsWith("+") ? "+" : "") + v.replace(/\D/g, "");
export const normUser = (v) => v.trim().replace(/^@/, "");

// +7 is shared: Kazakh numbers continue with 6 or 7, Russian ones with 3, 4, 8 or 9.
export const CODES = {"1": "USA / Canada", "20": "Egypt", "27": "South Africa", "30": "Greece", "31": "Netherlands", "32": "Belgium", "33": "France", "34": "Spain", "36": "Hungary", "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria", "44": "United Kingdom", "45": "Denmark", "46": "Sweden", "47": "Norway", "48": "Poland", "49": "Germany", "51": "Peru", "52": "Mexico", "53": "Cuba", "54": "Argentina", "55": "Brazil", "56": "Chile", "57": "Colombia", "58": "Venezuela", "60": "Malaysia", "61": "Australia", "62": "Indonesia", "63": "Philippines", "64": "New Zealand", "65": "Singapore", "66": "Thailand", "81": "Japan", "82": "South Korea", "84": "Vietnam", "86": "China", "90": "Turkey", "91": "India", "92": "Pakistan", "93": "Afghanistan", "94": "Sri Lanka", "95": "Myanmar", "98": "Iran", "212": "Morocco", "213": "Algeria", "233": "Ghana", "234": "Nigeria", "254": "Kenya", "351": "Portugal", "352": "Luxembourg", "353": "Ireland", "358": "Finland", "370": "Lithuania", "371": "Latvia", "372": "Estonia", "373": "Moldova", "374": "Armenia", "375": "Belarus", "380": "Ukraine", "420": "Czechia", "421": "Slovakia", "852": "Hong Kong", "855": "Cambodia", "880": "Bangladesh", "971": "UAE", "972": "Israel", "992": "Tajikistan", "993": "Turkmenistan", "994": "Azerbaijan", "995": "Georgia", "996": "Kyrgyzstan", "998": "Uzbekistan"};
export const CIS = new Set(["Armenia", "Azerbaijan", "Belarus", "Georgia", "Kazakhstan", "Kyrgyzstan", "Moldova", "Russia", "Tajikistan", "Turkmenistan", "Ukraine", "Uzbekistan"]);

export function countryOf(digits) {
  if (digits.startsWith("7")) return "67".includes(digits[1] || "x") ? "Kazakhstan" : "Russia";
  for (const len of [3, 2, 1]) if (CODES[digits.slice(0, len)]) return CODES[digits.slice(0, len)];
  return null;
}

export function regionOf(country) {
  if (CIS.has(country)) return "cis";
  if (country === "USA / Canada") return "us";
  return country ? "global" : "cis";
}

export function phoneInspect(value) {
  const hasPlus = value.trim().startsWith("+");
  const digits = value.replace(/\D/g, "");
  const country = hasPlus ? countryOf(digits) : null;
  return { normalised: (hasPlus ? "+" : "") + digits, country, digits: digits.length, plausible: digits.length >= 7 && digits.length <= 15 };
}

export const gravatarHash = (email) => md5(new TextEncoder().encode(email.trim().toLowerCase()));

const TOOLS = {
  canary: ["Check your passwords for leaks", "https://zetatg.github.io/canary/"],
  haystack: ["Generate new strong passwords", "https://zetatg.github.io/haystack/"],
  lockdown: ["Work through a full privacy checklist", "https://zetatg.github.io/lockdown/"],
  scrub: ["Strip metadata from files before you post them", "https://zetatg.github.io/scrub/"],
};

function deletionLinks(data, region) {
  const local = data.deletions.filter((d) => d.region === region);
  const rest = data.deletions.filter((d) => d.region !== region);
  return [...local, ...rest].slice(0, 8).map((d) => [d.service, d.url]);
}

const RANK = { now: 0, soon: 1, ongoing: 2 };

// Mirrors footprint/plan.py. `data` is the parsed data.json.
export function buildPlan(data, kind, { region = "cis", breaches = [], foundSites = [], manualSites = [], gravatar = false, phoneCountry = null } = {}) {
  const steps = [];
  if (breaches.length) {
    steps.push({ priority: "now", title: `Your email is in ${breaches.length} known breach(es)`,
      detail: `Change the password on each breached site, and anywhere you reused that password. Turn on two-factor authentication. Breaches: ${breaches.slice(0, 12).join(", ")}${breaches.length > 12 ? " …" : ""}`,
      links: [TOOLS.canary, TOOLS.haystack] });
  } else if (kind === "email") {
    steps.push({ priority: "now", title: "Check this email against known breaches",
      detail: "footprint only does this with your own Have I Been Pwned API key. Either add one, or check free at the site below. If it shows up anywhere, change those passwords.",
      links: [["Have I Been Pwned", "https://haveibeenpwned.com/"], TOOLS.canary] });
  }
  if (gravatar) steps.push({ priority: "soon", title: "This email has a public Gravatar",
    detail: "Gravatar profiles are public and tie your email to a photo and sometimes a name and links. Review or minimise it.",
    links: [["Gravatar profile", "https://gravatar.com/profile"]] });
  const manualNote = manualSites.length ? ` ${manualSites.length} more sites block automatic checks — open those by eye.` : "";
  if (foundSites.length) {
    steps.push({ priority: "soon", title: `Accounts found under this username (${foundSites.length})`,
      detail: `These profiles are publicly linkable to the same handle, which lets anyone connect them. Delete the ones you don't use, and consider different handles for separate parts of your life. Found on: ${foundSites.slice(0, 15).map((s) => s.name || s).join(", ")}.${manualNote}`,
      links: deletionLinks(data, region) });
  } else if (kind === "username") {
    steps.push({ priority: "soon", title: "Audit accounts under this username",
      detail: "Run the footprint CLI to check it across sites automatically, or open the profile links. Delete accounts you no longer use." + manualNote,
      links: deletionLinks(data, region) });
  }
  if (phoneCountry && region !== "cis") steps.push({ priority: "soon", title: `Phone number (${phoneCountry})`,
    detail: "If your number is public anywhere, it's a strong identifier for SIM-swap and phishing. Remove it from social profiles, and use a secondary number for sign-ups where you can.", links: [] });
  for (const r of (data.regional || {})[region] || []) {
    if (r.kind === "any" || r.kind === kind || kind === "general")
      steps.push({ priority: r.priority, title: r.title, detail: r.detail, links: r.links.map((l) => [l[0], l[1]]) });
  }
  const google = data.brokers.filter((b) => b.region === "global");
  const us = data.brokers.filter((b) => b.region === "us");
  if (region === "us") {
    steps.push({ priority: "now", title: "Remove yourself from Google results & data brokers",
      detail: "Ask Google to remove pages that expose your contact details, then opt out of the big people-search sites.",
      links: [...google, ...us].map((b) => [b.name, b.optout]) });
  } else {
    steps.push({ priority: "now", title: "Remove your details from Google results",
      detail: "Ask Google to remove search results that show your phone number, address or email. It also alerts you when new ones appear.",
      links: google.map((b) => [b.name, b.optout]) });
    steps.push({ priority: "ongoing", title: "If you've lived in the US: opt out of data brokers",
      detail: "US people-search sites sell profiles built from public records. They rarely cover Kazakhstan, but if you've lived or studied in the US, opt out of the big ones.",
      links: us.slice(0, 8).map((b) => [b.name, b.optout]) });
  }
  steps.push({ priority: "ongoing", title: "Lock down what's left",
    detail: "Turn on 2FA everywhere, use a unique password per site, make social accounts private, and strip metadata from photos and documents before posting.",
    links: [TOOLS.lockdown, TOOLS.haystack, TOOLS.scrub] });
  return steps.map((s, i) => [s, i]).sort((x, y) => RANK[x[0].priority] - RANK[y[0].priority] || x[1] - y[1]).map((x) => x[0]);
}

// Browser-safe live checks ------------------------------------------------

export async function checkGravatar(email) {
  // a 200 (not the 404 fallback) means a public avatar exists for this address
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve(true);
    img.onerror = () => resolve(false);
    img.src = `https://gravatar.com/avatar/${gravatarHash(email)}?d=404&s=80`;
  });
}

// k-anonymity password breach check (Have I Been Pwned Pwned Passwords; free, CORS-ok).
// Only the first 5 chars of the SHA-1 ever leave the browser.
export async function checkPwnedPassword(password) {
  const buf = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(password));
  const hash = [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  const prefix = hash.slice(0, 5), suffix = hash.slice(5);
  const res = await fetch(`https://api.pwnedpasswords.com/range/${prefix}`);
  const text = await res.text();
  for (const line of text.split("\n")) {
    const [suf, count] = line.trim().split(":");
    if (suf === suffix) return parseInt(count, 10);
  }
  return 0;
}

// Profile links for a username, local-region sites first.
export function profileLinks(data, username, region = "cis") {
  const links = data.sites.map((s) => ({ name: s.name, cat: s.cat, region: s.region || null,
    manual: s.reliable === false, url: s.url.replace("{}", encodeURIComponent(username)) }));
  return links.sort((a, b) => (b.region === region) - (a.region === region) || a.name.localeCompare(b.name));
}
