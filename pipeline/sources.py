"""Adapters for Telegram, RSS/Atom, arXiv, Hugging Face and OpenAlex."""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
from dataclasses import dataclass

from .net import FetchError, fetch_json, fetch_text
from .parsers import parse_feed, parse_telegram, parse_date
from .text import clean_html, extract_urls, truncate


@dataclass
class SourceResult:
    source_id: str
    source_type: str
    items: list[dict]
    error: str | None = None


def _source_metadata(source: dict) -> dict:
    return {key: source[key] for key in ("trust_weight", "section", "satire") if key in source}


def _source_item_base(source: dict, **values) -> dict:
    item = {
        "source_id": source["id"],
        "source_type": source["type"],
        "authors": [],
        "tags": source.get("topics", []),
        "outbound_urls": [],
        "metadata": {"trust_weight": source.get("trust_weight", 0.8)},
        "metrics": {},
    }
    item.update(values)
    item["metadata"].update(_source_metadata(source))
    return item


def _limit_items(items: list[dict], limit: int | None) -> list[dict]:
    if limit is None:
        return items
    return sorted(items, key=lambda item: item.get("published_at") or "", reverse=True)[:limit]


def collect_source(source: dict, *, now: dt.datetime | None = None, limit: int | None = None) -> SourceResult:
    source_type = source.get("type")
    source_id = source["id"]
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        if source_type == "telegram":
            channel = source.get("channel") or source["url"].rstrip("/").split("/")[-1]
            body = fetch_text(source["url"])
            items = parse_telegram(body, channel, source["url"])
            for item in items:
                item["source_id"] = source_id
                item["metadata"].update(_source_metadata(source))
                item["tags"] = sorted(set(item.get("tags", []) + source.get("topics", [])))
            return SourceResult(source_id, source_type, _limit_items(items, limit))

        if source_type in {"rss", "atom", "habr"}:
            body = fetch_text(source["url"], headers={"Accept": "application/rss+xml, application/atom+xml, text/xml"})
            items = parse_feed(body, source_id, source_type)
            for item in items:
                item["metadata"].update(_source_metadata(source))
                item["tags"] = sorted(set(item.get("tags", []) + source.get("topics", [])))
            return SourceResult(source_id, source_type, _limit_items(items, limit))

        if source_type == "arxiv":
            params = {
                "search_query": source["search_query"],
                "start": "0",
                "max_results": str(min(source.get("max_results", 100), limit) if limit is not None else source.get("max_results", 100)),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
            body = fetch_text(url, headers={"Accept": "application/atom+xml"})
            items = parse_arxiv(body, source)
            return SourceResult(source_id, source_type, _limit_items(items, limit))

        if source_type == "huggingface":
            week = now.strftime("%G-W%V")
            params = {"week": week, "sort": "trending", "limit": str(min(source.get("limit", 100), limit) if limit is not None else source.get("limit", 100))}
            url = "https://huggingface.co/api/daily_papers?" + urllib.parse.urlencode(params)
            payload = fetch_json(url, headers=_bearer("HF_TOKEN"))
            items = parse_huggingface(payload, source)
            return SourceResult(source_id, source_type, _limit_items(items, limit))

        if source_type == "openalex":
            items = []
            phrases = source["queries"]
            start = (now - dt.timedelta(days=90)).date().isoformat()
            end = now.date().isoformat()
            for phrase in phrases:
                remaining = None if limit is None else limit - len(items)
                if remaining is not None and remaining <= 0:
                    break
                params = {
                    "search.semantic": phrase,
                    "filter": f"from_publication_date:{start},to_publication_date:{end}",
                    "per-page": str(min(source.get("per_page", 50), remaining) if remaining is not None else source.get("per_page", 50)),
                    "select": "id,doi,title,publication_date,authorships,primary_topic,cited_by_count,best_oa_location,abstract_inverted_index,type",
                }
                url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
                payload = fetch_json(url, headers=_bearer("OPENALEX_API_KEY"))
                items = _limit_items(dedupe_items(items + parse_openalex(payload, source, phrase)), limit)
            return SourceResult(source_id, source_type, items)

        return SourceResult(source_id, source_type, [], f"unsupported source type: {source_type}")
    except (FetchError, ValueError, KeyError, OSError) as exc:
        return SourceResult(source_id, source_type, [], str(exc))


def _bearer(name: str) -> dict[str, str]:
    value = os.getenv(name)
    return {"Authorization": f"Bearer {value}"} if value else {}


def parse_arxiv(body: str, source: dict) -> list[dict]:
    import xml.etree.ElementTree as ET

    root = ET.fromstring(body)
    items = []
    for entry in root:
        if entry.tag.rsplit("}", 1)[-1] != "entry":
            continue
        def child(name: str) -> str:
            for node in entry:
                if node.tag.rsplit("}", 1)[-1] == name:
                    return " ".join(node.itertext()).strip()
            return ""

        url = child("id")
        arxiv_id = url.rstrip("/").rsplit("/", 1)[-1]
        title = " ".join(child("title").split())
        abstract = " ".join(child("summary").split())
        authors = []
        for author in entry:
            if author.tag.rsplit("}", 1)[-1] == "author":
                for name_node in author:
                    if name_node.tag.rsplit("}", 1)[-1] == "name" and name_node.text:
                        authors.append(name_node.text.strip())
        categories = [
            node.attrib.get("term", "")
            for node in entry
            if node.tag.rsplit("}", 1)[-1] == "category"
        ]
        items.append(_source_item_base(
            source,
            external_id=arxiv_id,
            canonical_url=f"https://arxiv.org/abs/{arxiv_id}",
            title=title,
            text=truncate(abstract),
            authors=authors,
            tags=sorted(set(categories + source.get("topics", []))),
            published_at=parse_date(child("published")),
            outbound_urls=[f"https://arxiv.org/pdf/{arxiv_id}", f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"],
            metadata={"arxiv_id": arxiv_id, "trust_weight": source.get("trust_weight", 0.95), "publication_status": "preprint"},
            metrics={},
        ))
    return items


def parse_huggingface(payload, source: dict) -> list[dict]:
    result = []
    for row in payload if isinstance(payload, list) else payload.get("papers", []):
        paper = row.get("paper", row)
        arxiv_id = str(paper.get("id") or row.get("id") or "")
        if not arxiv_id:
            continue
        summary = paper.get("summary") or paper.get("ai_summary") or ""
        title = paper.get("title") or arxiv_id
        result.append(_source_item_base(
            source,
            external_id=arxiv_id,
            canonical_url=f"https://arxiv.org/abs/{arxiv_id}",
            title=title,
            text=truncate(summary),
            authors=[a.get("name", "") for a in paper.get("authors", []) if isinstance(a, dict)],
            tags=source.get("topics", []),
            published_at=parse_date(paper.get("publishedAt") or row.get("publishedAt")),
            outbound_urls=[f"https://huggingface.co/papers/{arxiv_id}"],
            metadata={"arxiv_id": arxiv_id, "hf_trending": row.get("trending", paper.get("upvotes", 0)), "trust_weight": source.get("trust_weight", 0.85), "publication_status": "preprint"},
            metrics={"upvotes": paper.get("upvotes", row.get("upvotes", 0))},
        ))
    return result


def parse_openalex(payload: dict, source: dict, query: str) -> list[dict]:
    result = []
    for row in payload.get("results", []):
        title = row.get("title") or ""
        abstract = _abstract_from_inverted(row.get("abstract_inverted_index"))
        authors = [a.get("author", {}).get("display_name", "") for a in row.get("authorships", [])]
        doi = (row.get("doi") or "").replace("https://doi.org/", "")
        primary = row.get("primary_topic") or {}
        result.append(_source_item_base(
            source,
            external_id=doi or row.get("id", ""),
            canonical_url=row.get("doi") or row.get("id", ""),
            title=title,
            text=truncate(abstract),
            authors=[a for a in authors if a],
            tags=[primary.get("display_name", ""), *source.get("topics", [])],
            published_at=parse_date(row.get("publication_date")),
            outbound_urls=[row.get("doi", "")] if row.get("doi") else [],
            metadata={"doi": doi, "openalex_id": row.get("id"), "query": query, "trust_weight": source.get("trust_weight", 0.9), "publication_status": row.get("type", "article")},
            metrics={"cited_by_count": row.get("cited_by_count", 0)},
        ))
    return result


def _abstract_from_inverted(value) -> str:
    if not isinstance(value, dict):
        return ""
    words: list[tuple[int, str]] = []
    for word, positions in value.items():
        for position in positions or []:
            words.append((position, word))
    return " ".join(word for _, word in sorted(words))


def dedupe_items(items: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for item in items:
        key = item.get("metadata", {}).get("arxiv_id") or item.get("metadata", {}).get("doi") or item.get("canonical_url") or item.get("title")
        if key not in seen or len(item.get("text", "")) > len(seen[key].get("text", "")):
            seen[key] = item
    return list(seen.values())
