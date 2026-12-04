"""Command line entry point.

Examples:
  python -m pipeline.main collect
  python -m pipeline.main build
  python -m pipeline.main render
  python -m pipeline.main run-once
  python -m pipeline.main scheduler
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from .net import FetchError, fetch_bytes, fetch_text
from .images import obtain_image
from .ranking import classify, combine_score, deepseek_score, editorial_context, sports_team_excluded
from .render import write_issue, write_newspaper
from .settings import DEFAULT_SOURCES, DEFAULT_TOPICS, ROOT, check_fields, default_topics, load_json, publication_settings
from .sources import collect_source
from .storage import Store, now_iso, stable_id


DEFAULT_DB = ROOT / "data" / "newsletter.sqlite3"
DEFAULT_OUTPUT = ROOT / "output" / "issues"
URL_SOURCE_TYPES = ("telegram", "rss", "atom", "habr")
SOURCE_FIELDS = {
    "id", "type", "name", "section", "topics", "trust_weight", "enabled", "satire",
    "url", "channel", "search_query", "max_results", "limit", "queries", "per_page",
}


def load_env(path: str | Path = ROOT / ".env") -> None:
    """Read simple KEY=value settings without executing shell commands."""
    path = Path(path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().removeprefix("export ")
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if not key.isidentifier():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].rstrip()
        os.environ.setdefault(key, value)


def _configured_sources(path: str | Path, *, strict: bool = False) -> dict:
    config = load_json(path)
    if strict:
        check_fields(config, {"sources"}, str(path))
    configured = config.get("sources")
    if not isinstance(configured, list) or any(not isinstance(source, dict) for source in configured):
        raise ValueError(f"{path}: sources должен быть списком объектов")
    sources = {}
    for index, source in enumerate(configured):
        location = f"{path}: sources[{index}]"
        if strict:
            check_fields(source, SOURCE_FIELDS, location)
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError(f"{location}: id должен быть непустой строкой")
        if source_id in sources:
            raise ValueError(f"{location}: повторяющийся id источника {source_id!r}")
        if "section" in source and (not isinstance(source["section"], str) or not source["section"].strip()):
            raise ValueError(f"{location}: section источника {source_id!r} должна быть непустой строкой")
        if strict:
            _check_source(source, f"{location} ({source_id})")
        sources[source_id] = source
    return sources


def _check_source(source: dict, location: str) -> None:
    source_type = source.get("type")
    if source_type not in (*URL_SOURCE_TYPES, "arxiv", "huggingface", "openalex"):
        raise ValueError(f"{location}: неизвестный тип источника {source_type!r}")
    for field in ("name", "channel", "url", "search_query"):
        if field in source and (not isinstance(source[field], str) or not source[field].strip()):
            raise ValueError(f"{location}: {field} должно быть непустой строкой")
    if "url" in source or source_type in URL_SOURCE_TYPES:
        try:
            url = urlsplit(source.get("url", ""))
            valid_url = url.scheme in ("http", "https") and url.hostname and url.port != 0
        except ValueError:
            valid_url = False
        if not valid_url:
            raise ValueError(f"{location}: url должен быть полным адресом HTTP или HTTPS")
    if source_type == "arxiv" and "search_query" not in source:
        raise ValueError(f"{location}: для arxiv нужно поле search_query")
    if ("queries" in source or source_type == "openalex") and (not source.get("queries") or not _keyword_list(source["queries"])):
        raise ValueError(f"{location}: queries должен быть непустым списком запросов")
    if not _keyword_list(source.get("topics", [])):
        raise ValueError(f"{location}: topics должен быть списком строк")
    for field in ("enabled", "satire"):
        if field in source and type(source[field]) is not bool:
            raise ValueError(f"{location}: {field} должно быть true или false")
    for field in ("max_results", "limit", "per_page"):
        if field in source and (type(source[field]) is not int or source[field] < 1):
            raise ValueError(f"{location}: {field} должно быть положительным целым числом")
    weight = source.get("trust_weight", 0.8)
    if type(weight) not in (int, float) or not 0 <= weight <= 1:
        raise ValueError(f"{location}: trust_weight должно быть числом от 0 до 1")


def _enabled_sources(path: str | Path) -> dict:
    return {key: source for key, source in _configured_sources(path).items() if source.get("enabled", True)}


def collect(config_path: str | Path, db_path: str | Path, *, max_fetched: int = 30) -> dict:
    if max_fetched < 1:
        raise ValueError("max_fetched must be positive")
    sources = list(_enabled_sources(config_path).values())
    store = Store(db_path)
    stats = {"sources": 0, "items": 0, "item_ids": [], "errors": [], "source_counts": {}}
    seen: set[str] = set()
    try:
        for index, source in enumerate(sources):
            remaining = max_fetched - stats["items"]
            if not remaining:
                break
            source_limit = (remaining + len(sources) - index - 1) // (len(sources) - index)
            stats["sources"] += 1
            result = collect_source(source, limit=source_limit)
            counts = stats["source_counts"][source["id"]] = {"received": len(result.items), "saved": 0}
            if result.error:
                stats["errors"].append({"source": result.source_id, "error": result.error})
                logging.warning("source %s failed: %s", result.source_id, result.error)
                continue
            for item in result.items:
                item_id = stable_id(item)
                if item_id in seen:
                    continue
                if counts["saved"] >= source_limit:
                    break
                store.upsert_item(item)
                seen.add(item_id)
                stats["item_ids"].append(item_id)
                stats["items"] += 1
                counts["saved"] += 1
            logging.info("collect: %s: received %d, saved %d (limit %d)", source["id"], counts["received"], counts["saved"], source_limit)
        store.save_collection(stats)
    finally:
        store.close()
    return stats


def _period(now: dt.datetime | None = None, days: int = 7) -> tuple[dt.datetime, dt.datetime]:
    end = now or dt.datetime.now(dt.timezone.utc)
    start = end - dt.timedelta(days=days)
    return start, end


def _fetch_full_text(item: dict) -> str:
    if item.get("full_text"):
        return item["full_text"]
    if item.get("source_type") == "telegram":
        return item.get("text", "")
    candidates = [item.get("canonical_url", "")]
    arxiv_id = item.get("metadata", {}).get("arxiv_id")
    if arxiv_id:
        candidates.insert(0, f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}")
    for url in candidates:
        if not url:
            continue
        try:
            if url.lower().endswith(".pdf"):
                try:
                    from pypdf import PdfReader
                    import io
                    reader = PdfReader(io.BytesIO(fetch_bytes(url, timeout=45, max_bytes=30 * 1024 * 1024)))
                    text = "\n".join(page.extract_text() or "" for page in reader.pages)
                except ImportError:
                    text = ""
            else:
                html = fetch_text(url, timeout=30)
                from .text import extract_main_text
                text, _ = extract_main_text(html, url=url)
            if len(text) >= 300:
                return text
        except FetchError:
            continue
    return item.get("text", "")


def _keyword_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(word, str) and word.strip() for word in value)


def _topic_settings(topic_path: str | Path, *, strict: bool = False) -> tuple[dict, list, dict, dict]:
    topic_config = load_json(topic_path)
    if strict:
        check_fields(topic_config, {"topics", "exclude", "sections", "section_targets"}, str(topic_path))
    topics = topic_config.get("topics", {})
    excludes = topic_config.get("exclude", [])
    sections = topic_config["sections"] if "sections" in topic_config else default_topics().get("sections", {})
    if not isinstance(topics, dict) or not all(_keyword_list(words) for words in topics.values()) or not _keyword_list(excludes):
        raise ValueError(f"{topic_path}: темы и exclude должны содержать списки ключевых слов")
    if not isinstance(sections, dict) or any(
        not isinstance(section, dict)
        or section.get("genre", "general") not in ("general", "news", "sports", "humor")
        or section.get("team_scope") not in (None, "men_first_team")
        or not _keyword_list(section.get("exclude", []))
        or any(not isinstance(section[key], str) or not section[key].strip() for key in ("label", "short_label") if key in section)
        for section in sections.values()
    ):
        raise ValueError(f"{topic_path}: проверьте записи в sections")
    if strict:
        for name, section in sections.items():
            check_fields(section, {"label", "short_label", "genre", "team_scope", "exclude"}, f"{topic_path}: sections.{name}")
    return topics, excludes, sections, topic_config.get("section_targets", {})


def _check_section_targets(targets: dict, known_sections: set) -> None:
    if not isinstance(targets, dict) or any(not key or type(value) is not int or value < 0 for key, value in targets.items()):
        raise ValueError("section_targets: укажите рубрики из конфигов и целые лимиты >= 0")
    unknown = sorted(map(repr, targets.keys() - known_sections))
    if unknown:
        raise ValueError(f"section_targets: неизвестные рубрики: {', '.join(unknown)}")


def check_config(config_path: str | Path, topic_path: str | Path, section_targets: dict | None = None) -> None:
    sources = _configured_sources(config_path, strict=True)
    _, _, sections, targets = _topic_settings(topic_path, strict=True)
    known_sections = set(sections) | {"tech"}
    urls = {}
    for source_id, source in sources.items():
        if "section" in source and source["section"] not in known_sections:
            raise ValueError(f"{config_path}: источник {source_id!r} ссылается на неизвестную рубрику {source['section']!r}")
        if source.get("enabled", True) and source["type"] in URL_SOURCE_TYPES:
            url = urlsplit(source["url"])._replace(fragment="").geturl()
            if url in urls:
                raise ValueError(f"{config_path}: источники {urls[url]!r} и {source_id!r} используют один URL")
            urls[url] = source_id
    _check_section_targets(targets, known_sections)
    if section_targets is not None:
        _check_section_targets(section_targets, known_sections)
    publication_settings()


def build(config_path: str | Path, topic_path: str | Path, db_path: str | Path, output_dir: str | Path, *, as_of: dt.datetime | None = None, days: int = 7, max_items: int = 15, item_ids: list[str] | None = None, min_score: float = 65, section_targets: dict | None = None) -> dict:
    topics, excludes, sections, configured_targets = _topic_settings(topic_path)
    targets = configured_targets if section_targets is None else section_targets
    source_config = _enabled_sources(config_path)
    known_sections = set(sections) | {"tech"} | {source["section"] for source in source_config.values() if "section" in source}
    _check_section_targets(targets, known_sections)
    start, end = _period(as_of, days)
    store = Store(db_path)
    try:
        if item_ids is None:
            item_ids = store.latest_collection_ids()
        if not item_ids:
            raise RuntimeError("Нет материалов последнего сбора. Сначала выполните collect или run-once.")
        rows = store.items_since(start.isoformat(), end.isoformat(), item_ids=item_ids)
        logging.info("build: loaded %d stored items", len(rows))
        candidates = []
        source_counts = {key: {"in_period": 0, "matched": 0, "selected": 0} for key in source_config}
        reused_scores = 0
        new_scores = 0
        api_key = os.getenv("DEEPSEEK_API_KEY")
        for item in rows:
            source = source_config.get(item["source_id"])
            if source is None:
                continue
            counts = source_counts[item["source_id"]]
            counts["in_period"] += 1
            metadata = item["metadata"]
            section = metadata["section"] = source.get("section")
            metadata["satire"] = source.get("satire", False)
            if "trust_weight" in source:
                metadata["trust_weight"] = source["trust_weight"]
            item["section_settings"] = sections.get(section, {})
            matches, excluded = classify(item, topics, exclude=excludes)
            if excluded or not matches:
                continue
            if not section:
                section = next((name for name in matches if name in sections), None)
                if section:
                    metadata["section"] = section
                    item["section_settings"] = sections[section]
                    if classify(item, topics, exclude=excludes)[1]:
                        continue
            item["topic_keywords"] = {name: topics.get(name, []) for name in matches}
            genre = item["section_settings"].get("genre", "general")
            if genre == "humor" and not metadata["satire"]:
                # Keep the entire joke, including its punchline, within the shortest article layout.
                if not item.get("text", "").strip() or len(item["text"]) > 650:
                    continue
            score = store.get_score(item["id"], "deepseek")
            if (score and score.get("headline_ru") and score.get("summary_ru")
                    and (not api_key or score.get("editorial_context") == editorial_context(item))):
                if section:
                    score = combine_score(item, score, topics, exclude=excludes)
                reused_scores += 1
            else:
                score = combine_score(item, topics=topics, exclude=excludes)
            item["score"] = score
            candidates.append(item)
            counts["matched"] += 1

        candidates.sort(key=lambda item: float(item["score"].get("total", 0)), reverse=True)
        selected = _select(candidates)
        logging.info(
            "build: %d candidates, %d unique candidates, target: %d, reused scores: %d",
            len(candidates),
            len(selected),
            max_items,
            reused_scores,
        )
        final_items = []
        section_counts: dict[str, int] = {}
        for item in selected:
            if len(final_items) >= max_items:
                break
            group = item["metadata"].get("section") or "tech"
            settings = item["section_settings"]
            genre = settings.get("genre", "general")
            if targets and section_counts.get(group, 0) >= targets.get(group, 0):
                continue
            if genre != "humor" and len(item.get("full_text", "")) < 300 and (group != "tech" or item.get("score", {}).get("total", 0) >= min_score):
                full = _fetch_full_text(item)
                if full and full != item.get("full_text", ""):
                    store.update_full_text(item["id"], full)
                    item["full_text"] = full
            final_score = item["score"]
            if api_key and not (final_score.get("headline_ru") and final_score.get("summary_ru")):
                new_scores += 1
                try:
                    logging.info("build: preparing Russian copy — %s", item.get("title", "")[:100])
                    model_score = deepseek_score(item, api_key, os.getenv("DEEPSEEK_MODEL", "deepseek-flash"))
                    final_score = combine_score(item, model_score, topics, exclude=excludes)
                    store.save_score(item["id"], "deepseek", {**final_score, "editorial_context": editorial_context(item)})
                except FetchError as exc:
                    logging.warning("Skipping material without editorial copy: %s", exc)
                    continue
            if sports_team_excluded(item, final_score):
                logging.info("build: skipped women's or youth team — %s", item.get("title", "")[:80])
                continue
            if final_score.get("excluded") or float(final_score.get("total", 0)) < min_score or float(final_score.get("relevance", 0)) < 3:
                logging.info(
                    "build: rejected %s (score=%s, relevance=%s); trying next candidate",
                    item.get("title", "")[:80], final_score.get("total"), final_score.get("relevance"),
                )
                continue
            if genre == "humor" and not item["metadata"].get("satire"):
                final_score = {**final_score, "headline_ru": "Анекдот дня", "deck_ru": "",
                               "summary_ru": item["text"].strip(), "why_it_matters_ru": "", "limitations_ru": []}
            source = source_config[item["source_id"]]
            section = _section(item, final_score)
            label = settings.get("label", section.replace("-", " ").replace("_", " ").upper())
            final_items.append({
                "id": item["id"],
                "rank": len(final_items) + 1,
                "section": section,
                "section_group": group,
                "section_genre": genre,
                **({"section_label": label, "section_short_label": settings.get("short_label", label)}
                   if item["metadata"].get("section") else {}),
                "team_scope": settings.get("team_scope"),
                "satire": bool(item["metadata"].get("satire")),
                "topic": item["metadata"].get("section") or next(iter(item["topic_keywords"])),
                "source_type": item["source_type"],
                "source_name": source.get("name", item["source_id"]),
                "source_url": item.get("canonical_url") or source.get("url", ""),
                "canonical_url": item.get("canonical_url", ""),
                "published_at": item.get("published_at"),
                "publication_status": item.get("metadata", {}).get("publication_status", "material"),
                "content_depth": "full_text" if len(item.get("full_text", "")) >= 300 else "abstract_or_post",
                "title": item.get("title", ""),
                "text": item.get("text", ""),
                "full_text": item.get("full_text", ""),
                "score": final_score,
                "headline_ru": final_score.get("headline_ru") or item.get("title", ""),
                "deck_ru": final_score.get("deck_ru", ""),
                "summary_ru": final_score.get("summary_ru") or item.get("text", ""),
                "why_it_matters_ru": final_score.get("why_it_matters_ru", ""),
                "limitations_ru": final_score.get("limitations_ru", []),
                "evidence_urls": final_score.get("evidence_urls") or item.get("outbound_urls", []),
                "tags": item.get("tags", []),
            })
            section_counts[group] = section_counts.get(group, 0) + 1
            source_counts[item["source_id"]]["selected"] += 1
        for source_id, counts in source_counts.items():
            logging.info("build: %s: in period %d, matched %d, selected %d", source_id, counts["in_period"], counts["matched"], counts["selected"])
        if not final_items:
            raise RuntimeError("Нет свежих материалов с готовым текстом; предыдущий выпуск сохранён.")
        final_items.sort(key=lambda item: float(item["score"].get("total", 0)), reverse=True)
        for rank, item in enumerate(final_items, 1):
            item["rank"] = rank
        # Download only accepted stories; image discovery must not affect scoring.
        originals = {item['id']: item for item in selected}
        for item in final_items:
            image = obtain_image(originals[item['id']], output_dir)
            if image:
                item['image'] = image
        shortage = max_items - len(final_items)
        if shortage:
            logging.warning(
                "build: requested %d stories, prepared %d; all %d unique candidates were considered. "
                "Remaining materials failed quality checks, editorial preparation, or section limits.",
                max_items, len(final_items), len(selected),
            )
        logging.info("build: prepared %d/%d stories; editorial requests: %d", len(final_items), max_items, new_scores)
        logging.info("build: sections %s; targets %s", section_counts, targets or "unrestricted")
        local_end = end.astimezone(dt.timezone(dt.timedelta(hours=5)))
        issue_id = local_end.strftime("%Y-%m-%d" if days == 1 else "%G-W%V")
        issue = {
            "issue_id": issue_id,
            "generated_at": now_iso(),
            "timezone": "Asia/Yekaterinburg",
            "period_start": start.date().isoformat(),
            "period_end": end.date().isoformat(),
            "items": final_items,
            "run_stats": {"candidates": len(candidates), "selected": len(final_items), "target": max_items, "editorial_calls": new_scores, "shortage": shortage, "min_score": min_score,
                          "source_counts": source_counts,
                          "section_targets": targets, "section_counts": section_counts,
                          "section_shortages": {key: max(0, value - section_counts.get(key, 0)) for key, value in targets.items()}},
        }
        write_issue(output_dir, issue)
        store.save_issue(issue_id, start.isoformat(), end.isoformat(), issue)
        return issue
    finally:
        store.close()


def _select(candidates: list[dict]) -> list[dict]:
    selected: list[dict] = []
    seen_clusters: set[str] = set()
    for item in candidates:
        score = item.get("score", {})
        if score.get("excluded"):
            continue
        cluster = _cluster(item)
        if cluster in seen_clusters:
            continue
        selected.append(item)
        seen_clusters.add(cluster)
    return selected


def _section(item: dict, score: dict) -> str:
    section = item.get("metadata", {}).get("section")
    if section:
        return section
    category = score.get("category")
    if category in {"research", "engineering", "news"}:
        return category
    if item.get("source_type") in {"arxiv", "huggingface", "openalex"}:
        return "research"
    if item.get("source_type") == "telegram":
        return "news"
    return "engineering"


def _cluster(item: dict) -> str:
    metadata = item.get("metadata", {})
    return str(metadata.get("arxiv_id") or metadata.get("doi") or item.get("fingerprint") or item.get("title", "").lower()[:80])


def scheduler(args) -> None:
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise RuntimeError("Для автоматического выпуска нужен DEEPSEEK_API_KEY в окружении или .env.")
    logging.info("scheduler started; timezone=%s", "Asia/Yekaterinburg")
    last_collect = None
    last_build = None
    while True:
        now = dt.datetime.now(dt.timezone.utc)
        local = now.astimezone(dt.timezone(dt.timedelta(hours=5)))
        collect_key = local.strftime("%Y-%m-%d-%H")
        build_key = local.strftime("%Y-%m-%d" if args.days == 1 else "%G-W%V")
        try:
            if local.hour in {1, 7, 13, 19} and collect_key != last_collect:
                collect(args.config, args.db, max_fetched=args.max_fetched)
                last_collect = collect_key
            if (args.days == 1 or local.weekday() == 5) and local.hour == 9 and build_key != last_build:
                store = Store(args.db)
                try:
                    already_built = store.has_issue(build_key)
                finally:
                    store.close()
                if not already_built:
                    stats = collect(args.config, args.db, max_fetched=args.max_fetched)
                    if not stats["items"]:
                        raise RuntimeError("Источники не вернули материалов; выпуск не обновлён.")
                    build(args.config, args.topics, args.db, args.output, days=args.days, max_items=args.max_items, item_ids=stats["item_ids"], min_score=args.min_score, section_targets=args.section_targets)
                last_build = build_key
        except Exception:
            logging.exception("Automatic cycle failed; retrying in 60 seconds")
            time.sleep(60)
            continue
        time.sleep(30)


def _parse_section_targets(value: str) -> dict:
    if value == "none":
        return {}
    try:
        pairs = [part.split("=") for part in value.split(",")]
        targets = {key: int(count) for key, count in pairs}
        if len(targets) != len(pairs) or any(not re.fullmatch(r"[\w-]+", key) or count < 0 for key, count in targets.items()):
            raise ValueError
        return targets
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Используйте рубрика=число,рубрика=число или none") from exc


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="The Agent Times information pipeline")
    parser.add_argument("command", choices=["render", "check-config", "collect", "build", "run-once", "scheduler"])
    parser.add_argument("--sources", "--config", dest="config", default=str(DEFAULT_SOURCES), help="Sources JSON (default: config/sources.json)")
    parser.add_argument("--topics", default=str(DEFAULT_TOPICS), help="Topics and sections JSON (default: config/topics.json)")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--issue", help="Saved issue JSON for offline PDF rendering (default: <output>/latest.json)")
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--days", type=int, default=7, help="Publication window in days; 1 also selects a daily schedule")
    parser.add_argument("--max-items", type=int, choices=range(1, 16), default=15, help="Target number of accepted stories; rejected candidates are replaced from the collected batch")
    parser.add_argument("--max-fetched", type=int, default=30, help="Maximum total unique materials collected across all sources")
    parser.add_argument("--min-score", type=float, default=65, help="Minimum final editorial score, 0–100 (default: 65)")
    parser.add_argument("--section-targets", type=_parse_section_targets, help="Section limits, e.g. tech=8,books=2; none disables limits (default: topics config)")
    return parser


def main() -> None:
    parser = make_parser()
    args = parser.parse_args()
    if args.command == "check-config":
        try:
            check_config(args.config, args.topics, args.section_targets)
        except (OSError, ValueError) as exc:
            parser.exit(2, f"Ошибка конфигурации: {exc}\n")
        print("Конфигурация проверена.")
        return
    load_env()
    if not 1 <= args.days <= 540:
        parser.error("--days must be between 1 and 540")
    if args.max_fetched < 1:
        parser.error("--max-fetched must be positive")
    if not 0 <= args.min_score <= 100:
        parser.error("--min-score must be between 0 and 100")
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "render":
        try:
            issue = load_json(args.issue or Path(args.output) / "latest.json")
            typst_path, pdf_path = write_newspaper(args.output, issue)
        except (OSError, ValueError) as exc:
            parser.exit(2, f"Ошибка сборки PDF: {exc}\n")
        print(json.dumps({"typst": str(typst_path), "pdf": str(pdf_path) if pdf_path else None}, ensure_ascii=False, indent=2))
    elif args.command == "collect":
        print(json.dumps(collect(args.config, args.db, max_fetched=args.max_fetched), ensure_ascii=False, indent=2))
    elif args.command == "build":
        print(json.dumps(build(args.config, args.topics, args.db, args.output, days=args.days, max_items=args.max_items, min_score=args.min_score, section_targets=args.section_targets), ensure_ascii=False, indent=2))
    elif args.command == "run-once":
        if not os.getenv("DEEPSEEK_API_KEY"):
            parser.error("run-once requires DEEPSEEK_API_KEY in environment or .env")
        stats = collect(args.config, args.db, max_fetched=args.max_fetched)
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        if not stats["items"]:
            raise RuntimeError("Источники не вернули материалов; предыдущий выпуск сохранён.")
        print(json.dumps(build(args.config, args.topics, args.db, args.output, days=args.days, max_items=args.max_items, item_ids=stats["item_ids"], min_score=args.min_score, section_targets=args.section_targets), ensure_ascii=False, indent=2))
    else:
        scheduler(args)


if __name__ == "__main__":
    main()
