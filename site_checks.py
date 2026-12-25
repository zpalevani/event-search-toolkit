"""Checks that need more than one page: the sitemap, main addresses and missing events."""

from urllib.parse import urljoin, urlparse

from page_type import address_parts, is_event_address

# Links to these sites are common, and never the owner's own events site.
COMMON_SITES = {
    "facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "youtube.com", "tiktok.com",
    "pinterest.com", "threads.net", "bsky.app", "github.com", "google.com", "apple.com", "spotify.com",
    "whatsapp.com", "wa.me", "medium.com",
}
# Links that aren't normal pages, so a sitemap is right to leave them out.
NOT_PAGES = {"search", "login", "logout", "user", "cart", "checkout", "account", "admin", "wp-admin", "cdn-cgi", "tag"}
PAGE_ENDINGS = {"", "html", "htm", "php", "asp", "aspx"}
# A few unlisted pages are normal. This many suggests the sitemap is out of date.
MIN_UNLISTED = 5


def site_name(address):
    return (urlparse(address).hostname or "").removeprefix("www.")


def same_page_key(address):
    """Treat http/https, www and a final slash as the same page."""
    return site_name(address), urlparse(address).path.rstrip("/").lower()


def is_common_site(name):
    return any(name == site or name.endswith("." + site) for site in COMMON_SITES)


def main_address_problem(canonical, loaded_from):
    """Compare the page's stated main address with where it really loaded.

    loaded_from is empty for saved files, because their real address isn't known.
    """
    if not canonical:
        return ""
    stated = urlparse(urljoin(loaded_from, canonical))
    actual = urlparse(loaded_from)
    if loaded_from and site_name(stated.geturl()) != site_name(loaded_from):
        return f"Main address (canonical tag) is on another site, {stated.hostname}. Check that's on purpose"
    if stated.scheme == "http" and actual.scheme != "http":
        return "Main address (canonical tag) starts with the older http://"
    if loaded_from and stated.hostname != actual.hostname:
        return f"Main address (canonical tag) uses {stated.hostname}, but the page loads from {actual.hostname}"
    return ""


def is_normal_page(address):
    parsed = urlparse(address)
    last = parsed.path.rsplit("/", 1)[-1]
    ending = last.rsplit(".", 1)[-1].lower() if "." in last else ""
    return not parsed.query and ending in PAGE_ENDINGS and not NOT_PAGES & set(address_parts(address))


def sitemap_notes(sitemap_url, listed, results):
    """Warn when the sitemap points to another site, or misses many linked pages."""
    own_site = site_name(sitemap_url)
    others = sorted({site_name(address) for address in listed} - {own_site})
    notes = []
    if others:
        count = sum(site_name(address) != own_site for address in listed)
        notes.append(
            f"Fix the sitemap: {count} of its {len(listed)} addresses are on another site ({', '.join(others[:3])}). "
            "This check skipped them."
        )

    known = {same_page_key(address) for address in listed}
    linked = {
        same_page_key(link)
        for result in results for link in result["links"]
        if site_name(link) == own_site and is_normal_page(link)
    }
    unlisted = linked - known
    listed_here = sum(site_name(address) == own_site for address in listed)
    if len(unlisted) >= MIN_UNLISTED and len(unlisted) > listed_here:
        example = sorted(path for _, path in unlisted if path)[0]
        notes.append(
            f"The sitemap looks incomplete: it lists {listed_here} of this site's pages, but the checked pages "
            f"link to at least {len(unlisted)} more, such as {example}."
        )
    return notes


def event_notes(results):
    """When a site has no event pages, point to the sites its home page links to."""
    has_events = any(
        "Event" in result["kinds"]
        or is_event_address(result["canonical"] or result["address"])
        or any(is_event_address(link) and site_name(link) == site_name(result["canonical"]) for link in result["links"])
        for result in results
    )
    if has_events:
        return []

    linked_sites = []
    for result in results:
        page_address = result["canonical"] or result["address"]
        if urlparse(page_address).scheme and not urlparse(page_address).path.strip("/"):
            own_site = site_name(page_address)
            for link in result["links"]:
                name = site_name(link)
                if name and name != own_site and not is_common_site(name) and name not in linked_sites:
                    linked_sites.append(name)

    note = "No event pages recognized here. If you run events on another site, check that one too."
    if linked_sites:
        note += f" The home page links to: {', '.join(linked_sites[:5])}."
    return [note]
