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
import time
from pathlib import Path

from .net import FetchError, fetch_bytes, fetch_text
from .images import obtain_image
from .ranking import PERSONAL_SECTIONS, SPORTS_SECTIONS, combine_score, deepseek_score, classify, sports_team_excluded
from .render import write_issue, write_newspaper
from .sources import collect_source
from .storage import Store, now_iso, stable_id


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "sources.json"
DEFAULT_TOPICS = ROOT / "config" / "topics.json"
DEFAULT_DB = ROOT / "data" / "newsletter.sqlite3"
DEFAULT_OUTPUT = ROOT / "output" / "issues"


def load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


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


def collect(config_path: str | Path, db_path: str | Path, *, max_fetched: int = 30) -> dict:
    if max_fetched < 1:
        raise ValueError("max_fetched must be positive")
    config = load_json(config_path)
    sources = [source for source in config.get("sources", []) if source.get("enabled", True)]
    store = Store(db_path)
    stats = {"sources": 0, "items": 0, "item_ids": [], "errors": []}
    seen: set[str] = set()
    try:
        for index, source in enumerate(sources):
            remaining = max_fetched - stats["items"]
            if not remaining:
                break
            source_limit = (remaining + len(sources) - index - 1) // (len(sources) - index)
            stats["sources"] += 1
            result = collect_source(source, limit=source_limit)
            if result.error:
                stats["errors"].append({"source": result.source_id, "error": result.error})
                logging.warning("source %s failed: %s", result.source_id, result.error)
                continue
            accepted = 0
            for item in result.items:
                item_id = stable_id(item)
                if item_id in seen:
                    continue
                if accepted >= source_limit:
                    break
                store.upsert_item(item)
                seen.add(item_id)
                stats["item_ids"].append(item_id)
                stats["items"] += 1
                accepted += 1
            logging.info("source %s: %d items (limit %d)", source["id"], accepted, source_limit)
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


def build(config_path: str | Path, topic_path: str | Path, db_path: str | Path, output_dir: str | Path, *, as_of: dt.datetime | None = None, days: int = 7, max_items: int = 15, item_ids: list[str] | None = None, min_score: float = 65, section_targets: dict | None = None) -> dict:
    topic_config = load_json(topic_path)
    topics = topic_config.get("topics", {})
    targets = topic_config.get("section_targets", {}) if section_targets is None else section_targets
    if not isinstance(targets, dict) or any(
        key not in PERSONAL_SECTIONS | {"tech"} or type(value) is not int or value < 0
        for key, value in targets.items()
    ):
        raise ValueError("section_targets: ожидается словарь рубрик tech/salavat/tottenham/interesting/humor с целыми лимитами >= 0")
    source_config = {source["id"]: source for source in load_json(config_path).get("sources", [])}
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
        reused_scores = 0
        new_scores = 0
        api_key = os.getenv("DEEPSEEK_API_KEY")
        for index, item in enumerate(rows, 1):
            source = source_config.get(item["source_id"], {})
            item.setdefault("metadata", {}).update({key: source[key] for key in ("section", "satire") if key in source})
            matches, excluded = classify(item, topics)
            if excluded or not matches:
                continue
            if item["metadata"].get("section") == "humor" and not item["metadata"].get("satire"):
                # Keep the entire joke, including its punchline, within the shortest article layout.
                if not item.get("text", "").strip() or len(item["text"]) > 650:
                    continue
            score = store.get_score(item["id"], "deepseek")
            if score and score.get("headline_ru") and score.get("summary_ru"):
                if item["metadata"].get("section") in PERSONAL_SECTIONS:
                    score = combine_score(item, score, topics)
                reused_scores += 1
            else:
                score = combine_score(item, None, topics)
            item["score"] = score
            candidates.append(item)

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
            section = _section(item, item["score"])
            group = section if section in PERSONAL_SECTIONS else "tech"
            if targets and section_counts.get(group, 0) >= targets.get(group, 0):
                continue
            if group != "humor" and len(item.get("full_text", "")) < 300 and (group != "tech" or item.get("score", {}).get("total", 0) >= min_score):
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
                    final_score = combine_score(item, model_score, topics)
                    store.save_score(item["id"], "deepseek", final_score)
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
            if group == "humor" and not item["metadata"].get("satire"):
                final_score = {**final_score, "headline_ru": "Анекдот дня", "deck_ru": "",
                               "summary_ru": item["text"].strip(), "why_it_matters_ru": "", "limitations_ru": []}
            final_items.append({
                "id": item["id"],
                "rank": len(final_items) + 1,
                "section": _section(item, final_score),
                "team_scope": "men_first_team" if group in SPORTS_SECTIONS else None,
                "satire": bool(item["metadata"].get("satire")),
                "topic": (final_score.get("matched_topics") or ["general"])[0],
                "source_type": item["source_type"],
                "source_name": source_config.get(item["source_id"], {}).get("name", item["source_id"]),
                "source_url": item.get("canonical_url") or source_config.get(item["source_id"], {}).get("url", ""),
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
    if section in PERSONAL_SECTIONS:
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
        if len(targets) != len(pairs) or any(key not in PERSONAL_SECTIONS | {"tech"} or count < 0 for key, count in targets.items()):
            raise ValueError
        return targets
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Используйте tech=8,salavat=2,tottenham=2,interesting=2,humor=1 или none") from exc


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="The Agent Times information pipeline")
    parser.add_argument("command", choices=["collect", "build", "render", "run-once", "scheduler"])
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--topics", default=str(DEFAULT_TOPICS))
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--issue", help="Saved issue JSON for offline PDF rendering (default: <output>/latest.json)")
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--days", type=int, default=7, help="Publication window in days; 1 also selects a daily schedule")
    parser.add_argument("--max-items", type=int, choices=range(1, 16), default=15, help="Target number of accepted stories; rejected candidates are replaced from the collected batch")
    parser.add_argument("--max-fetched", type=int, default=30, help="Maximum total unique materials collected across all sources")
    parser.add_argument("--min-score", type=float, default=65, help="Minimum final editorial score, 0–100 (default: 65)")
    parser.add_argument("--section-targets", type=_parse_section_targets, help="Section limits, e.g. tech=8,salavat=2,tottenham=2,interesting=2,humor=1; none disables limits (default: topics config)")
    return parser


def main() -> None:
    load_env()
    parser = make_parser()
    args = parser.parse_args()
    if not 1 <= args.days <= 540:
        parser.error("--days must be between 1 and 540")
    if args.max_fetched < 1:
        parser.error("--max-fetched must be positive")
    if not 0 <= args.min_score <= 100:
        parser.error("--min-score must be between 0 and 100")
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "render":
        issue = load_json(args.issue or Path(args.output) / "latest.json")
        typst_path, pdf_path = write_newspaper(args.output, issue)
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
