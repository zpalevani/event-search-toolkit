"""Guess what kind of page this is, and what to do about its label.

These are guesses from the page's address and wording, in English only.
The report says so, and a person should confirm before adding a label.
"""

import re
from datetime import date, datetime
from urllib.parse import urlparse

FIX = "Fix a broken label"
ADD_EVENT = "Add an event label"
ADD_ARTICLE = "Add an article label"
ADD_NEWS = "Add a news article label"
ADD_PROFILE = "Consider a profile label"
CHECK_DATE = "Check the event date"
BY_HAND = "Look at by hand"
LEAVE = "Leave alone"
DONE = "Already labeled"

# In the order the report shows them, most useful first.
ACTIONS = {
    FIX: "A label is there, but Google can't use it as it is.",
    ADD_EVENT: "These look like upcoming events. Confirm each one is in person and open to the public.",
    ADD_ARTICLE: "These look like articles. Pages like this often share a template, so one change may cover many.",
    ADD_NEWS: "These look like news or press releases. They may share a template too.",
    ADD_PROFILE: "These look like pages about one person or organization.",
    CHECK_DATE: "These look like event pages, but the date isn't clear. Label them only if the event is still to come.",
    BY_HAND: "The page type isn't clear. Most pages like this don't need one of these labels.",
    LEAVE: "A label wouldn't help here.",
    DONE: "Nothing required.",
}

EVENT_WORDS = {"event", "events", "workshop", "workshops", "meetup", "meetups", "conference", "conferences"}
ONLINE_WORDS = {"webinar", "webinars"}
NEWS_WORDS = {"press", "press-release", "press-releases", "newsroom", "news"}
ARTICLE_WORDS = {"article", "articles", "blog", "blogs", "articles-blogs", "post", "posts", "insights"}
PROFILE_WORDS = {"about", "about-us", "about-me", "our-story"}
HOME_WORDS = {"", "home", "index", "homepage"}

RECAP_PATTERN = re.compile(r"\b(event recap|recap|if you missed us|watch the sessions?|watch session)\b", re.IGNORECASE)
MONTH_NAMES = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]
MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
DAY = r"(\d{1,2})(?:st|nd|rd|th)?"
DAY_RANGE = rf"(?:\d{{1,2}}(?:st|nd|rd|th)?\s*[-–]\s*)?{DAY}"
DAY_FIRST = re.compile(rf"\b{DAY_RANGE}\.?\s+{MONTH},?\s+(20\d\d)\b", re.IGNORECASE)
MONTH_FIRST = re.compile(rf"\b{MONTH}\s+{DAY_RANGE},?\s+(20\d\d)\b", re.IGNORECASE)
# A day and month with no year, such as "Join us January 15".
NO_YEAR = re.compile(rf"\b(?:{MONTH}\s+{DAY_RANGE}|{DAY_RANGE}\s+{MONTH})\b(?!,?\s+20\d\d)(?!\s*[-–]\s*\d)", re.IGNORECASE)
ISO_DATE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)")


def make_date(year, month_name, day):
    month = next(number for number, name in enumerate(MONTH_NAMES, 1) if name.startswith(month_name.lower()))
    try:
        return date(int(year), month, int(day))
    except ValueError:
        return None


def find_dates(text):
    found = [make_date(year, month, day) for day, month, year in DAY_FIRST.findall(text)]
    found += [make_date(year, month, day) for month, day, year in MONTH_FIRST.findall(text)]
    for match in ISO_DATE.findall(text):
        try:
            found.append(date(*map(int, match)))
        except ValueError:
            pass
    return sorted(day for day in found if day)


def address_parts(address):
    """Split an address into folder names, without the site name or the file ending."""
    path = urlparse(address).path.lower().strip("/")
    return [re.sub(r"\.(html?|php|aspx?)$", "", part) for part in path.split("/")]


def readable(day):
    return f"{day:%B} {day.day}, {day.year}"


def event_is_over(event, today):
    """True when a label's own dates show that the event has finished."""
    text = str(event.get("endDate") or event.get("startDate") or "")
    try:
        return datetime.fromisoformat(text).date() < today
    except ValueError:
        return False


def suggest_for_event(text, today):
    dates = find_dates(text)
    if dates and dates[-1] >= today:
        return ADD_EVENT, f"Event page. Latest date found: {readable(dates[-1])}"
    if dates and NO_YEAR.search(text):
        # The full date may be when the page was posted, so don't write the event off.
        return CHECK_DATE, "Has a past date, and another date with no year"
    if dates:
        return LEAVE, f"Looks like a past event. Latest date found: {readable(dates[-1])}"
    if RECAP_PATTERN.search(text):
        return LEAVE, "Looks like a recap of a past event"
    return CHECK_DATE, "Event page with no full date in the text"


def suggest(address, title, text, is_marked_article, today):
    """Return (action, reason) for a page that has no label yet."""
    parts = address_parts(address)
    folders, last = set(parts[:-1]), parts[-1]
    all_words = EVENT_WORDS | ONLINE_WORDS | NEWS_WORDS | ARTICLE_WORDS

    if last in HOME_WORDS:
        return BY_HAND, "Home page. Add a profile label only if the site is mainly about one person"
    if last in all_words:
        return LEAVE, "Looks like a list of pages, not a single one"
    if folders & ONLINE_WORDS or "webinar" in title.lower():
        return LEAVE, "Looks like a webinar. Google's event listings don't take online-only events"
    if folders & EVENT_WORDS:
        return suggest_for_event(text, today)
    if folders & NEWS_WORDS:
        return ADD_NEWS, "The address looks like news"
    if folders & ARTICLE_WORDS or is_marked_article:
        return ADD_ARTICLE, "The address or page settings say article"
    if last in PROFILE_WORDS:
        return ADD_PROFILE, "Looks like an About page"
    return BY_HAND, "No clear sign of an event, article or profile"
