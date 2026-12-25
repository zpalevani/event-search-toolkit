import sys
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import check_site
import page_type
from check_site import check_page, check_sitemap, explain_error, write_report
from page_type import suggest
from site_checks import event_notes, main_address_problem, sitemap_notes

TODAY = date(2026, 12, 25)
SITE = "https://www.example.com"


def page(path, body="", canonical=None):
    address = SITE + path
    tag = f'<link rel="canonical" href="{canonical or address}">'
    return check_page(address, tag + body, TODAY, loaded_from=address)


def links(*addresses):
    return "".join(f'<a href="{address}">x</a>' for address in addresses)


class MainAddress(unittest.TestCase):
    def test_problems_are_found(self):
        loaded = SITE + "/about"
        cases = {
            "https://www.example.com/about": "",
            "/about": "",
            "": "",
            "http://www.example.com/about": "older http://",
            "https://example.com/about": "uses example.com",
            "https://staging.example.net/about": "another site",
        }
        for canonical, expected in cases.items():
            problem = main_address_problem(canonical, loaded)
            self.assertEqual(bool(problem), bool(expected), canonical)
            self.assertIn(expected, problem)

    def test_saved_files_only_report_http(self):
        self.assertIn("older http://", main_address_problem("http://example.com/", ""))
        self.assertEqual(main_address_problem("https://example.com/", ""), "")

    def test_a_site_without_https_is_not_told_off(self):
        self.assertEqual(main_address_problem("http://example.com/a", "http://example.com/a"), "")


class Sitemap(unittest.TestCase):
    def test_other_site_is_reported(self):
        notes = sitemap_notes(SITE + "/sitemap.xml", ["http://test-copy.example.net/"], [])
        self.assertIn("1 of its 1 addresses are on another site (test-copy.example.net)", notes[0])

    def test_many_unlisted_pages_are_reported(self):
        home = page("/", links(*[f"/page-{number}" for number in range(6)]))
        notes = sitemap_notes(SITE + "/sitemap.xml", [SITE + "/"], [home])
        self.assertIn("at least 6 more", notes[0])

    def test_a_good_sitemap_is_quiet(self):
        listed = [f"https://example.com/page-{number}/" for number in range(6)]
        ignored = links("/search", "/file.pdf", "/page-1?sort=new", "https://other.com/a", "mailto:a@example.com")
        home = page("/", links(*[f"http://www.example.com/page-{number}" for number in range(6)]) + ignored)
        self.assertEqual(sitemap_notes(SITE + "/sitemap.xml", listed, [home]), [])

    def test_other_site_is_never_loaded(self):
        loaded = []

        def fake_download(url):
            loaded.append(url)
            if url.endswith("sitemap.xml"):
                return url, (
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    "<url><loc>http://test-copy.example.net/</loc></url></urlset>"
                )
            return url, "<title>Home</title>"

        with mock.patch.object(check_site, "download", fake_download), mock.patch.object(check_site, "PAUSE_SECONDS", 0):
            results, notes = check_sitemap(SITE + "/sitemap.xml")
        self.assertEqual(loaded, [SITE + "/sitemap.xml", SITE + "/"])
        self.assertEqual((len(results), len(notes)), (1, 1))


class PagesThatDoNotLoad(unittest.TestCase):
    def error(self, code):
        return urllib.error.HTTPError(SITE, code, "Reason", {}, None)

    def test_errors_are_explained(self):
        cases = {404: "doesn't exist", 410: "doesn't exist", 403: "refused", 429: "refused", 503: "Try again later"}
        for code, expected in cases.items():
            message = explain_error(self.error(code))
            self.assertIn(expected, message)
            self.assertIn(str(code), message)
        self.assertEqual(explain_error(ValueError("Not a sitemap")), "Not a sitemap")

    def test_a_dead_link_is_not_called_a_broken_label(self):
        def fake_download(url):
            if url.endswith("sitemap.xml"):
                return url, (
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f"<url><loc>{SITE}/gone</loc></url></urlset>"
                )
            raise self.error(404)

        with mock.patch.object(check_site, "download", fake_download), mock.patch.object(check_site, "PAUSE_SECONDS", 0):
            results, _ = check_sitemap(SITE + "/sitemap.xml")
        self.assertEqual((results[0]["action"], results[0]["status"]), (page_type.NOT_LOADED, "Not loaded"))


class MissingEvents(unittest.TestCase):
    def test_home_page_sites_are_suggested(self):
        home = page("/", links("https://venue.example.org/", "https://www.linkedin.com/company/x", "/about"))
        other = page("/news/a", links("https://unrelated.example.net/"))
        note = event_notes([home, other])[0]
        self.assertIn("The home page links to: venue.example.org.", note)

    def test_quiet_when_events_exist(self):
        self.assertEqual(event_notes([page("/events/talk")]), [])
        self.assertEqual(event_notes([page("/", links("/events/talk"))]), [])


class StaffBios(unittest.TestCase):
    def kind(self, title, text="", path="/node/1"):
        return suggest(SITE + path, title, text, False, TODAY)[0]

    def test_bios_are_recognized(self):
        cases = [
            ("Ana Silva | Studio", "Ana (she/her) is the Director of Clay.", "/node/1"),
            ("Dr. Sam O'Neil, Board of Directors | Studio", "Sam O'Neil has over 20 years of work. They/them.", "/node/1"),
            ("Ana Silva | Studio", "", "/management-team/ana-silva"),
        ]
        for title, text, path in cases:
            self.assertEqual(self.kind(title, text, path), page_type.STAFF_BIO, title)

    def test_other_pages_are_not_bios(self):
        cases = [
            ("Culinary Services | Studio", "Our team is led by a chef. She is great."),
            ("Board of Directors | Studio", "Our board is led by a chair."),
            ("Halifax Harbour | Studio", "Halifax Harbour is a large natural harbour."),
            ("Pricing | Studio", ""),
            ("", ""),
        ]
        for title, text in cases:
            self.assertEqual(self.kind(title, text), page_type.BY_HAND, title)


class ReportNotes(unittest.TestCase):
    def test_notes_are_shown_and_escaped(self):
        results = [page("/a", canonical="http://www.example.com/a")]
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            write_report(results, "example", report, ["<script>alert(1)</script>"])
            text = report.read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;alert", text)
        self.assertIn("Fix the main address", text)
        self.assertNotIn("<script>", text)
        self.assertNotIn("{{", text)


if __name__ == "__main__":
    unittest.main()
