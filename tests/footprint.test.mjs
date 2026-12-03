import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { kindOf, phoneInspect, buildPlan, gravatarHash } from "../docs/footprint.js";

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
  }
});

test("clean-up plan structure matches Python", () => {
  const sig = (steps) => steps.map((s) => [s.priority, s.title]);
  assert.deepEqual(sig(buildPlan(DATA, "email", { breaches: ["Adobe", "LinkedIn"], gravatar: true })), PAR.plans.email_breached);
  assert.deepEqual(sig(buildPlan(DATA, "username")), PAR.plans.username);
  assert.deepEqual(sig(buildPlan(DATA, "phone", { phoneCountry: "Russia / Kazakhstan" })), PAR.plans.phone);
  assert.deepEqual(sig(buildPlan(DATA, "general")), PAR.plans.general);
});

test("gravatar hash matches a known md5 vector", () => {
  assert.equal(gravatarHash("test@example.com"), "55502f40dc8b7c769880b10874abc9d0");
});

test("every plan link is https", () => {
  for (const k of ["email", "phone", "username", "general"]) {
    for (const s of buildPlan(DATA, k, { breaches: ["X"], gravatar: true, phoneCountry: "Kazakhstan" })) {
      for (const [, url] of s.links) assert.ok(url.startsWith("https://"), url);
    }
  }
});
