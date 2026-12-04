from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from pipeline.main import build, collect
from pipeline.net import FetchError
from pipeline.sources import SourceResult, collect_source
from pipeline.storage import Store


def article(name: str, source: str = "source") -> dict:
    return {
        "source_id": source, "source_type": "rss", "external_id": name,
        "canonical_url": f"https://example.org/{name}",
        "title": f"Agent tools: {name}", "text": "Описание агентной системы. " * 30,
        "full_text": "Описание агентной системы. " * 30,
        "published_at": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).isoformat(),
    }


class CollectionTests(unittest.TestCase):
    def setUp(self):
        images = patch("pipeline.main.obtain_image", return_value=None)
        self.images = images.start()
        self.addCleanup(images.stop)

    def test_total_budget_is_shared_across_all_eight_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text(json.dumps({"sources": [{"id": str(i), "type": "rss"} for i in range(8)]}))

            def fetch(source, *, limit):
                # Even an adapter ignoring its budget cannot overfill the batch.
                return SourceResult(source["id"], "rss", [article(f'{source["id"]}-{i}', source["id"]) for i in range(100)])

            with patch("pipeline.main.collect_source", side_effect=fetch) as fetch_mock:
                stats = collect(config, root / "items.sqlite3")
            self.assertEqual(stats["items"], 30)
            self.assertEqual(len(set(stats["item_ids"])), 30)
            self.assertEqual(stats["sources"], 8)
            self.assertEqual(stats["source_counts"]["0"], {"received": 100, "saved": 4})
            self.assertEqual(sum(counts["saved"] for counts in stats["source_counts"].values()), 30)
            self.assertEqual([call.kwargs["limit"] for call in fetch_mock.call_args_list], [4, 4, 4, 4, 4, 4, 3, 3])
            store = Store(root / "items.sqlite3")
            try:
                self.assertEqual(store.latest_collection_ids(), stats["item_ids"])
                self.assertEqual(len(store.all_items("2000-01-01")), 30)
            finally:
                store.close()

    def test_failed_sources_and_duplicates_do_not_consume_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text(json.dumps({"sources": [{"id": str(i), "type": "rss"} for i in range(8)]}))

            def fetch(source, *, limit):
                if source["id"] == "0":
                    return SourceResult("0", "rss", [], "source unavailable")
                items = [article("shared", source["id"])] * 3
                items += [article(f'{source["id"]}-{i}', source["id"]) for i in range(30)]
                return SourceResult(source["id"], "rss", items)

            with patch("pipeline.main.collect_source", side_effect=fetch), self.assertLogs(level="WARNING"):
                stats = collect(config, root / "items.sqlite3")
            self.assertEqual(stats["items"], 30)
            self.assertEqual(len(set(stats["item_ids"])), 30)
            self.assertEqual(len(stats["errors"]), 1)

    def test_build_uses_only_the_last_batch_and_empty_batch_does_not_reuse_old_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text('{"sources": [{"id": "source", "type": "rss"}]}')
            topics = root / "topics.json"
            topics.write_text('{"topics": {"agents": ["agent"]}}')
            db_path = root / "items.sqlite3"
            store = Store(db_path)
            score = {"total": 90, "relevance": 5, "category": "news", "headline_ru": "Заголовок", "summary_ru": "Русский текст."}
            old_id = store.upsert_item(article("old"))
            new_id = store.upsert_item(article("new"))
            store.save_score(old_id, "deepseek", score)
            store.save_score(new_id, "deepseek", score)
            store.save_collection({"item_ids": [new_id]})
            store.close()
            self.images.return_value = dict(path='assets/photo.jpg', url='https://example.org/photo.jpg',
                                            page_url='https://example.org/new', caption='', credit='', width=400, height=300)
            with patch.dict(os.environ, {}, clear=True), patch("pipeline.main.write_issue"), patch("pipeline.main.deepseek_score") as model:
                issue = build(config, topics, db_path, root / "issues")
                self.assertEqual([item["id"] for item in issue["items"]], [new_id])
                self.assertEqual(issue["run_stats"]["candidates"], 1)
                self.images.assert_called_once()
                self.assertEqual(self.images.call_args.args[0]['id'], new_id)
                self.assertEqual(issue['items'][0]['image'], self.images.return_value)
                model.assert_not_called()
                with patch("pipeline.main.collect_source", return_value=SourceResult("source", "rss", [])):
                    self.assertEqual(collect(config, db_path)["items"], 0)
                with self.assertRaisesRegex(RuntimeError, "последнего сбора"):
                    build(config, topics, db_path, root / "issues")

    def test_huggingface_requests_and_enforces_source_limit(self):
        payload = [{"paper": {"id": str(i), "title": "Title", "summary": "Text", "publishedAt": "2026-11-10"}} for i in range(10)]
        with patch("pipeline.sources.fetch_json", return_value=payload) as fetch:
            result = collect_source({"id": "hf", "type": "huggingface", "limit": 100}, limit=3)
        self.assertEqual(len(result.items), 3)
        self.assertEqual(parse_qs(urlparse(fetch.call_args.args[0]).query)["limit"], ["3"])

    def test_build_accepts_seven_stories_from_one_section_and_reports_shortage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text('{"sources": [{"id": "source", "type": "rss"}]}')
            topics = root / "topics.json"
            topics.write_text('{"topics": {"agents": ["agent"]}}')
            db_path = root / "items.sqlite3"
            store = Store(db_path)
            ids = []
            for index in range(7):
                ident = store.upsert_item(article(str(index)))
                ids.append(ident)
                store.save_score(ident, "deepseek", {
                    "total": 80 + index, "relevance": 5, "category": "research",
                    "headline_ru": f"Исследование {index}", "summary_ru": "Русский текст.",
                })
            store.save_collection({"item_ids": ids})
            store.close()
            with patch.dict(os.environ, {}, clear=True), patch("pipeline.main.write_issue"):
                issue = build(config, topics, db_path, root / "issues", max_items=7)
                self.assertEqual(len(issue["items"]), 7)
                self.assertEqual(issue["run_stats"]["shortage"], 0)
                self.assertTrue(all(item["section"] == "research" for item in issue["items"]))
                self.assertEqual([item["score"]["total"] for item in issue["items"]], list(range(86, 79, -1)))
                self.assertEqual([item["rank"] for item in issue["items"]], list(range(1, 8)))
                with self.assertLogs(level="WARNING") as logs:
                    issue = build(config, topics, db_path, root / "issues", max_items=9)
                self.assertEqual(issue["run_stats"]["shortage"], 2)
                self.assertIn("requested 9 stories, prepared 7", " ".join(logs.output))
                with self.assertLogs(level="WARNING"):
                    strict = build(config, topics, db_path, root / "issues", max_items=7, min_score=85)
                self.assertEqual(len(strict["items"]), 2)
                self.assertEqual(strict["run_stats"]["min_score"], 85)
                relaxed = build(config, topics, db_path, root / "issues", max_items=7, min_score=80)
                self.assertEqual(len(relaxed["items"]), 7)

    def test_build_replaces_failed_and_low_quality_candidates_until_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text('{"sources": [{"id": "source", "type": "rss"}]}')
            topics = root / "topics.json"
            topics.write_text('{"topics": {"agents": ["agent"]}}')
            db_path = root / "items.sqlite3"
            store = Store(db_path)
            ids = [store.upsert_item(article(str(index))) for index in range(9)]
            store.save_collection({"item_ids": ids})
            store.close()
            good = {
                "relevance": 5, "novelty": 5, "practical_value": 5,
                "evidence_quality": 5, "durable_value": 5, "category": "research",
                "headline_ru": "Исследование", "summary_ru": "Русский текст.",
            }
            bad = {**good, "relevance": 0, "novelty": 0, "practical_value": 0, "evidence_quality": 0, "durable_value": 0}
            with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test"}, clear=True), patch("pipeline.main.write_issue"), patch(
                "pipeline.main.deepseek_score", side_effect=[FetchError("temporary failure"), bad, *[good] * 7],
            ) as model, self.assertLogs(level="WARNING"):
                issue = build(config, topics, db_path, root / "issues", max_items=7)
            self.assertEqual(len(issue["items"]), 7)
            self.assertEqual(model.call_count, 9)
            self.assertEqual(issue["run_stats"]["editorial_calls"], 9)
            self.assertEqual(issue["run_stats"]["shortage"], 0)
            self.assertTrue(all(item["score"]["total"] >= 65 for item in issue["items"]))

    def test_openalex_budget_is_total_across_queries(self):
        with patch("pipeline.sources.fetch_json", return_value={}) as fetch, patch(
            "pipeline.sources.parse_openalex", return_value=[article(str(i)) for i in range(10)]
        ):
            result = collect_source({"id": "oa", "type": "openalex", "queries": ["a", "b", "c"]}, limit=3)
        self.assertEqual(len(result.items), 3)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(parse_qs(urlparse(fetch.call_args.args[0]).query)["per-page"], ["3"])

    def test_small_budget_stops_before_opening_more_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "sources.json"
            config.write_text(json.dumps({"sources": [{"id": str(i), "type": "rss"} for i in range(8)]}))
            with patch("pipeline.main.collect_source", side_effect=lambda source, **kw: SourceResult(source["id"], "rss", [article(source["id"])])) as fetch:
                stats = collect(config, root / "items.sqlite3", max_fetched=2)
            self.assertEqual(stats["items"], 2)
            self.assertEqual(fetch.call_count, 2)


if __name__ == "__main__":
    unittest.main()
