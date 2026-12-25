"""Turn simple files into labels Google can read.

Usage:
  python make_labels.py events examples/events.csv --sample
  python make_labels.py profile examples/profile.json
"""

import argparse
import csv
import html
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

from label_rules import check_label, parse_date

PROFILE_TYPES = ("Person", "Organization")


def remove_empty(data):
    return {key: value for key, value in data.items() if value not in ("", None, [], {})}


def read_text(path):
    """Read a file saved by Excel or a text editor."""
    content = Path(path).read_bytes()
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Excel's plain "CSV" option on Windows saves accents in this older format.
        return content.decode("cp1252")


def label_script(label):
    # "<" is escaped so text in the data can never close the script tag early.
    content = json.dumps(label, indent=2, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{content}\n</script>'


def event_label(row):
    address = remove_empty({
        "streetAddress": row["street"],
        "addressLocality": row["city"],
        "addressRegion": row["region"],
        "postalCode": row["postal_code"],
        "addressCountry": row["country"],
    })
    label = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": row["name"],
        "description": row["description"],
        "startDate": row["start"],
        "endDate": row["end"],
        "eventStatus": "https://schema.org/EventScheduled",
        "image": row["image"],
    }
    if row["venue"] or address:
        label["location"] = remove_empty({
            "@type": "Place",
            "name": row["venue"],
            "address": {"@type": "PostalAddress", **address} if address else None,
        })
    if row["organizer"]:
        label["organizer"] = {"@type": "Organization", "name": row["organizer"]}
    if row["price"]:
        label["offers"] = remove_empty({
            "@type": "Offer",
            "price": row["price"],
            "priceCurrency": row["currency"],
            "url": row["ticket_url"],
        })
    return remove_empty(label)


def profile_label(profile):
    return remove_empty({
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "dateModified": profile.get("date_modified"),
        "mainEntity": remove_empty({
            "@type": profile.get("type"),
            "name": profile.get("name"),
            "url": profile.get("url"),
            "description": profile.get("description"),
            "image": profile.get("image"),
            "sameAs": profile.get("links"),
        }),
    })


def page_name(event_name):
    # Splits "é" into "e" plus an accent, so "Café" becomes "cafe" and not "caf".
    plain_name = unicodedata.normalize("NFKD", event_name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain_name.lower()).strip("-") or "event"


def event_page(row, label, is_sample):
    start = parse_date(row["start"])
    place = ", ".join(part for part in (row["venue"], row["street"], row["city"], row["region"]) if part)
    price = "Free" if row["price"] == "0" else f"{row['price']} {row['currency']}".strip()
    link = ""
    if row["ticket_url"].startswith(("https://", "http://")):
        link = f'<p><a href="{html.escape(row["ticket_url"])}">Get a ticket</a></p>'
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(row["name"])}</title>
  <meta name="description" content="{html.escape(row["description"])}">
  {'<meta name="robots" content="noindex">' if is_sample else ""}
  <style>
    body {{ font: 18px/1.6 system-ui, sans-serif; color: #1d2433; max-width: 640px; margin: 48px auto; padding: 0 24px; }}
    .sample {{ background: #fff1c9; padding: 8px 14px; border-radius: 6px; }}
  </style>
{label_script(label)}
</head>
<body>
  {'<p class="sample">Sample event. This is not a real event.</p>' if is_sample else ""}
  <h1>{html.escape(row["name"])}</h1>
  <p><b>When:</b> {f"{start:%B} {start.day}, {start:%Y at %H:%M}"}<br>
  <b>Where:</b> {html.escape(place)}<br>
  <b>Price:</b> {html.escape(price) or "Not listed"}</p>
  <p>{html.escape(row["description"])}</p>
  {link}
</body>
</html>
"""


def make_events(csv_path, output_folder, is_sample):
    reader = csv.DictReader(io.StringIO(read_text(csv_path), newline=""))
    rows = [{key: (value or "").strip() for key, value in row.items() if key} for row in reader]

    output_folder.mkdir(parents=True, exist_ok=True)
    made, used_names = 0, set()
    for line, row in enumerate(rows, start=2):
        label = event_label(row)
        _, problems, _ = check_label(label)
        name = page_name(row["name"])
        if name in used_names:
            problems.append("Another event has the same name, and each event needs its own page")
        if problems:
            print(f"Skipped line {line} ({row['name'] or 'no name'}): {'; '.join(problems)}")
            continue
        used_names.add(name)
        (output_folder / f"{name}.html").write_text(event_page(row, label, is_sample), encoding="utf-8")
        made += 1
    print(f"Made {made} of {len(rows)} event pages in {output_folder}")


def make_profile(json_path, output_folder):
    profile = json.loads(read_text(json_path))
    # Guessing here could tell Google that a business is a person, so ask instead.
    if profile.get("type") not in PROFILE_TYPES:
        sys.exit('Profile not saved: add "type": "Person" for yourself, or "type": "Organization" for a business.')
    label = profile_label(profile)
    _, problems, tips = check_label(label)
    if problems:
        sys.exit("Profile not saved: " + "; ".join(problems))
    output_folder.mkdir(parents=True, exist_ok=True)
    snippet_path = output_folder / "profile-label.html"
    snippet_path.write_text(label_script(label) + "\n", encoding="utf-8")
    for tip in tips:
        print(f"tip: {tip}")
    print(f"Saved {snippet_path}. Paste it inside the <head> of your profile page.")


def main():
    parser = argparse.ArgumentParser(description="Turn simple files into labels Google can read.")
    parser.add_argument("kind", choices=["events", "profile"])
    parser.add_argument("source", help="a CSV of events, or a JSON profile")
    parser.add_argument("--output", help="folder for the results")
    parser.add_argument("--sample", action="store_true", help="mark event pages as samples and hide them from Google")
    options = parser.parse_args()

    try:
        if options.kind == "events":
            make_events(options.source, Path(options.output or "output/events"), options.sample)
        else:
            make_profile(options.source, Path(options.output or "output"))
    except KeyError as error:
        sys.exit(f"The CSV is missing a column: {error}. Compare it with examples/events.csv")
    except (OSError, ValueError) as error:
        sys.exit(f"Couldn't read {options.source}: {error}")


if __name__ == "__main__":
    main()
