"""Command line entry point.

Examples:
  python -m pipeline.main collect
  python -m pipeline.main build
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
from .ranking import combine_score, deepseek_score, classify
from .render import write_issue
from .sources import collect_source
from .storage import Store, now_iso, stable_id


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "sources.json"
DEFAULT_TOPICS = ROOT / "config" / "topics.json"
DEFAULT_DB = ROOT / "data" / "newsletter.sqlite3"
DEFAULT_OUTPUT = ROOT / "output" / "issues"


def load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def collect(config_path: str | Path, db_path: str | Path) -> dict:
    config = load_json(config_path)
    store = Store(db_path)
    stats = {"sources": 0, "items": 0, "errors": []}
    try:
        for source in config.get("sources", []):
            if not source.get("enabled", True):
                continue
            stats["sources"] += 1
            result = collect_source(source)
            if result.error:
                stats["errors"].append({"source": result.source_id, "error": result.error})
                logging.warning("source %s failed: %s", result.source_id, result.error)
                continue
            for item in result.items:
                store.upsert_item(item)
                stats["items"] += 1
            logging.info("source %s: %d items", result.source_id, len(result.items))
    finally:
        store.close()
    return stats


def _period(now: dt.datetime | None = None) -> tuple[dt.datetime, dt.datetime]:
    end = now or dt.datetime.now(dt.timezone.utc)
    # Keep a long enough editorial memory to resurface strong papers after
    # their first week; source adapters still use shorter windows for fresh
    # API queries.
    start = end - dt.timedelta(days=540)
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


def build(config_path: str | Path, topic_path: str | Path, db_path: str | Path, output_dir: str | Path, *, as_of: dt.datetime | None = None) -> dict:
    topics = load_json(topic_path).get("topics", {})
    source_config = {source["id"]: source for source in load_json(config_path).get("sources", [])}
    start, end = _period(as_of)
    store = Store(db_path)
    try:
        rows = store.all_items(start.isoformat())
        logging.info("build: loaded %d stored items", len(rows))
        candidates = []
        reused_scores = 0
        new_scores = 0
        for index, item in enumerate(rows, 1):
            matches, excluded = classify(item, topics)
            if excluded or not matches:
                continue
            title = (item.get("title") or "Без названия").replace("\n", " ").strip()
            score = store.get_score(item["id"], "deepseek")
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if score:
                reused_scores += 1
            else:
                new_scores += 1
                logging.info("build: scoring new item %d/%d — %s", index, len(rows), title[:100])
                fallback = combine_score(item, None, topics)
                if api_key and fallback["total"] >= 45:
                    try:
                        model_score = deepseek_score(item, api_key, os.getenv("DEEPSEEK_MODEL", "deepseek-flash"))
                        score = combine_score(item, model_score, topics)
                    except FetchError as exc:
                        logging.warning("DeepSeek fallback for %s: %s", item["id"], exc)
                        score = fallback
                else:
                    score = fallback
                store.save_score(item["id"], "deepseek", score)
            item["score"] = score
            candidates.append(item)

        candidates.sort(key=lambda item: float(item["score"].get("total", 0)), reverse=True)
        selected = _select(candidates)
        logging.info(
            "build: %d candidates, %d selected, reused scores: %d, new scores: %d",
            len(candidates),
            len(selected),
            reused_scores,
            new_scores,
        )
        final_items = []
        for rank, item in enumerate(selected, 1):
            if len(item.get("full_text", "")) < 300 and item.get("score", {}).get("total", 0) >= 65:
                full = _fetch_full_text(item)
                if full and full != item.get("full_text", ""):
                    store.update_full_text(item["id"], full)
                    item["full_text"] = full
            final_score = item["score"]
            final_items.append({
                "id": item["id"],
                "rank": rank,
                "section": _section(item, final_score),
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
        issue_id = end.strftime("%G-W%V")
        issue = {
            "issue_id": issue_id,
            "generated_at": now_iso(),
            "timezone": "Asia/Yekaterinburg",
            "period_start": start.date().isoformat(),
            "period_end": end.date().isoformat(),
            "items": final_items,
            "run_stats": {"candidates": len(candidates), "selected": len(final_items), "target": 15},
        }
        store.save_issue(issue_id, start.isoformat(), end.isoformat(), issue)
        write_issue(output_dir, issue)
        return issue
    finally:
        store.close()


def _select(candidates: list[dict]) -> list[dict]:
    selected: list[dict] = []
    seen_clusters: set[str] = set()
    counts = {"research": 0, "engineering": 0, "news": 0}
    quotas = {"research": 5, "engineering": 5, "news": 5}
    for item in candidates:
        score = item.get("score", {})
        if float(score.get("total", 0)) < 65 or float(score.get("relevance", 0)) < 3:
            continue
        section = _section(item, score)
        cluster = _cluster(item)
        if cluster in seen_clusters or counts[section] >= quotas[section]:
            continue
        selected.append(item)
        seen_clusters.add(cluster)
        counts[section] += 1
        if len(selected) >= 15:
            break
    return selected


def _section(item: dict, score: dict) -> str:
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
    logging.info("scheduler started; timezone=%s", "Asia/Yekaterinburg")
    last_collect = None
    last_build = None
    while True:
        now = dt.datetime.now(dt.timezone.utc)
        local = now.astimezone(dt.timezone(dt.timedelta(hours=5)))
        collect_key = local.strftime("%Y-%m-%d-%H")
        if local.hour in {1, 7, 13, 19} and collect_key != last_collect:
            collect(args.config, args.db)
            last_collect = collect_key
        build_key = local.strftime("%G-W%V")
        if local.weekday() == 5 and local.hour == 9 and build_key != last_build:
            build(args.config, args.topics, args.db, args.output)
            last_build = build_key
        time.sleep(30)


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="The Agent Times information pipeline")
    parser.add_argument("command", choices=["collect", "build", "run-once", "scheduler"])
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--topics", default=str(DEFAULT_TOPICS))
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--log-level", default="INFO")
    return parser


def main() -> None:
    args = make_parser().parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "collect":
        print(json.dumps(collect(args.config, args.db), ensure_ascii=False, indent=2))
    elif args.command == "build":
        print(json.dumps(build(args.config, args.topics, args.db, args.output), ensure_ascii=False, indent=2))
    elif args.command == "run-once":
        print(json.dumps(collect(args.config, args.db), ensure_ascii=False, indent=2))
        print(json.dumps(build(args.config, args.topics, args.db, args.output), ensure_ascii=False, indent=2))
    else:
        scheduler(args)


if __name__ == "__main__":
    main()
