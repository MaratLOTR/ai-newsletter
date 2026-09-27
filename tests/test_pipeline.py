from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.parsers import parse_feed, parse_telegram
from pipeline.ranking import combine_score, classify
from pipeline.render import _clean_article_text, _editorial_plan, to_typst
from pipeline.storage import Store
from pipeline.net import FetchError, _validate_public_url


TELEGRAM_HTML = """
<div class="tgme_widget_message_wrap" data-post="data_secrets/123">
  <div class="tgme_widget_message_text">Новая модель для tool use <a href="https://example.com/paper">статья</a></div>
  <a class="tgme_widget_message_date" href="https://t.me/data_secrets/123"><time datetime="2026-09-26T08:00:00+00:00"></time></a>
  <span class="tgme_widget_message_views">12.4K</span>
</div>
"""

RSS_XML = """
<rss><channel><item>
  <title>Как строить AI-агентов</title>
  <link>https://habr.com/ru/articles/1/</link>
  <description><![CDATA[<p>Практический разбор <b>agent</b> архитектуры.</p>]]></description>
  <pubDate>Sat, 26 Sep 2026 08:00:00 +0000</pubDate>
  <guid>habr-1</guid><category>Python</category>
</item></channel></rss>
"""


class PipelineTests(unittest.TestCase):
    def test_telegram_parser_extracts_metrics_and_links(self):
        items = parse_telegram(TELEGRAM_HTML, "data_secrets", "https://t.me/s/data_secrets")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["external_id"], "123")
        self.assertEqual(items[0]["metrics"]["views"], 12400)
        self.assertIn("https://example.com/paper", items[0]["outbound_urls"])

    def test_rss_parser(self):
        items = parse_feed(RSS_XML, "habr", "habr")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Как строить AI-агентов")
        self.assertIn("Практический разбор", items[0]["text"])
        self.assertEqual(items[0]["tags"], ["Python"])

    def test_topic_filter_and_scoring(self):
        item = {
            "title": "Reliable tool use for language model agents",
            "text": "A benchmark and production evaluation for autonomous agents.",
            "source_type": "arxiv",
            "metadata": {"trust_weight": 0.95},
            "metrics": {},
            "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        matches, excluded = classify(item)
        self.assertTrue(matches)
        self.assertFalse(excluded)
        score = combine_score(item)
        self.assertGreater(score["total"], 50)

    def test_store_upsert_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "data.sqlite3")
            item = {
                "source_id": "test",
                "source_type": "rss",
                "external_id": "1",
                "canonical_url": "https://example.com/1",
                "title": "Agent systems",
                "text": "Short abstract about agents.",
                "published_at": "2026-09-26T08:00:00+00:00",
                "metadata": {},
                "metrics": {},
            }
            first = store.upsert_item(item)
            second = store.upsert_item(item)
            self.assertEqual(first, second)
            self.assertEqual(len(store.items_since("2026-01-01T00:00:00+00:00")), 1)
            store.close()

    def test_network_guard_rejects_private_urls(self):
        with self.assertRaises(FetchError):
            _validate_public_url("http://127.0.0.1/admin")
        with self.assertRaises(FetchError):
            _validate_public_url("file:///etc/passwd")

    def test_newspaper_renderer_creates_a4_typst_layout(self):
        issue = {
            "issue_id": "2026-W39",
            "period_end": "2026-09-26",
            "items": [{
                "section": "research",
                "headline_ru": 'Заголовок с "кавычками" и #символом',
                "summary_ru": "Короткая аннотация материала.",
                "source_name": "Источник",
                "source_url": "https://example.org/article",
                "score": {"total": 86},
            }],
        }
        rendered = to_typst(issue)
        self.assertIn('paper: "a4"', rendered)
        self.assertIn("THE AGENT TIMES", rendered)
        self.assertIn('font: "PT Serif"', rendered)
        self.assertNotIn("#image(", rendered)
        self.assertIn("Заголовок с \\\"кавычками\\\" и #символом", rendered)

    def test_editorial_plan_stays_between_ten_and_twelve_pages(self):
        for remaining_items in (0, 4, 10, 14):
            items = [{"id": str(index)} for index in range(remaining_items)]
            page_count = 1 + len(_editorial_plan(items))
            self.assertGreaterEqual(page_count, 10)
            self.assertLessEqual(page_count, 12)

    def test_article_cleaner_removes_scraped_navigation_and_urls(self):
        item = {"source_url": "https://arxiv.org/abs/1234.5678"}
        raw = (
            "Title: Example paper Authors: A. Author Abstract:"
            " Agents can use tools [1](https://arxiv.org#bib.bib1)."
            " Submission history From: Author References & Citations Loading..."
        )
        cleaned = _clean_article_text(raw, item)
        self.assertIn("Agents can use tools", cleaned)
        self.assertNotIn("https://", cleaned)
        self.assertNotIn("Submission history", cleaned)
        self.assertNotIn("References & Citations", cleaned)


if __name__ == "__main__":
    unittest.main()
