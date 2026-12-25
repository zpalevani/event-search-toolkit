"""The rules for a good label, based on Google's structured data docs.

Each function returns two lists: problems (must fix) and tips (nice to have).
"""

from datetime import datetime

ARTICLE_TYPES = {"Article", "BlogPosting", "NewsArticle"}
EVENT_TYPES = {
    "Event", "BusinessEvent", "ComedyEvent", "EducationEvent", "Festival",
    "MusicEvent", "SocialEvent", "SportsEvent", "TheaterEvent",
}


def as_list(value):
    """Labels may hold one item or many, so always work with a list."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def label_types(label):
    # Some sites write the full address, such as https://schema.org/Event.
    return {str(name).rsplit("/", 1)[-1] for name in as_list(label.get("@type"))}


def parse_date(text):
    try:
        return datetime.fromisoformat(str(text))
    except ValueError:
        return None


def check_event(event):
    problems, tips = [], []

    if not event.get("name"):
        problems.append("Event has no name")

    start = parse_date(event.get("startDate", ""))
    end = parse_date(event.get("endDate", ""))
    if not event.get("startDate"):
        problems.append("Event has no start date")
    elif start is None:
        problems.append("Start date is not in a format Google reads (use 2027-03-10T18:00-05:00)")
    elif "T" not in str(event["startDate"]):
        tips.append("Add a start time, not just a date")
    elif start.tzinfo is None:
        tips.append("Add a time zone to the start time, such as -05:00")

    if event.get("endDate") and end is None:
        problems.append("End date is not in a format Google reads")
    elif start and end:
        # Python can't compare a time that has a zone with one that doesn't.
        if (start.tzinfo is None) != (end.tzinfo is None):
            problems.append("Start and end must both have a time zone, or both not")
        elif end < start:
            problems.append("Event ends before it starts")
    elif not event.get("endDate"):
        tips.append("Add an end date")

    places = [
        place for place in as_list(event.get("location"))
        if isinstance(place, dict) and "VirtualLocation" not in label_types(place)
    ]
    if not event.get("location"):
        problems.append("Event has no location")
    elif not places:
        problems.append("Online-only event: Google's event listings need a physical place")
    else:
        if not any(place.get("address") for place in places):
            problems.append("Venue has no address")
        if not any(place.get("name") for place in places):
            tips.append("Add the venue name")

    for field in ("description", "image", "organizer", "offers"):
        if not event.get(field):
            tips.append(f"Add {field}")
    return problems, tips


def check_article(article):
    # Google lists no required fields for articles, so everything here is a tip.
    tips = [
        f"Add {field}"
        for field in ("headline", "author", "datePublished", "dateModified", "image")
        if not article.get(field)
    ]
    return [], tips


def check_profile(profile):
    problems, tips = [], []
    people = [person for person in as_list(profile.get("mainEntity")) if isinstance(person, dict)]
    if not people:
        problems.append("Profile doesn't say who it is about (mainEntity)")
    for person in people:
        if not (person.get("name") or person.get("alternateName")):
            problems.append("Profile has no name")
        for field in ("description", "image", "sameAs"):
            if not person.get(field):
                tips.append(f"Add {field} to the profile")
    return problems, tips


def check_label(label):
    """Return (kind, problems, tips). kind is None for types this tool doesn't cover."""
    types = label_types(label)
    if types & EVENT_TYPES:
        return ("Event", *check_event(label))
    if types & ARTICLE_TYPES:
        return ("Article", *check_article(label))
    if "ProfilePage" in types:
        return ("Profile", *check_profile(label))
    return None, [], []
