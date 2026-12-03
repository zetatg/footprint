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
        self.assertEqual(phone_check.inspect("+77028931377").country, "Russia / Kazakhstan")
        self.assertEqual(phone_check.inspect("+442079460958").country, "United Kingdom")
        self.assertEqual(phone_check.inspect("+998901234567").country, "Uzbekistan")  # 3-digit code
        self.assertIsNone(phone_check.inspect("77028931377").country)  # no +, can't assume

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


class Plan(unittest.TestCase):
    def test_breach_is_top_priority(self):
        steps = plan.build("email", breaches=["Adobe"])
        self.assertEqual(steps[0].priority, "now")
        self.assertIn("breach", steps[0].title.lower())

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
            for s in plan.build(kindv, breaches=["X"], gravatar=True, phone_country="Kazakhstan"):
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

    def test_plan_command(self):
        code, text = self.run_cli("plan")
        self.assertEqual(code, 0)
        self.assertIn("broker", text.lower())


if __name__ == "__main__":
    unittest.main()
