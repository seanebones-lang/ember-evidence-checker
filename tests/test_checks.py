"""Offline tests: all ten checks against the sample-tool fixture.

The fixture deliberately contains disagreements (pricing $49 vs $59,
version 1.2.0 vs registry 1.1.0, an undocumented live tool, a tool named
in llms.txt but missing from docs) so the expected verdicts are known.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ember_checker import checks as c  # noqa: E402
from ember_checker.fetcher import FixtureFetcher, ToolSurfaces  # noqa: E402
from ember_checker.runner import run_tool  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample-tool")
BASE = "https://fixture.invalid"


def load_surfaces():
    tool = ToolSurfaces(
        name="sample/sample-tool", base_url=BASE,
        urls={
            "homepage": BASE + "/",
            "llms_txt": BASE + "/llms.txt",
            "server_card": BASE + "/server-card.json",
            "docs": BASE + "/docs.html",
            "registry": BASE + "/registry.json",
            "registry_text": BASE + "/registry.json",
            "tools_list": BASE + "/tools.json",
            "readme": BASE + "/readme.md",
        })
    fetcher = FixtureFetcher(FIXTURE)
    return tool.fetch_all(fetcher), fetcher, tool


class TestChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.fetcher, cls.tool = load_surfaces()

    def test_llms_txt_flags_tool_missing_from_docs(self):
        f = c.check_llms_txt(self.s)
        self.assertEqual(f.verdict, "disagrees")  # beta_write not in docs

    def test_server_card_agrees(self):
        self.assertEqual(c.check_server_card(self.s).verdict, "agrees")

    def test_live_tools_flags_undocumented(self):
        f = c.check_live_tools(self.s)
        self.assertEqual(f.verdict, "disagrees")  # gamma_hidden undocumented

    def test_registry_agreement_flags_version_drift(self):
        self.assertEqual(c.check_registry_agreement(self.s).verdict, "disagrees")

    def test_pricing_flags_drift(self):
        f = c.check_pricing(self.s)
        self.assertEqual(f.verdict, "disagrees")  # $49 homepage vs $59 llms.txt

    def test_badge_claims_agree_when_evidence_live(self):
        self.assertEqual(c.check_badge_claims(self.s, fetcher=self.fetcher).verdict, "agrees")

    def test_link_liveness_agrees(self):
        self.assertEqual(c.check_link_liveness(self.s, fetcher=self.fetcher).verdict, "agrees")

    def test_version_consistency_flags_registry(self):
        self.assertEqual(c.check_version_consistency(self.s).verdict, "disagrees")

    def test_identity_agrees(self):
        self.assertEqual(c.check_identity(self.s).verdict, "agrees")

    def test_freshness_reports_date(self):
        f = c.check_freshness(self.s)
        self.assertEqual(f.verdict, "agrees")
        self.assertIn("2026-11-01", f.quote_a)

    def test_missing_surfaces_are_unproven_not_crash(self):
        empty = {}
        for fn in c.ALL_CHECKS:
            if fn.__name__ in c.FETCHER_CHECKS:
                f = fn(empty, fetcher=self.fetcher)
            else:
                f = fn(empty)
            self.assertIn(f.verdict, ("unproven", "agrees"), fn.__name__)


class TestRunner(unittest.TestCase):
    def test_run_writes_report_and_log(self):
        import tempfile
        _, fetcher, tool = load_surfaces()
        with tempfile.TemporaryDirectory() as tmp:
            report = run_tool(tool, fetcher, tmp)
            self.assertEqual(len(report.findings), 10)
            self.assertTrue(os.path.exists(os.path.join(tmp, "sample_sample-tool.md")))
            self.assertTrue(os.path.exists(os.path.join(tmp, "run-log.json")))


class StubFetcher:
    """URL -> status map; anything unmapped is 404."""

    def __init__(self, statuses):
        self.statuses = statuses
        self.probed = []

    def fetch(self, url):
        from ember_checker.fetcher import FetchResult
        self.probed.append(url)
        return FetchResult(url=url, status=self.statuses.get(url, 404), text="")


def _surf(text, url="https://x.dev/llms.txt"):
    from ember_checker.fetcher import FetchResult
    return FetchResult(url=url, status=200, text=text)


class TestCardPathFallback(unittest.TestCase):
    """Day 2 fix (a): card may live at /.well-known/mcp.json, not only
    at /.well-known/mcp/server-card.json."""

    def test_alt_card_path_is_used(self):
        from ember_checker.fetcher import FetchResult
        surfaces = {
            "server_card": FetchResult(url="https://x.dev/.well-known/mcp/server-card.json",
                                       status=404, text=""),
            "server_card_alt": FetchResult(url="https://x.dev/.well-known/mcp.json",
                                           status=200,
                                           text='{"name": "x/tool", "version": "0.2.0"}'),
        }
        f = c.check_server_card(surfaces)
        self.assertEqual(f.verdict, "agrees")
        self.assertIn("0.2.0", f.quote_a)

    def test_from_base_registers_alt_path(self):
        tool = ToolSurfaces.from_base("t", "https://x.dev")
        self.assertEqual(tool.urls["server_card_alt"], "https://x.dev/.well-known/mcp.json")


class TestLinkHygiene(unittest.TestCase):
    """Day 2 fix (c), part 1: punctuation trim + placeholder detection."""

    def test_trailing_punctuation_trimmed(self):
        self.assertEqual(c.clean_url("https://x.dev/rejections.json."),
                         "https://x.dev/rejections.json")
        self.assertEqual(c.clean_url("https://x.dev/api/mcp,"),
                         "https://x.dev/api/mcp")
        self.assertEqual(c.clean_url("https://x.dev/a_(b)"), "https://x.dev/a_(b)")

    def test_trailing_backtick_from_code_span_trimmed(self):
        self.assertEqual(c.clean_url("https://x.dev/api/mcp`"), "https://x.dev/api/mcp")
        surfaces = {"llms_txt": _surf("Run `https://x.dev/ok` first")}
        fetcher = StubFetcher({"https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertEqual(fetcher.probed, ["https://x.dev/ok"])

    def test_placeholder_detection(self):
        self.assertTrue(c.is_placeholder_url("https://x.dev/changes.json?since=YYYY-MM-DD"))
        self.assertTrue(c.is_placeholder_url("https://x.dev/search.json?q="))
        self.assertTrue(c.is_placeholder_url("https://x.dev/tools/<slug>.json"))
        self.assertFalse(c.is_placeholder_url("https://x.dev/listings.json"))
        self.assertFalse(c.is_placeholder_url("https://x.dev/search.json?q=agent"))


class TestLinkLivenessFalsePositives(unittest.TestCase):
    """Day 2 fix (c), part 2: the three Day 1 false-positive classes."""

    def test_post_only_405_counts_live_not_dead(self):
        surfaces = {"llms_txt": _surf("Docs: https://x.dev/api/lead and https://x.dev/ok")}
        fetcher = StubFetcher({"https://x.dev/api/lead": 405, "https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertIn("method-only", f.quote_a)

    def test_placeholder_urls_are_skipped_not_probed(self):
        surfaces = {"llms_txt": _surf(
            "Since: https://x.dev/changes.json?since=YYYY-MM-DD · Real: https://x.dev/ok")}
        fetcher = StubFetcher({"https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertNotIn("https://x.dev/changes.json?since=YYYY-MM-DD", fetcher.probed)

    def test_trailing_punctuation_not_probed_verbatim(self):
        surfaces = {"llms_txt": _surf("See https://x.dev/ok.")}
        fetcher = StubFetcher({"https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertEqual(fetcher.probed, ["https://x.dev/ok"])

    def test_openapi_post_only_path_skipped(self):
        from ember_checker.fetcher import FetchResult
        surfaces = {
            "llms_txt": _surf("Lead: https://x.dev/api/lead · https://x.dev/ok"),
            "openapi": FetchResult(url="https://x.dev/openapi.json", status=200,
                                   text='{"paths": {"/api/lead": {"post": {}}}}'),
        }
        fetcher = StubFetcher({"https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertNotIn("https://x.dev/api/lead", fetcher.probed)

    def test_template_prefix_before_placeholder_is_skipped(self):
        surfaces = {"llms_txt": _surf(
            "One listing: https://x.dev/tools/<slug>.json · Real: https://x.dev/ok")}
        fetcher = StubFetcher({"https://x.dev/ok": 200})
        f = c.check_link_liveness(surfaces, fetcher=fetcher)
        self.assertEqual(f.verdict, "agrees")
        self.assertNotIn("https://x.dev/tools/", fetcher.probed)

    def test_genuinely_dead_link_still_disagrees(self):
        surfaces = {"llms_txt": _surf("Gone: https://x.dev/gone")}
        f = c.check_link_liveness(surfaces, fetcher=StubFetcher({}))
        self.assertEqual(f.verdict, "disagrees")


class TestFetcherHardening(unittest.TestCase):
    """Day 2 fix (b): curl fallback when urllib fails outright."""

    def test_curl_fallback_rescues_failed_urllib_fetch(self):
        import http.server
        import threading

        from ember_checker.fetcher import FetchResult, HttpFetcher

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'{"ok": true}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/thing.json"
            fetcher = HttpFetcher()
            fetcher._fetch_urllib = lambda u: FetchResult(url=u, status=None,
                                                          error="simulated urllib failure")
            result = fetcher.fetch(url)
            self.assertEqual(result.status, 200)
            self.assertIn('"ok": true', result.text)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
