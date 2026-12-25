"""Check which pages on a website have labels Google can read.

Usage:
  python check_site.py https://example.com/sitemap.xml
  python check_site.py output/events
"""

import argparse
import html
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

from label_rules import check_label, label_types
from page_reader import read_page
from page_type import ACTIONS, DONE, FIX, NOT_LOADED, event_is_over, suggest
from site_checks import event_notes, main_address_problem, site_name, sitemap_notes

MAX_PAGES = 50
PAUSE_SECONDS = 1
NO_DESCRIPTION = "Add a meta description"
# Some hosts block Python's default name, so identify as a plain checker.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; simple-label-checker)"}


def check_page(address, page_html, today=None, loaded_from=""):
    """Check one page. loaded_from is its final web address, or empty for a saved file."""
    today = today or date.today()
    reader, labels, problems = read_page(page_html)
    kinds, other_types, tips = [], set(), []
    is_past_event = False

    for label in labels:
        kind, label_problems, label_tips = check_label(label)
        if kind:
            kinds.append(kind)
        else:
            other_types |= label_types(label)
        if kind == "Event" and event_is_over(label, today):
            is_past_event = True
            continue
        problems.extend(label_problems)
        tips.extend(label_tips)

    if problems:
        status, action, reason = "Fix", FIX, ""
    elif kinds:
        status, action, reason = "Labeled", DONE, ""
        if is_past_event:
            reason = "The event in this label is over. Nothing to add"
    else:
        status = "No label"
        # Saved copies have file names, so prefer the address the page gives for itself.
        action, reason = suggest(reader.canonical or address, reader.title, reader.text, reader.is_marked_article, today)

    # Image labels are too common, and too minor, to be worth listing.
    other_types -= {"", "ImageObject"}
    if other_types:
        tips.append(f"Also has labels this tool doesn't check: {', '.join(sorted(other_types))}")
    if reader.has_unreadable_labels:
        tips.append("Has labels in a format this tool can't read (RDFa). Use Google's Rich Results Test")
    if not reader.has_description:
        tips.append(NO_DESCRIPTION)
    if not reader.canonical:
        tips.append("Add a canonical tag (the page's main address)")
    address_problem = main_address_problem(reader.canonical, loaded_from)
    if address_problem:
        tips.append(address_problem)
    if reader.is_hidden:
        tips.append("Page is hidden from Google (noindex)")

    return {
        "address": address,
        "title": reader.title,
        "status": status,
        "kinds": sorted(set(kinds)),
        "action": action,
        "reason": reason,
        "problems": problems,
        "tips": tips,
        "canonical": urljoin(loaded_from, reader.canonical),
        "address_problem": address_problem,
        "links": [urljoin(loaded_from or reader.canonical, link) for link in reader.links],
    }


def explain_error(error):
    """Turn a loading error into plain words. The code stays in, so a web team can look it up."""
    code = getattr(error, "code", None)
    if code in (404, 410):
        return f"This page doesn't exist (error {code}). Fix the address, or take it off the sitemap"
    if code in (401, 403, 429):
        return (
            f"The site refused this checker (error {code}). It may block automated tools, "
            "which doesn't mean Google is blocked. Try a folder of saved pages instead"
        )
    if code and code >= 500:
        return f"The website had a problem (error {code}). Try again later"
    return str(error)


def download(url):
    """Return the final address, after any redirects, and the text."""
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Not a web address: {url}")
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.url, response.read().decode("utf-8", errors="replace")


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
    _, sitemap_text = download(sitemap_url)
    listed = sitemap_addresses(sitemap_text)
    # A sitemap should only list its own site. Others are often test copies, so leave those alone.
    addresses = [address for address in listed if site_name(address) == site_name(sitemap_url)]
    if listed and not addresses:
        print("The sitemap doesn't list any pages on this site, so only the home page was checked.")
        addresses = [urljoin(sitemap_url, "/")]
    if len(addresses) > MAX_PAGES:
        print(f"Checking the first {MAX_PAGES} of {len(addresses)} pages.")
    results = []
    for address in addresses[:MAX_PAGES]:
        try:
            final_address, page_html = download(address)
            results.append(check_page(address, page_html, loaded_from=final_address))
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            results.append({
                "address": address, "title": "", "status": "Not loaded", "kinds": [],
                "action": NOT_LOADED, "reason": "",
                "problems": [explain_error(error)], "tips": [],
                "canonical": "", "address_problem": "", "links": [],
            })
        time.sleep(PAUSE_SECONDS)
    return results, sitemap_notes(sitemap_url, listed, results)


def check_folder(folder):
    if not Path(folder).is_dir():
        raise ValueError("There's no folder with that name. For a website, start the address with https://")
    return [
        check_page(path.name, path.read_text(encoding="utf-8"))
        for path in sorted(Path(folder).glob("*.html"))
    ]


def group_by_action(results):
    """Return (action, pages) pairs, most useful first, skipping empty groups."""
    groups = [(action, [result for result in results if result["action"] == action]) for action in ACTIONS]
    return [(action, pages) for action, pages in groups if pages]


def count_missing_descriptions(results):
    return sum(NO_DESCRIPTION in result["tips"] for result in results)


def print_results(results, notes=()):
    for note in notes:
        print(f"\nNOTE: {note}")
    for action, pages in group_by_action(results):
        print(f"\n{action} ({len(pages)}): {ACTIONS[action]}")
        for result in pages:
            kinds = f" [{', '.join(result['kinds'])}]" if result["kinds"] else ""
            print(f"  {result['address']}{kinds}")
            if result["reason"]:
                print(f"      why: {result['reason']}")
            for problem in result["problems"]:
                print(f"      fix: {problem}")
            for tip in result["tips"]:
                print(f"      tip: {tip}")
    labeled = sum(result["status"] == "Labeled" for result in results)
    print(f"\n{labeled} of {len(results)} pages have a working label.")
    print("Page types are guesses. Look at a page before you label it.")


def page_row(result):
    notes = [f"<li>{html.escape(result['reason'])}</li>"] if result["reason"] else []
    notes += [f"<li><b>Fix:</b> {html.escape(text)}</li>" for text in result["problems"]]
    notes += [f"<li>{html.escape(text)}</li>" for text in result["tips"]]
    style = result["status"].lower().replace(" ", "-")
    label = f"{result['status']}: {', '.join(result['kinds'])}" if result["kinds"] else result["status"]
    return (
        f"<tr><td><span class='{style}'>{html.escape(label)}</span></td>"
        f"<td><b>{html.escape(result['title'])}</b><br>{html.escape(result['address'])}</td>"
        f"<td><ul>{''.join(notes) or '<li>Nothing to do</li>'}</ul></td></tr>"
    )


def write_report(results, source, report_path, notes=()):
    labeled = sum(result["status"] == "Labeled" for result in results)
    summary, sections = [], []
    for number, (action, pages) in enumerate(group_by_action(results), start=1):
        summary.append(
            f"<tr><td class='count'>{len(pages)}</td><td><a href='#group-{number}'><b>{action}</b></a>"
            f"<br>{html.escape(ACTIONS[action])}</td></tr>"
        )
        rows = "\n".join(page_row(result) for result in pages)
        sections.append(
            f"<h2 id='group-{number}'>{action} ({len(pages)})</h2><div class='table'><table>"
            f"<thead><tr><th>Status</th><th>Page</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table></div>"
        )
    missing = count_missing_descriptions(results)
    if missing:
        summary.append(
            f"<tr><td class='count'>{missing}</td><td><b>Write a page description</b>"
            "<br>Google may show it under the title. These pages are also counted above.</td></tr>"
        )
    wrong_address = sum(bool(result["address_problem"]) for result in results)
    if wrong_address:
        summary.append(
            f"<tr><td class='count'>{wrong_address}</td><td><b>Fix the main address</b>"
            "<br>The canonical tag should give the same https:// address visitors land on. "
            "It's often one website setting. These pages are also counted above.</td></tr>"
        )
    notes_html = "".join(f"<p class='note'>{html.escape(note)}</p>" for note in notes)
    template = Path(__file__).with_name("report_template.html").read_text(encoding="utf-8")
    page = (
        template.replace("{{source}}", html.escape(source))
        .replace("{{date}}", date.today().isoformat())
        .replace("{{labeled}}", str(labeled))
        .replace("{{total}}", str(len(results)))
        .replace("{{notes}}", notes_html)
        .replace("{{summary}}", "\n".join(summary))
        .replace("{{sections}}", "\n".join(sections))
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
            results, notes = check_sitemap(options.source)
        else:
            results, notes = check_folder(options.source), []
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        sys.exit(f"Couldn't read {options.source}: {explain_error(error)}")
    if not results:
        sys.exit(f"No pages found in {options.source}")

    notes += event_notes(results)
    print_results(results, notes)
    write_report(results, options.source, Path(options.report), notes)
    print(f"Report saved to {options.report}")


if __name__ == "__main__":
    main()
