import {
  kindOf, normEmail, normPhone, normUser, phoneInspect, regionOf,
  buildPlan, checkGravatar, checkPwnedPassword, profileLinks,
} from "./footprint.js";

const $ = (id) => document.getElementById(id);
let DATA = null;

function el(tag, cls, html) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html != null) e.innerHTML = html;
  return e;
}

function card(title) {
  const c = el("div", "card");
  c.append(el("h3", null, title));
  return c;
}

function row(dot, text) {
  const r = el("div", "result-row");
  r.append(el("span", "dot " + dot));
  r.append(el("div", null, text));
  return r;
}

function linkRow(links) {
  const d = el("div", "links");
  for (const [label, url] of links) {
    const a = el("a");
    a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.textContent = label;
    d.append(a);
  }
  return d;
}

function renderPlan(steps) {
  $("steps").innerHTML = "";
  for (const s of steps) {
    const step = el("div", "step " + s.priority);
    step.append(el("div", "tag", s.priority));
    step.append(el("div", "t", s.title));
    step.append(el("div", "d", s.detail));
    if (s.links.length) step.append(linkRow(s.links));
    $("steps").append(step);
  }
  $("plan").hidden = false;
}

async function run() {
  const value = $("q").value.trim();
  const results = $("results");
  results.innerHTML = "";
  $("plan").hidden = true;
  if (!value) return;
  const kind = kindOf(value);
  $("kind").textContent = kind === "unknown"
    ? "Hmm — that doesn't look like an email, phone or username."
    : `Detected: ${kind}`;
  $("go").disabled = true;

  const region = $("region").value;
  let planOpts = { region };
  try {
    if (kind === "email") {
      const email = normEmail(value);
      const c = card("Email · " + email);
      results.append(c);
      const g = await checkGravatar(email);
      planOpts.gravatar = g;
      c.append(row(g ? "warn" : "ok", g
        ? "A <b>public Gravatar</b> exists for this address — it ties your email to a photo and often a name."
        : "No public Gravatar found for this address."));
      c.append(row("info", "Breach check can't run in a browser. Check free at " +
        "<a href='https://haveibeenpwned.com/' target='_blank' rel='noopener'>Have I Been Pwned</a>, " +
        "or run the <code>footprint</code> CLI with your own API key."));
    } else if (kind === "phone") {
      const info = phoneInspect(normPhone(value));
      planOpts.phoneCountry = info.country;
      if (info.country) planOpts.region = regionOf(info.country);
      const c = card("Phone · " + info.normalised);
      results.append(c);
      c.append(row(info.country ? "info" : "warn",
        info.country ? `Country from the dialing code: <b>${info.country}</b>.` : "Add <code>+</code> and the country code to identify the country."));
      c.append(row(info.plausible ? "ok" : "warn", `${info.digits} digits — ${info.plausible ? "a plausible length" : "an unusual length"}.`));
      c.append(row("info", "A browser can't look a number up in breach dumps. The plan below covers removing it from where it's public."));
    } else if (kind === "username") {
      const user = normUser(value);
      const c = card("Username · " + user);
      results.append(c);
      c.append(row("info", `A browser can't auto-check these (sites block cross-origin reads). Open each to see if it's you, or run <code>footprint username ${user}</code> to check all ${DATA.sites.length} automatically. Sites marked <b>check by eye</b> block automated checks even from the CLI.`));
      const links = profileLinks(DATA, user, region);
      const groups = [["Local sites", links.filter((p) => p.region === region)],
                      ["Everywhere else", links.filter((p) => p.region !== region)]];
      for (const [label, list] of groups) {
        if (!list.length) continue;
        if (groups[0][1].length) c.append(el("p", "profiles-h", label));
        const grid = el("div", "profiles");
        for (const p of list) {
          const a = el("a", p.region === region ? "local" : null);
          a.href = p.url; a.target = "_blank"; a.rel = "noopener noreferrer";
          a.textContent = p.name;
          const tag = el("span", p.manual ? "eye" : null);
          tag.textContent = p.manual ? "check by eye" : p.cat;
          a.append(tag);
          grid.append(a);
        }
        c.append(grid);
      }
    }

    // optional password exposure check (k-anonymity, safe)
    const pw = $("pw").value;
    if (pw) {
      const c = card("Password check");
      results.append(c);
      try {
        const n = await checkPwnedPassword(pw);
        c.append(row(n ? "bad" : "ok", n
          ? `This password has appeared in <b>${n.toLocaleString()}</b> known breaches. Stop using it everywhere.`
          : "This password wasn't found in the Pwned Passwords set. Still use a unique one per site."));
      } catch {
        c.append(row("warn", "Couldn't reach the password-breach service (needs a connection)."));
      }
    }

    renderPlan(buildPlan(DATA, kind === "unknown" ? "general" : kind, planOpts));
  } finally {
    $("go").disabled = false;
  }
}

$("form").addEventListener("submit", (e) => { e.preventDefault(); run(); });

(async () => {
  DATA = await fetch("data.json").then((r) => r.json());
})();
