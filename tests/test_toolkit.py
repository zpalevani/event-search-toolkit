import csv
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from check_site import check_folder, check_page, sitemap_addresses
from compare_search import describe_change, read_totals
from label_rules import check_label
from make_labels import event_label, label_script, make_events, profile_label

GOOD_EVENT = {
    "@type": "Event",
    "name": "A talk",
    "startDate": "2027-03-10T18:00-05:00",
    "endDate": "2027-03-10T20:00-05:00",
    "location": {"@type": "Place", "name": "Library", "address": "100 Example Street, Ottawa"},
}


def event_problems(**changes):
    return check_label({**GOOD_EVENT, **changes})[1]


class LabelRules(unittest.TestCase):
    def test_good_event_has_no_problems(self):
        self.assertEqual(event_problems(), [])

    def test_missing_required_fields(self):
        self.assertIn("Event has no name", event_problems(name=""))
        self.assertIn("Event has no start date", event_problems(startDate=""))
        self.assertIn("Event has no location", event_problems(location=None))
        self.assertIn("Venue has no address", event_problems(location={"@type": "Place", "name": "Library"}))

    def test_bad_dates(self):
        self.assertIn("Event ends before it starts", event_problems(endDate="2027-03-10T17:00-05:00"))
        self.assertTrue(event_problems(startDate="March 10"))
        self.assertTrue(event_problems(endDate="2027-03-10T20:00"))

    def test_online_only_event_is_flagged(self):
        problems = event_problems(location={"@type": "VirtualLocation", "url": "https://example.com"})
        self.assertIn("Online-only", problems[0])

    def test_profile_needs_a_name(self):
        self.assertIn("Profile has no name", check_label(profile_label({"url": "https://example.com"}))[1])


class SiteCheck(unittest.TestCase):
    def test_page_statuses(self):
        self.assertEqual(check_page("a", "<title>Hi</title>")["status"], "No label")
        self.assertEqual(check_page("a", label_script(GOOD_EVENT))["status"], "Labeled")
        self.assertEqual(check_page("a", '<script type="application/ld+json">{oops</script>')["status"], "Fix")

    def test_labels_inside_a_graph_are_found(self):
        self.assertEqual(check_page("a", label_script({"@graph": [GOOD_EVENT]}))["kinds"], ["Event"])

    def test_sitemap(self):
        sitemap = (
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://example.com/</loc></url></urlset>"
        )
        self.assertEqual(sitemap_addresses(sitemap), ["https://example.com/"])


class LabelMaker(unittest.TestCase):
    def test_sample_file_makes_two_pages_and_skips_two(self):
        with tempfile.TemporaryDirectory() as folder:
            make_events(PROJECT / "examples/events.csv", Path(folder), is_sample=True)
            results = check_folder(folder)
            self.assertEqual([result["status"] for result in results], ["Labeled", "Labeled"])
            self.assertTrue(all("noindex" in path.read_text(encoding="utf-8") for path in Path(folder).iterdir()))

    def test_text_cannot_break_out_of_the_label(self):
        with open(PROJECT / "examples/events.csv", encoding="utf-8", newline="") as file:
            row = next(csv.DictReader(file))
        row["name"] = "</script><script>alert(1)</script>"
        self.assertEqual(label_script(event_label(row)).count("</script>"), 1)


class SearchComparison(unittest.TestCase):
    def test_totals(self):
        totals = read_totals(PROJECT / "examples/sample-before.csv")
        self.assertEqual(totals["Clicks"], 50)
        self.assertEqual(totals["Avg position"], 14.0)

    def test_change_from_zero(self):
        self.assertIn("n/a", describe_change(0, 5))


if __name__ == "__main__":
    unittest.main()
