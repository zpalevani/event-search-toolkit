"""Pull out of a page only the parts the check needs, including its labels.

Labels come in two formats. JSON-LD is a block of data in a script tag.
Microdata is older, and is spread across the page's normal HTML tags.
"""

import json
from html.parser import HTMLParser

from label_rules import as_list

# These tags never have a closing tag, so they can't contain anything.
EMPTY_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
}
# Menus and footers often hold dates and links that aren't about this page.
IGNORED_TEXT_TAGS = {"script", "style", "nav", "footer", "title"}


class PageReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.canonical = ""
        self.has_description = False
        self.is_hidden = False
        self.is_marked_article = False
        self.has_unreadable_labels = False
        self.json_labels = []
        self.microdata_labels = []
        self.text_parts = []
        self.links = []
        self._open_tags = []

    @property
    def text(self):
        return " ".join(" ".join(self.text_parts).split())

    def handle_starttag(self, tag, attrs):
        values = {name: (value or "") for name, value in attrs}
        self._read_page_details(tag, values)
        opened = {"tag": tag, "item": None, "text_for": None, "is_json": False}

        if tag == "script" and values.get("type", "").lower() == "application/ld+json":
            opened["is_json"] = True
            self.json_labels.append("")

        self._read_microdata(tag, values, opened)
        if tag not in EMPTY_TAGS:
            self._open_tags.append(opened)

    def _read_page_details(self, tag, values):
        name = values.get("name", "").lower()
        content = values.get("content", "").strip()
        if tag == "meta" and name == "description":
            self.has_description = bool(content)
        elif tag == "meta" and name == "robots":
            self.is_hidden = "noindex" in content.lower()
        elif tag == "meta" and values.get("property", "").lower() == "og:type":
            self.is_marked_article = content.lower() == "article"
        elif tag == "link" and "canonical" in values.get("rel", "").lower().split():
            self.canonical = values.get("href", "").strip()
        elif tag == "a" and values.get("href"):
            self.links.append(values["href"].strip())
        # RDFa is a third, rarer format. Notice it, so the report doesn't claim there's nothing.
        if "typeof" in values and ("schema:" in values["typeof"] or "schema.org" in values.get("vocab", "")):
            self.has_unreadable_labels = True

    def _read_microdata(self, tag, values, opened):
        parent = next((entry["item"] for entry in reversed(self._open_tags) if entry["item"] is not None), None)
        fields = values.get("itemprop", "").split()

        if "itemscope" in values:
            item = {"@type": values.get("itemtype", "").split()}
            opened["item"] = item
            if parent is not None and fields:
                for field in fields:
                    add_value(parent, field, item)
            else:
                self.microdata_labels.append(item)
        elif parent is not None and fields:
            value = next((values[name] for name in ("content", "datetime", "href", "src") if values.get(name)), None)
            if value is None and tag not in EMPTY_TAGS:
                opened["text_for"] = (parent, fields, [])
            for field in fields if value else []:
                add_value(parent, field, value)

    def handle_endtag(self, tag):
        # Real pages often forget closing tags, so close everything back to the match.
        if not any(entry["tag"] == tag for entry in self._open_tags):
            return
        while self._open_tags:
            entry = self._open_tags.pop()
            if entry["text_for"]:
                parent, fields, parts = entry["text_for"]
                for field in fields:
                    add_value(parent, field, " ".join("".join(parts).split()))
            if entry["tag"] == tag:
                return

    def handle_data(self, data):
        if self._open_tags and self._open_tags[-1]["is_json"]:
            self.json_labels[-1] += data
            return
        if self._open_tags and self._open_tags[-1]["tag"] == "title" and not self.title:
            self.title = data.strip()
        for entry in self._open_tags:
            if entry["text_for"]:
                entry["text_for"][2].append(data)
        if not any(entry["tag"] in IGNORED_TEXT_TAGS for entry in self._open_tags):
            self.text_parts.append(data)


def add_value(item, field, value):
    if field in item:
        item[field] = as_list(item[field]) + [value]
    else:
        item[field] = value


def read_page(page_html):
    """Return (reader, labels, problems) for one page."""
    reader = PageReader()
    reader.feed(page_html)
    reader.close()
    labels, problems = list(reader.microdata_labels), []

    for text in reader.json_labels:
        try:
            content = json.loads(text)
        except json.JSONDecodeError:
            problems.append("A label is broken (not valid JSON)")
            continue
        for item in as_list(content):
            if isinstance(item, dict):
                nested = [child for child in as_list(item.get("@graph")) if isinstance(child, dict)]
                labels.extend(nested or [item])
    return reader, labels, problems
