import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { kindOf, phoneInspect, regionOf, buildPlan, gravatarHash, profileLinks } from "../docs/footprint.js";

const ROOT = new URL("..", import.meta.url).pathname;
const DATA = JSON.parse(readFileSync(ROOT + "docs/data.json", "utf8"));
const CANON = JSON.parse(readFileSync(ROOT + "footprint/data.json", "utf8"));
const PAR = JSON.parse(readFileSync(ROOT + "tests/parity.json", "utf8"));

test("docs/data.json matches the canonical footprint/data.json", () => {
  assert.deepEqual(DATA, CANON);
});

test("input detection matches Python", () => {
  for (const r of PAR.kinds) assert.equal(kindOf(r.v), r.kind, r.v);
});

test("phone metadata matches Python", () => {
  for (const p of PAR.phones) {
    const r = phoneInspect(p.v);
    assert.equal(r.country, p.country, p.v);
    assert.equal(r.digits, p.digits, p.v);
    assert.equal(r.plausible, p.plausible, p.v);
    assert.equal(r.normalised, p.normalised, p.v);
    assert.equal(regionOf(r.country), p.region, p.v);
  }
});

test("clean-up plan structure matches Python in every region", () => {
  const sig = (steps) => steps.map((s) => [s.priority, s.title]);
  for (const region of ["cis", "global", "us"]) {
    const P = PAR.plans[region];
    assert.deepEqual(sig(buildPlan(DATA, "email", { region, breaches: ["Adobe", "LinkedIn"], gravatar: true })), P.email_breached, region);
    assert.deepEqual(sig(buildPlan(DATA, "username", { region })), P.username, region);
    assert.deepEqual(sig(buildPlan(DATA, "phone", { region, phoneCountry: "Kazakhstan" })), P.phone, region);
    assert.deepEqual(sig(buildPlan(DATA, "general", { region })), P.general, region);
  }
});

test("profile links put local sites first and flag manual ones", () => {
  const links = profileLinks(DATA, "zetatg", "cis");
  const firstOther = links.findIndex((l) => l.region !== "cis");
  assert.ok(firstOther > 0);
  assert.ok(links.slice(firstOther).every((l) => l.region !== "cis"));
  assert.ok(links.find((l) => l.name === "Telegram").manual);
  assert.equal(links.length, DATA.sites.length);
});

test("gravatar hash matches a known md5 vector", () => {
  assert.equal(gravatarHash("test@example.com"), "55502f40dc8b7c769880b10874abc9d0");
});

test("every plan link is https", () => {
  for (const k of ["email", "phone", "username", "general"]) {
    for (const region of ["cis", "global", "us"]) for (const s of buildPlan(DATA, k, { region, breaches: ["X"], gravatar: true, phoneCountry: "Kazakhstan" })) {
      for (const [, url] of s.links) assert.ok(url.startsWith("https://"), url);
    }
  }
});
