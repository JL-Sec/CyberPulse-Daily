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
    def test_collapsed_stories(self):
        cases = build.read_cases()
        for path in (build.ROOT / "editions").glob("*.json"):
            day = build.load(path, cases)
            html = (build.ROOT / day["url"]).read_text(encoding="utf8")
            self.assertEqual(
                html.count('<details class="story"><summary>'), day["count"]
            )
            for article in day["articles"]:
                self.assertIn(article, html)
                self.assertIn("</summary><p>", article)
                self.assertIn("</div></details></article>", article)

    def test_app_assets(self):
        import json
        import struct

        manifest = json.loads((build.ROOT / "manifest.webmanifest").read_text())
        self.assertEqual(manifest["display"], "standalone")
        self.assertTrue((build.ROOT / manifest["start_url"]).is_file())
        self.assertTrue((build.ROOT / "sw.js").is_file())
        for icon in manifest["icons"] + [
            {"src": "icons/pulse-180.png", "sizes": "180x180"}
        ]:
            data = (build.ROOT / icon["src"]).read_bytes()
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual(icon["sizes"], f"{width}x{height}")
        for page in build.ROOT.rglob("*.html"):
            prefix = "../" * len(page.parent.relative_to(build.ROOT).parts)
            html = page.read_text(encoding="utf8")
            self.assertIn(f'href="{prefix}manifest.webmanifest"', html)
            self.assertIn(f'href="{prefix}icons/pulse-180.png"', html)

    def test_locator(self):
        self.assertIn("translate(355.8 71.2)", build.country_map("UK"))
        self.assertEqual(build.country_map("Unknown"), "")
        for country in (
            "UK",
            "US",
            "Ireland",
            "Canada",
            "Japan",
            "Australia",
            "Switzerland",
            "Netherlands",
        ):
            self.assertIn(f"<strong>{country}</strong>", build.country_map(country))

    def test_globes(self):
        cases = build.read_cases()
        pages = build.tracker_pages(cases)
        self.assertNotIn("<canvas", pages["breaches/index.html"])
        for slug, case in cases.items():
            report = pages[f"breaches/{slug}.html"]
            if case["country"] in build.WORLD["points"]:
                self.assertIn("<canvas hidden", report)
                self.assertIn('viewBox="0 0 720 300"', report)
                self.assertIn("prefers-reduced-motion", report)
                self.assertIn(build.GLOBE_JS, report)

    def test_public_share_targets(self):
        cases = build.read_cases()
        for path in (build.ROOT / "editions").glob("*.json"):
            day = build.load(path, cases)
            for number, story in enumerate(day["stories"], 1):
                url = build.SITE + story["path"]
                html = (build.ROOT / story["path"]).read_text(encoding="utf8")
                self.assertIn(
                    f'class="share" href="{url}"', day["articles"][number - 1]
                )
                self.assertIn(f'property="og:url" content="{url}"', html)
                self.assertIn(f'property="og:title" content="{story["title"]}"', html)
                self.assertIn(story["body"], html)
                self.assertIn(f'.html#story-{number}"', html)
        for case in cases.values():
            url = build.SITE + case["path"]
            html = (build.ROOT / case["path"]).read_text(encoding="utf8")
            self.assertIn(f'class="share" href="{url}"', html)
            self.assertIn(f'property="og:url" content="{url}"', html)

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

    def test_activity_order(self):
        cases = build.read_cases()
        a, b = list(cases)[:2]
        cases = {a: cases[a], b: cases[b]}
        for day, case in enumerate(cases.values(), 1):
            case.pop("updated_at", None)
            case["added_at"] = f"2026-12-0{day}T12:00:00Z"
        cases[a]["reviewed"] = "2026-12-04"

        def position_order():
            page = build.tracker_pages(cases)["breaches/index.html"]
            return sorted(cases, key=lambda slug: page.index(f'href="{slug}.html"'))

        self.assertEqual(position_order(), [b, a])
        cases[a]["updated_at"] = "2026-12-03T12:00:00Z"
        self.assertEqual(position_order(), [a, b])
        for invalid in ("2026-12-01T12:00:00Z", "2026-12-01", "2026-02-30T00:00:00Z"):
            cases[a]["updated_at"] = invalid
            with self.assertRaises(ValueError):
                build.activity(cases[a])

    def test_breach_requires_report(self):
        import json
        import tempfile
        path = next((build.ROOT / "editions").glob("*.json"))
        edition = json.loads(path.read_text(encoding="utf8"))
        story = edition["stories"][0]
        story["tag"] = "Breach"
        story.pop("incident", None)
        with tempfile.TemporaryDirectory() as folder:
            draft = type(path)(folder) / path.name
            draft.write_text(json.dumps(edition), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "needs an incident report"):
                build.load(draft, {})

    def test_escaping(self):
        self.assertIn("&lt;svg", build.badge("<svg>"))
        case = next(iter(build.read_cases().values()))
        case["actor"] = '"><script>'
        self.assertIn("&gt;&lt;script&gt;", build.case_page(case))
        case["sources"][0]["url"] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            build.case_page(case)


class ScheduleAndBuild(unittest.TestCase):
    def test_schedule(self):
        from datetime import date, timedelta
        from reviews import due

        week = [date(2026, 12, 14) + timedelta(days=i) for i in range(7)]
        self.assertTrue(all(due("Investigating", day) for day in week))
        self.assertEqual([day for day in week if due("Contained", day)], week[:1])
        for status in ("Restored", "Remediated", "Impact assessed", "Closed"):
            self.assertFalse(any(due(status, day) for day in week))

    def test_incremental(self):
        import json
        import shutil
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in (
                "style.css",
                "controls.js",
                "build.py",
                "briefing.css",
                "briefing.js",
            ):
                shutil.copy(build.ROOT / name, root)
            for folder in ("editions", "incidents"):
                shutil.copytree(build.ROOT / folder, root / folder)
            with patch.object(build, "ROOT", root):
                build.build()
                with (
                    patch.object(build, "case_page") as render,
                    patch.object(Path, "write_bytes") as write,
                ):
                    build.build()
                    render.assert_not_called()
                    write.assert_not_called()
                report = next((root / "breaches").glob("jagex.html"))
                original = report.read_bytes()
                report.write_bytes(b"damaged")
                build.build()
                self.assertEqual(report.read_bytes(), original)
                path = root / "editions/2026-12-14.json"
                data = json.loads(path.read_text(encoding="utf8"))
                data["stories"] = data["stories"][:1] * 6
                path.write_text(json.dumps(data), encoding="utf8")
                with self.assertRaises(ValueError):
                    build.build()
