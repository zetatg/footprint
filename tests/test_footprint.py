import io
import json
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from footprint import detect, email_check, phone_check, plan, username_check  # noqa: E402
from footprint.__main__ import main  # noqa: E402


class Detect(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(detect.kind("me@example.com"), "email")
        self.assertEqual(detect.kind("first.last+tag@sub.domain.co"), "email")
        self.assertEqual(detect.kind("+7 702 893 1377"), "phone")
        self.assertEqual(detect.kind("+442079460958"), "phone")
        self.assertEqual(detect.kind("07700900123"), "phone")
        self.assertEqual(detect.kind("zetatg"), "username")
        self.assertEqual(detect.kind("cool_dev-99"), "username")
        self.assertEqual(detect.kind("not a thing!!"), "unknown")
        self.assertEqual(detect.kind("a"), "unknown")  # too short

    def test_normalise(self):
        self.assertEqual(detect.normalise_email(" ME@Example.COM "), "me@example.com")
        self.assertEqual(detect.normalise_phone("+7 (702) 893-13-77"), "+77028931377")
        self.assertEqual(detect.normalise_username("@zetatg"), "zetatg")


class Phone(unittest.TestCase):
    def test_country_from_code(self):
        self.assertEqual(phone_check.inspect("+77028931377").country, "Kazakhstan")
        self.assertEqual(phone_check.inspect("+77272501234").country, "Kazakhstan")  # Almaty landline
        self.assertEqual(phone_check.inspect("+79161234567").country, "Russia")
        self.assertEqual(phone_check.inspect("+996555123456").country, "Kyrgyzstan")
        self.assertEqual(phone_check.inspect("+442079460958").country, "United Kingdom")
        self.assertEqual(phone_check.inspect("+998901234567").country, "Uzbekistan")  # 3-digit code
        self.assertIsNone(phone_check.inspect("77028931377").country)  # no +, can't assume

    def test_region_of(self):
        self.assertEqual(phone_check.region_of("Kazakhstan"), "cis")
        self.assertEqual(phone_check.region_of("Uzbekistan"), "cis")
        self.assertEqual(phone_check.region_of("USA / Canada"), "us")
        self.assertEqual(phone_check.region_of("Germany"), "global")
        self.assertEqual(phone_check.region_of(None), "cis")

    def test_plausible(self):
        self.assertTrue(phone_check.inspect("+77028931377").plausible)
        self.assertFalse(phone_check.inspect("+12").plausible)


class Email(unittest.TestCase):
    def test_gravatar_hash_vector(self):
        self.assertEqual(email_check.gravatar_hash("test@example.com"), "55502f40dc8b7c769880b10874abc9d0")
        self.assertEqual(email_check.gravatar_hash(" Test@Example.com "), "55502f40dc8b7c769880b10874abc9d0")

    def test_gravatar_check_mocked(self):
        ok = mock.MagicMock(); ok.__enter__.return_value.status = 200
        self.assertTrue(email_check.check_gravatar("a@b.com", opener=lambda *a, **k: ok))
        import urllib.error
        def raise404(*a, **k):
            raise urllib.error.HTTPError("u", 404, "nf", {}, None)
        self.assertFalse(email_check.check_gravatar("a@b.com", opener=raise404))

    def test_hibp_mocked(self):
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = b'[{"Name":"Adobe"},{"Name":"LinkedIn"}]'
        import json as _j
        with mock.patch("json.load", return_value=[{"Name": "Adobe"}, {"Name": "LinkedIn"}]):
            self.assertEqual(email_check.check_hibp("a@b.com", "key", opener=lambda *a, **k: resp), ["Adobe", "LinkedIn"])
        import urllib.error
        def raise404(*a, **k):
            raise urllib.error.HTTPError("u", 404, "nf", {}, None)
        self.assertEqual(email_check.check_hibp("a@b.com", "key", opener=raise404), [])


class Username(unittest.TestCase):
    def test_build_url(self):
        self.assertEqual(username_check.build_url("https://x.com/{}", "zetatg"), "https://x.com/zetatg")
        self.assertEqual(username_check.build_url("https://{}.substack.com", "me"), "https://me.substack.com")

    def test_classify(self):
        self.assertEqual(username_check.classify(404, ""), "available")
        self.assertEqual(username_check.classify(200, "<h1>profile</h1>"), "found")
        self.assertEqual(username_check.classify(200, "Sorry, this page isn't available."), "available")
        self.assertEqual(username_check.classify(429, ""), "unsure")
        self.assertEqual(username_check.classify(403, ""), "unsure")
        self.assertEqual(username_check.classify(None, "", error=True), "error")
        self.assertEqual(username_check.classify(999, ""), "unsure")  # LinkedIn's bot wall
        self.assertEqual(username_check.classify(410, ""), "available")

    def test_classify_site_rules(self):
        vk = {"name": "VK", "absent": ["Страница удалена либо ещё не создана"]}
        self.assertEqual(username_check.classify(200, "<p>Страница удалена либо ещё не создана</p>", vk), "available")
        self.assertEqual(username_check.classify(200, "<p>Иван Петров</p>", vk), "found")
        self.assertEqual(username_check.classify(200, "Пользователь не найден"), "available")  # generic RU marker
        tg = {"name": "Telegram", "reliable": False}
        self.assertEqual(username_check.classify(200, "anything", tg), "manual")
        self.assertEqual(username_check.classify(404, "", tg), "manual")

    def test_classify_redirect_away(self):
        self.assertEqual(username_check.classify(200, "home", {}, "zetatg", "https://site.com/"), "available")
        self.assertEqual(username_check.classify(200, "hi", {}, "zetatg", "https://site.com/ZetaTG"), "found")

    def test_check_with_fake_network(self):
        sites = [{"name": "A", "cat": "x", "url": "https://a/{}"},
                 {"name": "B", "cat": "x", "url": "https://b/{}"}]
        def fake_fetch(site, username, timeout):
            return username_check.SiteResult(site["name"], site["url"], site["cat"],
                                             "found" if site["name"] == "A" else "available")
        with mock.patch.object(username_check, "_fetch", fake_fetch):
            res = username_check.check("zetatg", sites=sites)
        self.assertEqual(res[0].status, "found")  # found sorts first
        self.assertEqual([r.name for r in res], ["A", "B"])

    def test_cis_sites_sort_first(self):
        sites = [{"name": "Zed", "cat": "x", "url": "https://z/{}"},
                 {"name": "VK", "cat": "social", "url": "https://vk.com/{}", "region": "cis"}]
        def fake_fetch(site, username, timeout):
            return username_check.SiteResult(site["name"], site["url"], site["cat"], "found", site.get("region"))
        with mock.patch.object(username_check, "_fetch", fake_fetch):
            res = username_check.check("zetatg", sites=sites, region="cis")
        self.assertEqual(res[0].name, "VK")


class Plan(unittest.TestCase):
    def test_breach_is_top_priority(self):
        steps = plan.build("email", breaches=["Adobe"])
        self.assertEqual(steps[0].priority, "now")
        self.assertIn("breach", steps[0].title.lower())

    def test_cis_regional_steps(self):
        titles = [s.title for s in plan.build("phone", phone_country="Kazakhstan")]
        self.assertIn("Hide your number in caller-ID apps", titles)
        self.assertIn("Delete old classified ads", titles)
        u = [s.title for s in plan.build("username")]
        self.assertNotIn("Hide your number in caller-ID apps", u)  # phone-only step
        self.assertIn("Lock down Russian-language accounts", u)

    def test_us_brokers_only_upfront_for_us(self):
        cis = plan.build("general")
        broker = next(s for s in cis if "data brokers" in s.title)
        self.assertEqual(broker.priority, "ongoing")
        us = plan.build("general", region="us")
        self.assertEqual(next(s for s in us if "data brokers" in s.title).priority, "now")
        self.assertFalse(any("caller-ID" in s.title for s in us))

    def test_steps_sorted_by_priority(self):
        rank = {"now": 0, "soon": 1, "ongoing": 2}
        for r in ("cis", "global", "us"):
            p = [rank[s.priority] for s in plan.build("general", region=r)]
            self.assertEqual(p, sorted(p))

    def test_manual_sites_mentioned(self):
        m = [username_check.SiteResult("Telegram", "https://t.me/z", "social", "manual")]
        steps = plan.build("username", manual_sites=m)
        self.assertTrue(any("by eye" in s.detail for s in steps))

    def test_always_includes_brokers_and_lockdown(self):
        titles = " ".join(s.title.lower() for s in plan.build("general"))
        self.assertIn("broker", titles)
        self.assertIn("lock down", titles)

    def test_username_findings_listed(self):
        r = username_check.SiteResult("GitHub", "https://github.com/z", "dev", "found")
        steps = plan.build("username", found_sites=[r])
        self.assertTrue(any("GitHub" in s.detail for s in steps))

    def test_every_link_is_https(self):
        for kindv in ("email", "phone", "username", "general"):
            for region in ("cis", "global", "us"):
                for s in plan.build(kindv, region=region, breaches=["X"], gravatar=True, phone_country="Kazakhstan"):
                    for _, url in s.links:
                        self.assertTrue(url.startswith("https://"), url)


class Data(unittest.TestCase):
    def test_data_integrity(self):
        d = username_check.DATA
        names = [s["name"] for s in d["sites"]]
        self.assertEqual(len(names), len(set(names)), "duplicate site names")
        for s in d["sites"]:
            self.assertIn("{}", s["url"])
            self.assertTrue(s["url"].startswith("https://"))
        self.assertGreaterEqual(len(d["sites"]), 95)
        self.assertGreaterEqual(sum(s.get("region") == "cis" for s in d["sites"]), 10)
        for s in d["sites"]:
            self.assertIn(s.get("reliable", True), (True, False))
            for m in s.get("absent", []):
                self.assertIsInstance(m, str)
        for b in d["brokers"]:
            self.assertIn(b["region"], ("global", "us"))
        for steps in d["regional"].values():
            for r in steps:
                self.assertIn(r["priority"], ("now", "soon", "ongoing"))
                self.assertIn(r["kind"], ("any", "phone", "email", "username"))
                for _, url in r["links"]:
                    self.assertTrue(url.startswith("https://"), url)
        for group in ("brokers", "deletions"):
            for item in d[group]:
                url = item.get("optout") or item.get("url")
                self.assertTrue(url.startswith("https://"), url)


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue() + err.getvalue()

    def test_phone_auto(self):
        code, text = self.run_cli("+77028931377", "--no-net")
        self.assertEqual(code, 0)
        self.assertIn("Kazakhstan", text)
        self.assertIn("clean-up plan", text)

    def test_unknown(self):
        code, text = self.run_cli("!!!garbage!!!")
        self.assertEqual(code, 2)
        self.assertIn("couldn't tell", text)

    def test_email_json_mocked(self):
        with mock.patch.object(email_check, "check_gravatar", return_value=True):
            code, text = self.run_cli("me@example.com", "--json")
        data = json.loads(text[text.index("{"):])
        self.assertEqual(data["kind"], "email")
        self.assertTrue(data["gravatar"])

    def test_username_mocked_network(self):
        fake = [username_check.SiteResult("GitHub", "https://github.com/z", "dev", "found")]
        with mock.patch.object(username_check, "check", return_value=fake):
            code, text = self.run_cli("zetatg")
        self.assertIn("found on 1", text)

    def test_username_manual_listed(self):
        fake = [username_check.SiteResult("GitHub", "https://github.com/z", "dev", "found"),
                username_check.SiteResult("Telegram", "https://t.me/z", "social", "manual", "cis")]
        with mock.patch.object(username_check, "check", return_value=fake) as chk:
            code, text = self.run_cli("zetatg", "--json")
        self.assertEqual(chk.call_args.kwargs["region"], "cis")
        data = json.loads(text[text.index("{\n"):])
        self.assertEqual(data["manual"], [{"name": "Telegram", "url": "https://t.me/z"}])

    def test_region_flag(self):
        code, text = self.run_cli("plan", "--region", "us")
        self.assertIn("Remove yourself from Google results & data brokers", text)
        code, text = self.run_cli("plan")
        self.assertIn("caller-ID", text)

    def test_phone_json_region(self):
        code, text = self.run_cli("+79161234567", "--json")
        data = json.loads(text[text.index("{"):])
        self.assertEqual((data["country"], data["region"]), ("Russia", "cis"))

    def test_plan_command(self):
        code, text = self.run_cli("plan")
        self.assertEqual(code, 0)
        self.assertIn("broker", text.lower())


if __name__ == "__main__":
    unittest.main()
