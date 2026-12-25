"""Compare two Search Console exports, before and after a change.

Usage:
  python compare_search.py private/before/Pages.csv private/after/Pages.csv
"""

import argparse
import csv
import sys


def read_totals(csv_path):
    clicks, impressions, weighted_position = 0, 0, 0.0
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            row_impressions = int(row["Impressions"].replace(",", ""))
            clicks += int(row["Clicks"].replace(",", ""))
            impressions += row_impressions
            # A page seen 1,000 times should count more than one seen twice.
            weighted_position += float(row["Position"]) * row_impressions
    return {
        "Clicks": clicks,
        "Impressions": impressions,
        "Click rate %": round(100 * clicks / impressions, 1) if impressions else 0,
        "Avg position": round(weighted_position / impressions, 1) if impressions else 0,
    }


def describe_change(before, after):
    if before == 0:
        return "n/a (started at 0)"
    return f"{100 * (after - before) / before:+.0f}%"


def main():
    parser = argparse.ArgumentParser(description="Compare two Search Console Pages.csv exports.")
    parser.add_argument("before")
    parser.add_argument("after")
    options = parser.parse_args()

    try:
        before, after = read_totals(options.before), read_totals(options.after)
    except KeyError as error:
        sys.exit(f"Missing column {error}. Use Pages.csv from an English Search Console export.")
    except (OSError, ValueError) as error:
        sys.exit(f"Couldn't read the export: {error}")

    print(f"{'':<14}{'Before':>10}{'After':>10}   Change")
    for name in before:
        # A percentage is misleading for these two, so show the plain difference.
        if name in ("Click rate %", "Avg position"):
            change = f"{after[name] - before[name]:+.1f}"
        else:
            change = describe_change(before[name], after[name])
        print(f"{name:<14}{before[name]:>10}{after[name]:>10}   {change}")
    print("\nA lower average position is better. Compare periods of the same length.")
    if min(before["Clicks"], after["Clicks"]) < 100:
        print("Fewer than 100 clicks: a few visitors can swing these numbers, so read them lightly.")


if __name__ == "__main__":
    main()
