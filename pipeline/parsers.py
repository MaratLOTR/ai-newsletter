"""Source-specific parsers."""

from __future__ import annotations

import datetime as dt
import html
import re
from html.parser import HTMLParser
from urllib.parse import urljoin
from xml.etree import ElementTree

from .text import clean_html, extract_urls, truncate
from .images import candidate, html_images, unique_candidates

try:  # Optional tolerant parser for malformed real-world feeds.
    import feedparser
except ImportError:  # pragma: no cover - stdlib parser is the fallback
    feedparser = None


UTC = dt.timezone.utc


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC).isoformat()
    except ValueError:
        pass
    for pattern in ("%a, %d %b %Y %H:%M:%S %z", "%d %b %Y %H:%M:%S %z"):
        try:
            return dt.datetime.strptime(value, pattern).astimezone(UTC).isoformat()
        except ValueError:
            continue
    return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(node, names: set[str]) -> str:
    for child in node.iter():
        if _local_name(child.tag) in names and child is not node:
            return " ".join(child.itertext()).strip()
    return ""


def _entry_images(entry, page_url):
    values = []
    for media in entry.get('media_content', []) + entry.get('media_thumbnail', []):
        if media.get('medium') not in (None, '', 'image') or (media.get('type') and not media['type'].startswith('image/')):
            continue
        values.append(candidate(media.get('url'), page_url,
                                media.get('description') or entry.get('media_description', ''),
                                entry.get('media_credit', [{}])[0].get('content', '') if entry.get('media_credit') else ''))
    for link in entry.get('links', []):
        if link.get('rel') == 'enclosure' and link.get('type', '').startswith('image/'):
            values.append(candidate(link.get('href'), page_url))
    for content in entry.get('content', []):
        values.extend(html_images(content.get('value', ''), page_url))
    values.extend(html_images(entry.get('summary') or entry.get('description') or '', page_url))
    return unique_candidates(values)


def _xml_images(node, page_url):
    values = []
    for child in node.iter():
        name = _local_name(child.tag)
        media = child.tag.startswith('{http://search.yahoo.com/mrss/}')
        if media and name in {'content', 'thumbnail'}:
            kind = child.attrib.get('type', '')
            if child.attrib.get('medium', 'image') == 'image' and (not kind or kind.startswith('image/')):
                parent = next((p for p in node.iter() if child in list(p)), node)
                def media_text(element, names):
                    return next((' '.join(n.itertext()).strip() for n in element.iter()
                                 if n.tag.startswith('{http://search.yahoo.com/mrss/}')
                                 and _local_name(n.tag) in names), '')
                caption = media_text(child, {'description', 'title'}) or media_text(parent, {'description', 'title'})
                credit = media_text(child, {'credit'}) or media_text(parent, {'credit'})
                values.append(candidate(child.attrib.get('url'), page_url, clean_html(caption)[0], credit))
        elif name in {'enclosure', 'link'} and (name == 'enclosure' or child.attrib.get('rel') == 'enclosure'):
            if child.attrib.get('type', '').startswith('image/'):
                values.append(candidate(child.attrib.get('url') or child.attrib.get('href'), page_url))
    for child in node:
        if _local_name(child.tag) in {'description', 'summary', 'content', 'encoded'} and not child.tag.startswith('{http://search.yahoo.com/mrss/}'):
            raw = (child.text or '') + ''.join(ElementTree.tostring(n, encoding='unicode') for n in child)
            values.extend(html_images(raw, page_url))
    return unique_candidates(values)


def _article_link(node):
    return next((child.attrib.get('href') or (child.text or '').strip()
                 for child in node if _local_name(child.tag) == 'link'
                 and child.attrib.get('rel', 'alternate') == 'alternate'), '')


def parse_feed(body: str, source_id: str, source_type: str = "rss") -> list[dict]:
    # feedparser flattens some Media RSS captions into the article summary.
    # Preserve attachment captions from valid XML, retaining its tolerant path.
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError:
        root = None
    xml_entries = {_article_link(n): n for n in root.iter() if _local_name(n.tag) in {'item', 'entry'}} if root is not None else {}
    if feedparser is not None:
        parsed = feedparser.parse(body)
        if parsed.entries:
            result: list[dict] = []
            for entry in parsed.entries:
                title = (entry.get("title") or "").strip()
                if not title:
                    continue
                links = [link.get("href", "") for link in entry.get("links", []) if link.get("href")]
                link = entry.get("link") or (links[0] if links else "")
                raw = entry.get("summary") or entry.get("description") or ""
                summary, embedded_links = clean_html(raw, base_url=link or None)
                tags = [tag.get("term", "") for tag in entry.get("tags", []) if tag.get("term")]
                images = _entry_images(entry, link)
                if link in xml_entries:
                    images = unique_candidates(_xml_images(xml_entries[link], link) + images)
                result.append({
                    "source_id": source_id,
                    "source_type": source_type,
                    "external_id": entry.get("id") or link or title,
                    "canonical_url": link,
                    "title": html.unescape(title),
                    "text": truncate(summary),
                    "authors": [entry.get("author", "")] if entry.get("author") else [],
                    "tags": tags,
                    "published_at": parse_date(entry.get("published") or entry.get("updated")),
                    "outbound_urls": sorted(set(links + embedded_links + extract_urls(summary))),
                    "metadata": {"image_candidates": images},
                })
            if result:
                return result
    if root is None:
        root = ElementTree.fromstring(body)
    nodes = [node for node in root.iter() if _local_name(node.tag) in {"item", "entry"}]
    result: list[dict] = []
    for node in nodes:
        title = _child_text(node, {"title"})
        if not title:
            continue
        links: list[str] = []
        for child in node.iter():
            if _local_name(child.tag) == "link":
                href = child.attrib.get("href") or (child.text or "").strip()
                if href:
                    links.append(href)
        link = _article_link(node)
        raw = _child_text(node, {"description", "summary", "content", "encoded"})
        summary, embedded_links = clean_html(raw, base_url=link or None)
        authors = _child_text(node, {"creator", "author", "name"})
        published = _child_text(node, {"pubdate", "published", "updated", "date"})
        external_id = _child_text(node, {"guid", "id"}) or link or title
        categories = [
            (child.text or "").strip()
            for child in node.iter()
            if _local_name(child.tag) in {"category", "subject"} and (child.text or "").strip()
        ]
        result.append(
            {
                "source_id": source_id,
                "source_type": source_type,
                "external_id": external_id,
                "canonical_url": link,
                "title": html.unescape(title).strip(),
                "text": truncate(summary),
                "authors": [authors] if authors else [],
                "tags": categories,
                "published_at": parse_date(published),
                "outbound_urls": sorted(set(links + embedded_links + extract_urls(summary))),
                "metadata": {"image_candidates": _xml_images(node, link)},
            }
        )
    return result


class TelegramParser(HTMLParser):
    """Parse public t.me/s channel pages.

    Telegram changes presentation markup occasionally. The parser therefore
    relies on stable semantic classes and treats missing fields as optional.
    """

    def __init__(self, channel: str, page_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.channel = channel
        self.page_url = page_url
        self.div_depth = 0
        self.message_depth: int | None = None
        self.current: dict | None = None
        self.capture: str | None = None
        self.capture_depth: int | None = None
        self.capture_parts: list[str] = []
        self.messages: list[dict] = []
        self.current_anchor: str | None = None

    @staticmethod
    def _classes(attrs) -> set[str]:
        return set((dict(attrs).get("class") or "").split())

    def handle_starttag(self, tag: str, attrs):
        attrs_dict = dict(attrs)
        classes = self._classes(attrs)
        if tag == "div":
            self.div_depth += 1
            if "tgme_widget_message_wrap" in classes and self.current is None:
                self.message_depth = self.div_depth
                post = attrs_dict.get("data-post", "")
                post_id = post.rsplit("/", 1)[-1] if post else ""
                self.current = {
                    "external_id": post_id,
                    "canonical_url": f"https://t.me/{post}" if post else "",
                    "title": "",
                    "text": "",
                    "outbound_urls": [],
                    "views": 0,
                    "reactions": 0,
                    "published_at": None,
                    "metadata": {"channel": self.channel, "image_candidates": []},
                }
            if self.current and attrs_dict.get('data-post'):
                post = attrs_dict['data-post']
                self.current['external_id'] = post.rsplit('/', 1)[-1]
                self.current['canonical_url'] = f'https://t.me/{post}'
        # These semantic classes are used on divs, spans and anchors in
        # different Telegram page revisions. Capture them independently of
        # the concrete HTML tag.
        if self.current and "tgme_widget_message_text" in classes:
            self.capture = "text"
            self.capture_depth = self.div_depth
            self.capture_parts = []
        if self.current and "tgme_widget_message_views" in classes:
            self.capture = "views"
            self.capture_depth = self.div_depth
            self.capture_parts = []
        if self.current and "tgme_reaction_count" in classes:
            self.capture = "reactions"
            self.capture_depth = self.div_depth
            self.capture_parts = []
        if self.current and tag == "a":
            if "tgme_widget_message_photo_wrap" in classes:
                match = re.search(r"background-image\s*:\s*url\(\s*(['\"]?)(.*?)\1\s*\)", attrs_dict.get('style', ''), re.I)
                if match:
                    value = candidate(match.group(2), self.current['canonical_url'] or self.page_url)
                    if value:
                        self.current['metadata']['image_candidates'].append(value)
            href = attrs_dict.get("href")
            if href:
                self.current_anchor = href
                if href.startswith("http") and href not in self.current["outbound_urls"]:
                    self.current["outbound_urls"].append(href)
            if "tgme_widget_message_date" in classes:
                if self.current.get("canonical_url") == "":
                    self.current["canonical_url"] = urljoin(self.page_url, href or "")
                match = re.search(r"/(\d+)$", href or "")
                if match:
                    self.current["external_id"] = match.group(1)
        if self.current and tag == "time":
            value = attrs_dict.get("datetime")
            if value:
                self.current["published_at"] = parse_date(value)

    def handle_endtag(self, tag: str):
        if self.current and self.capture and tag in {"div", "span"}:
            if self.capture_depth == self.div_depth:
                value = " ".join(self.capture_parts).strip()
                if self.capture == "text":
                    self.current["text"] = truncate(value)
                    self.current["title"] = (value.split("\n", 1)[0] or value[:100]).strip()
                elif self.capture == "views":
                    self.current["views"] = _number(value)
                elif self.capture == "reactions":
                    self.current["reactions"] += _number(value)
                self.capture = None
                self.capture_depth = None
                self.capture_parts = []
        if tag == "a":
            self.current_anchor = None
        if tag == "div":
            if self.current and self.message_depth == self.div_depth:
                if self.current.get("external_id") and self.current.get("text"):
                    self.messages.append(self.current)
                self.current = None
                self.message_depth = None
                self.capture = None
            self.div_depth = max(0, self.div_depth - 1)

    def handle_data(self, data: str):
        if self.current and self.capture:
            value = " ".join(data.split())
            if value:
                self.capture_parts.append(value)


def _number(value: str) -> int:
    try:
        compact = value.strip().lower().replace(",", ".").replace(" ", "")
        multiplier = 1
        if compact.endswith("k"):
            multiplier = 1_000
            compact = compact[:-1]
        elif compact.endswith("m"):
            multiplier = 1_000_000
            compact = compact[:-1]
        number = float(re.sub(r"[^0-9.]", "", compact) or "0")
        return int(number * multiplier)
    except (TypeError, ValueError):
        return 0


def parse_telegram(body: str, channel: str, page_url: str) -> list[dict]:
    parser = TelegramParser(channel, page_url)
    parser.feed(body)
    for item in parser.messages:
        item['metadata']['image_candidates'] = unique_candidates(item['metadata']['image_candidates'])
        for image in item['metadata']['image_candidates']:
            image['page_url'] = item['canonical_url'] or page_url
        item["source_id"] = f"telegram-{channel}"
        item["source_type"] = "telegram"
        item["metrics"] = {"views": item.pop("views", 0), "reactions": item.pop("reactions", 0)}
        item["outbound_urls"] = sorted(set(item["outbound_urls"] + extract_urls(item["text"])))
    return parser.messages
