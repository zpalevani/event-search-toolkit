import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import page_type
from check_site import check_page, group_by_action, write_report
from page_type import find_dates, suggest

TODAY = date(2026, 12, 25)
MICRODATA_EVENT = """
<div itemscope itemtype="https://schema.org/Event">
  <h1 itemprop="name">Pottery <b>Night</b></h1>
  <meta itemprop="startDate" content="2027-02-12T18:00-05:00">
  <div itemprop="location" itemscope itemtype="https://schema.org/Place">
    <span itemprop="name">Studio</span><br>
    <p itemprop="address">12 Example Lane, Ottawa
  </div>
</div>
"""


def action_for(address, text="", title="", is_marked_article=False):
    return suggest(address, title, text, is_marked_article, TODAY)[0]


class OlderLabelFormat(unittest.TestCase):
    def test_microdata_event_is_read(self):
        result = check_page("a", MICRODATA_EVENT, TODAY)
        self.assertEqual((result["status"], result["kinds"]), ("Labeled", ["Event"]))

    def test_missing_address_is_still_caught(self):
        result = check_page("a", MICRODATA_EVENT.replace('itemprop="address"', ""), TODAY)
        self.assertEqual(result["problems"], ["Venue has no address"])

    def test_image_labels_alone_do_not_count(self):
        page = '<div itemscope itemtype="http://schema.org/ImageObject"><img itemprop="contentUrl" src="logo.svg"></div>'
        result = check_page("a", page, TODAY)
        self.assertEqual(result["status"], "No label")
        self.assertFalse(any("doesn't check" in tip for tip in result["tips"]))

    def test_other_labels_and_rdfa_are_mentioned(self):
        page = '<div itemscope itemtype="https://schema.org/Product"></div><p vocab="https://schema.org/" typeof="Event"></p>'
        tips = " ".join(check_page("a", page, TODAY)["tips"])
        self.assertIn("Product", tips)
        self.assertIn("RDFa", tips)


class PageTypes(unittest.TestCase):
    def test_types_from_the_address(self):
        site = "https://example.com"
        cases = {
            "/blog/my-post": page_type.ADD_ARTICLE,
            "/press-releases/2026/big-news.html": page_type.ADD_NEWS,
            "/about-us/": page_type.ADD_PROFILE,
            "/webinars/ga4": page_type.LEAVE,
            "/events/": page_type.LEAVE,
            "/": page_type.BY_HAND,
            "/pricing": page_type.BY_HAND,
        }
        for path, expected in cases.items():
            self.assertEqual(action_for(site + path), expected, path)

    def test_the_address_a_page_gives_for_itself_is_used(self):
        page = '<link rel="canonical" href="https://example.com/blog/my-post">'
        self.assertEqual(check_page("saved-copy.html", page, TODAY)["action"], page_type.ADD_ARTICLE)

    def test_event_dates(self):
        address = "https://example.com/events/talk"
        cases = {
            "Join us March 20, 2027": page_type.ADD_EVENT,
            "Today, 25 December 2026": page_type.ADD_EVENT,
            "June 11-12, 2025": page_type.LEAVE,
            "Event recap": page_type.LEAVE,
            "Coming soon": page_type.CHECK_DATE,
            "Posted December 1, 2026. Join us January 15 at 7 p.m.": page_type.CHECK_DATE,
        }
        for text, expected in cases.items():
            self.assertEqual(action_for(address, text), expected, text)

    def test_dates_in_menus_and_footers_are_ignored(self):
        page = '<link rel="canonical" href="https://example.com/events/talk"><p>Hello</p><footer>May 1, 2030</footer>'
        self.assertEqual(check_page("a", page, TODAY)["action"], page_type.CHECK_DATE)

    def test_impossible_dates_do_not_crash(self):
        self.assertEqual(find_dates("February 31, 2027 and 2027-13-45"), [])

    def test_a_labeled_event_that_is_over(self):
        result = check_page("a", MICRODATA_EVENT, date(2027, 3, 1))
        self.assertIn("over", result["reason"])
        self.assertEqual(result["tips"][:1], ["Add a meta description"])


class GroupedReport(unittest.TestCase):
    def test_every_page_lands_in_one_group_and_text_is_escaped(self):
        pages = [
            check_page("https://example.com/blog/a", "<title>&lt;script&gt;alert(1)&lt;/script&gt;</title>", TODAY),
            check_page("https://example.com/blog/b", "", TODAY),
            check_page("https://example.com/x", "", TODAY),
        ]
        groups = group_by_action(pages)
        self.assertEqual([len(group) for _, group in groups], [2, 1])
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            write_report(pages, "example", report)
            text = report.read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", text)
        self.assertNotIn("{{", text)


if __name__ == "__main__":
    unittest.main()
