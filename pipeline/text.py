"""HTML and text normalisation helpers."""

from __future__ import annotations

import hashlib
import html
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

try:  # Optional production parser; stdlib parser remains the fallback.
    from selectolax.parser import HTMLParser as SelectolaxHTMLParser
except ImportError:  # pragma: no cover - exercised when the optional package is absent
    SelectolaxHTMLParser = None

try:  # Optional main-content extractor; feeds and Telegram still work without it.
    import trafilatura
except ImportError:  # pragma: no cover - exercised when the optional package is absent
    trafilatura = None


SPACE_RE = re.compile(r"\s+")
WORD_RE = re.compile(r"[^\w\u0400-\u04ff]+", re.UNICODE)


class TextExtractor(HTMLParser):
    """Extract visible text and links without third-party HTML libraries."""

    SKIP = {"script", "style", "noscript", "svg", "template"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []
        self.skip_depth = 0
        self.href: str | None = None

    def handle_starttag(self, tag: str, attrs):
        if tag in self.SKIP:
            self.skip_depth += 1
        if tag == "a":
            attrs_dict = dict(attrs)
            self.href = attrs_dict.get("href")

    def handle_endtag(self, tag: str):
        if tag in self.SKIP and self.skip_depth:
            self.skip_depth -= 1
        if tag == "a":
            self.href = None

    def handle_data(self, data: str):
        if self.skip_depth:
            return
        value = SPACE_RE.sub(" ", html.unescape(data)).strip()
        if value:
            self.parts.append(value)
        if self.href and self.href not in self.links:
            self.links.append(self.href)

    def result(self) -> tuple[str, list[str]]:
        return SPACE_RE.sub(" ", " ".join(self.parts)).strip(), self.links


def clean_html(value: str, *, base_url: str | None = None) -> tuple[str, list[str]]:
    parser = TextExtractor()
    parser.feed(value or "")
    text, links = parser.result()
    if base_url:
        links = [urljoin(base_url, link) for link in links]
    return text, links


def extract_main_text(value: str, *, url: str | None = None) -> tuple[str, list[str]]:
    """Extract article text while preserving a dependency-free fallback.

    Trafilatura is deliberately optional: Telegram posts and RSS entries do
    not need a full article extractor, while final web pages benefit from
    boilerplate removal. Links are collected separately from the selected
    text so source evidence is never lost.
    """
    if trafilatura is not None:
        try:
            extracted = trafilatura.extract(
                value,
                url=url,
                include_links=True,
                include_comments=False,
                include_tables=True,
                output_format="txt",
            )
            if extracted and len(extracted.strip()) >= 240:
                text, links = clean_html(value, base_url=url)
                return extracted.strip(), links
        except Exception:
            pass
    if SelectolaxHTMLParser is not None:
        try:
            tree = SelectolaxHTMLParser(value)
            for node in tree.css("script,style,noscript,svg,template,nav,header,footer,aside"):
                node.decompose()
            text = SPACE_RE.sub(" ", tree.body.text(separator=" ") if tree.body else tree.text(separator=" ")).strip()
            links = [urljoin(url, node.attributes["href"]) if url and node.attributes.get("href") else node.attributes.get("href", "") for node in tree.css("a[href]")]
            links = [link for link in links if link]
            if text:
                return text, sorted(set(links))
        except Exception:
            pass
    return clean_html(value, base_url=url)


def normalise_title(value: str) -> str:
    value = value.lower().replace("ё", "е")
    return SPACE_RE.sub(" ", WORD_RE.sub(" ", value)).strip()


def fingerprint(value: str) -> str:
    return hashlib.sha256(normalise_title(value).encode("utf-8")).hexdigest()[:24]


def extract_urls(value: str) -> list[str]:
    return sorted(set(re.findall(r"https?://[^\s<>\]\)]+", value or "")))


def truncate(value: str, limit: int = 12000) -> str:
    value = value or ""
    if len(value) <= limit:
        return value
    return value[:limit].rsplit(" ", 1)[0] + "…"
