import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("audit", Path(__file__).resolve().parents[1] / "scripts/audit-built-seo.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dist = Path(self.tmp.name)
        self.url = audit.ORIGIN + "/"
        self.dist.joinpath("robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: " + audit.SITEMAP)
        self.sitemap([self.url])

    def tearDown(self):
        self.tmp.cleanup()

    def sitemap(self, urls):
        self.dist.joinpath("sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
            "".join(f"<url><loc>{url}</loc></url>" for url in urls) + "</urlset>"
        )

    def page(self, canonical=None, extra="", h1="<h1>Water service</h1>"):
        self.dist.joinpath("index.html").write_text(
            '<html><head><title>Rainbow RO</title><meta name="description" content="RO services">'
            f'<link rel="canonical" href="{canonical or self.url}">'
            '<script type="application/ld+json">{"@type":"LocalBusiness"}</script>'
            f'{extra}</head><body>{h1}</body></html>'
        )

    def result(self):
        a = audit.Audit()
        a.built(self.dist)
        return a

    def test_valid(self):
        self.page()
        self.assertEqual(self.result().findings, [])

    def test_long_metadata_and_heading(self):
        self.page(h1="<h1>" + "a" * 71 + "</h1>")
        f = self.dist / "index.html"
        f.write_text(f.read_text().replace('content="RO services"', 'content="' + "a" * 156 + '"'))
        a = self.result()
        self.assertEqual([f["level"] for f in a.findings], ["warning", "warning"])
        self.assertTrue(any("155 characters" in f["detail"] for f in a.findings))

    def test_missing_security_headers(self):
        from email.message import Message
        headers = Message()
        headers["x-content-type-options"] = "nosniff"
        self.assertEqual(len(audit.absent_security_headers(headers)), 4)
        self.assertNotIn("X-Content-Type-Options", audit.absent_security_headers(headers))
        for name in audit.absent_security_headers(headers):
            headers[name] = "test"
        self.assertEqual(audit.absent_security_headers(headers), [])

    def test_wrong_canonical(self):
        self.page("https://rainbowafs.com/")
        self.assertTrue(any(f["level"] == "error" and "Canonical" in f["detail"] for f in self.result().findings))

    def test_noindex_and_bad_schema(self):
        self.page(extra='<meta name="robots" content="noindex,follow"><script type="application/ld+json">{bad}</script>')
        self.assertEqual(sum(f["level"] == "error" for f in self.result().findings), 2)

    def test_missing_and_duplicate_sitemap_pages(self):
        self.sitemap([self.url, self.url, audit.ORIGIN + "/missing"])
        self.page()
        self.assertEqual(sum(f["level"] == "error" for f in self.result().findings), 2)

    def test_missing_heading_warns(self):
        self.page(h1="")
        self.assertEqual([f["level"] for f in self.result().findings], ["warning"])

    def test_noncanonical_and_empty_sitemap(self):
        self.sitemap(["https://evil.example/"])
        self.assertEqual(self.result().findings[0]["level"], "error")
        self.sitemap([])
        self.assertEqual(self.result().findings[0]["level"], "error")

    def test_internal_link_warning(self):
        self.page(h1='<h1>RO</h1><a href="/missing">Test</a>')
        self.assertTrue(any("Review internal link" in f["detail"] for f in self.result().findings))


if __name__ == "__main__":
    unittest.main()
