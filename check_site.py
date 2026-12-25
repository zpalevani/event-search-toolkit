"""Check which pages on a website have labels Google can read.

Usage:
  python check_site.py https://example.com/sitemap.xml
  python check_site.py output/events
"""

import argparse
import html
import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from label_rules import as_list, check_label

MAX_PAGES = 50
PAUSE_SECONDS = 1
# Some hosts block Python's default name, so identify as a plain checker.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; simple-label-checker)"}


class PageReader(HTMLParser):
    """Collects only the parts of a page that this check needs."""

    def __init__(self):
        super().__init__()
        self.title = ""
        self.has_description = False
        self.has_canonical = False
        self.is_hidden = False
        self.label_texts = []
        self._inside = None

    def handle_starttag(self, tag, attrs):
        values = {name: (value or "") for name, value in attrs}
        if tag == "title" and not self.title:
            self._inside = "title"
        elif tag == "script" and values.get("type", "").lower() == "application/ld+json":
            self._inside = "label"
            self.label_texts.append("")
        elif tag == "meta" and values.get("name", "").lower() == "description":
            self.has_description = bool(values.get("content", "").strip())
        elif tag == "meta" and values.get("name", "").lower() == "robots":
            self.is_hidden = "noindex" in values.get("content", "").lower()
        elif tag == "link" and "canonical" in values.get("rel", "").lower().split():
            self.has_canonical = bool(values.get("href"))

    def handle_endtag(self, tag):
        if tag in ("title", "script"):
            self._inside = None

    def handle_data(self, data):
        if self._inside == "title":
            self.title += data
        elif self._inside == "label":
            self.label_texts[-1] += data


def read_labels(label_texts):
    """Turn label text into data. Returns (labels, problems)."""
    labels, problems = [], []
    for text in label_texts:
        try:
            content = json.loads(text)
        except json.JSONDecodeError:
            problems.append("A label is broken (not valid JSON)")
            continue
        for item in as_list(content):
            if isinstance(item, dict):
                nested = [child for child in as_list(item.get("@graph")) if isinstance(child, dict)]
                labels.extend(nested or [item])
    return labels, problems


def check_page(address, page_html):
    reader = PageReader()
    reader.feed(page_html)
    labels, problems = read_labels(reader.label_texts)
    kinds, tips = [], []

    for label in labels:
        kind, label_problems, label_tips = check_label(label)
        if kind:
            kinds.append(kind)
        problems.extend(label_problems)
        tips.extend(label_tips)

    if not kinds and not problems:
        tips.append("If this is an event, article or profile, add that label. If not, leave it")
    if not reader.has_description:
        tips.append("Add a meta description")
    if not reader.has_canonical:
        tips.append("Add a canonical tag (the page's main address)")
    if reader.is_hidden:
        tips.append("Page is hidden from Google (noindex)")

    if problems:
        status = "Fix"
    elif kinds:
        status = "Labeled"
    else:
        status = "No label"
    return {
        "address": address,
        "title": reader.title.strip(),
        "status": status,
        "kinds": sorted(set(kinds)),
        "problems": problems,
        "tips": tips,
    }


def download(url):
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Not a web address: {url}")
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def sitemap_addresses(sitemap_text):
    not_a_sitemap = "That isn't a sitemap. Try your address with /sitemap.xml at the end."
    try:
        root = ElementTree.fromstring(sitemap_text)
    except ElementTree.ParseError:
        raise ValueError(not_a_sitemap) from None
    if root.tag.endswith("sitemapindex"):
        raise ValueError("This sitemap only lists other sitemaps. Pass one of those instead.")
    if not root.tag.endswith("urlset"):
        raise ValueError(not_a_sitemap)
    return [node.text.strip() for node in root.iter() if node.tag.endswith("}loc") and node.text]


def check_sitemap(sitemap_url):
    addresses = sitemap_addresses(download(sitemap_url))
    if len(addresses) > MAX_PAGES:
        print(f"Checking the first {MAX_PAGES} of {len(addresses)} pages.")
    results = []
    for address in addresses[:MAX_PAGES]:
        try:
            results.append(check_page(address, download(address)))
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            results.append({
                "address": address, "title": "", "status": "Fix", "kinds": [],
                "problems": [f"Page didn't load: {error}"], "tips": [],
            })
        time.sleep(PAUSE_SECONDS)
    return results


def check_folder(folder):
    if not Path(folder).is_dir():
        raise ValueError("There's no folder with that name. For a website, start the address with https://")
    return [
        check_page(path.name, path.read_text(encoding="utf-8"))
        for path in sorted(Path(folder).glob("*.html"))
    ]


def print_results(results):
    for result in results:
        kinds = ", ".join(result["kinds"]) or "-"
        print(f"[{result['status']:<8}] {kinds:<8} {result['address']}")
        for problem in result["problems"]:
            print(f"             fix: {problem}")
        for tip in result["tips"]:
            print(f"             tip: {tip}")
    labeled = sum(result["status"] == "Labeled" for result in results)
    print(f"\n{labeled} of {len(results)} pages have a working label.")


def write_report(results, source, report_path):
    labeled = sum(result["status"] == "Labeled" for result in results)
    rows = []
    for result in results:
        notes = [f"<li><b>Fix:</b> {html.escape(text)}</li>" for text in result["problems"]]
        notes += [f"<li>{html.escape(text)}</li>" for text in result["tips"]]
        style = result["status"].lower().replace(" ", "-")
        rows.append(
            f"<tr><td><span class='{style}'>{result['status']}</span></td>"
            f"<td>{html.escape(', '.join(result['kinds']) or 'None')}</td>"
            f"<td><b>{html.escape(result['title'])}</b><br>{html.escape(result['address'])}</td>"
            f"<td><ul>{''.join(notes) or '<li>Nothing to do</li>'}</ul></td></tr>"
        )
    template = Path(__file__).with_name("report_template.html").read_text(encoding="utf-8")
    page = (
        template.replace("{{source}}", html.escape(source))
        .replace("{{date}}", date.today().isoformat())
        .replace("{{labeled}}", str(labeled))
        .replace("{{total}}", str(len(results)))
        .replace("{{rows}}", "\n".join(rows))
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Check which pages have labels Google can read.")
    parser.add_argument("source", help="a sitemap address, or a folder of HTML files")
    parser.add_argument("--report", default="output/report.html", help="where to save the report")
    options = parser.parse_args()

    try:
        if options.source.startswith(("http://", "https://")):
            results = check_sitemap(options.source)
        else:
            results = check_folder(options.source)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        sys.exit(f"Couldn't read {options.source}: {error}")
    if not results:
        sys.exit(f"No pages found in {options.source}")

    print_results(results)
    write_report(results, options.source, Path(options.report))
    print(f"Report saved to {options.report}")


if __name__ == "__main__":
    main()
