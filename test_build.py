import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit
import build


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a":
            self.links.append(urlsplit(attrs["href"]))


class Site(unittest.TestCase):
    def test_links(self):
        pages = {p: Links(p) for p in build.ROOT.rglob("*.html")}
        self.assertIn(build.ROOT / "breaches/index.html", pages)
        for path, page in pages.items():
            for link in page.links:
                if link.scheme:
                    self.assertEqual(link.scheme, "https")
                    continue
                target = (path.parent / link.path).resolve() if link.path else path
                self.assertIn(target, pages, str(path))
                if link.fragment:
                    self.assertIn(link.fragment, pages[target].ids)

    def test_reports(self):
        cases = build.read_cases()
        generated = build.tracker_pages(cases)
        for slug, case in cases.items():
            report = generated[f"breaches/{slug}.html"]
            self.assertIn(build.safe(case["name"]), report)
            self.assertIn(f'href="{slug}.html"', generated["breaches/index.html"])
            self.assertEqual(report.count("<li>"), len(case["timeline"]))

    def test_escaping(self):
        self.assertIn("&lt;svg", build.badge("<svg>"))
        case = next(iter(build.read_cases().values()))
        case["actor"] = '"><script>'
        self.assertIn("&gt;&lt;script&gt;", build.case_page(case))
        case["sources"][0]["url"] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            build.case_page(case)
