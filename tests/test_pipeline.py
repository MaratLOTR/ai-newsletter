from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from pipeline.parsers import parse_feed, parse_telegram
from pipeline.ranking import combine_score, classify
from pipeline.render import _balanced_columns, _clean_article_text, _editorial_plan, _excerpt, _measured_plan, _story_markup, to_typst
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

    def test_publication_config_changes_the_typst_brand_and_validates_color(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "publication.json"
            publication = {"name": 'Газета "Смена"', "subtitle": "ДАЙДЖЕСТ КОМАНДЫ", "accent_color": "#165E54"}
            with patch("pipeline.settings.DEFAULT_PUBLICATION", config):
                config.write_text(json.dumps(publication), encoding="utf-8")
                rendered = to_typst({"issue_id": "demo"})
                self.assertIn(r'#let publication-name = "Газета \"Смена\""', rendered)
                self.assertIn('#let publication-subtitle = "ДАЙДЖЕСТ КОМАНДЫ"', rendered)
                self.assertIn('#let accent = rgb("#165E54")', rendered)
                self.assertIn('#set document(title: publication-name, author: publication-name)', rendered)
                config.write_text(json.dumps({**publication, "accent_color": "green"}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "accent_color"):
                    to_typst({"issue_id": "demo"})

    def test_editorial_plan_preserves_stories_without_filler(self):
        for remaining_items in (0, 1, 4, 7, 10, 14):
            items = [{"id": str(index)} for index in range(remaining_items)]
            pages = _editorial_plan(items)
            page_count = 1 + len(pages)
            self.assertLessEqual(page_count, 12)
            self.assertEqual([item for page in pages for item in page["items"]], items)
            self.assertTrue(all(1 <= len(page["items"]) <= 4 for page in pages))
        self.assertEqual(_editorial_plan([]), [])

    def test_short_stories_share_pages_without_isolated_single_story(self):
        items = [{"id": str(index), "summary_ru": "Короткая заметка. " * 20} for index in range(4)]
        self.assertEqual([len(page["items"]) for page in _editorial_plan(items)], [4])
        long = [{"summary_ru": "Подробный материал. " * 100} for _ in range(2)]
        self.assertEqual([len(page["items"]) for page in _editorial_plan(long + items)], [2, 4])

    def test_column_balancing_preserves_sentence_order(self):
        copy = "Первое короткое предложение. Второе предложение заметно длиннее первого. Третье предложение. Последняя фраза."
        columns = _balanced_columns(copy, 3)
        self.assertEqual(" ".join(columns), copy)
        self.assertEqual(len(columns), 3)
        self.assertTrue(all(columns))
        self.assertEqual(_balanced_columns("Одна фраза.", 3), ["Одна фраза."])
        self.assertEqual(_balanced_columns("", 3), [])

    def test_excerpt_stops_at_sentence_boundary(self):
        self.assertEqual(_excerpt("Короткая фраза. Следующее предложение длиннее.", 25), "Короткая фраза.")

    def test_newspaper_flow_balances_a_long_sentence_without_losing_text(self):
        copy = "Короткое начало. " + "очень длинное предложение " * 50 + "завершается здесь."
        columns = _balanced_columns(copy, 3, sentence_boundaries=False)
        self.assertEqual(" ".join(columns), copy)
        self.assertLess(max(map(len, columns)) - min(map(len, columns)), 50)

    def test_newspaper_prefers_russian_copy_to_raw_paper(self):
        issue = {"items": [{
            "headline_ru": "Заголовок", "summary_ru": "Русская аннотация.",
            "full_text": "Raw English paper that must not replace the summary.",
        }]}
        rendered = to_typst(issue)
        self.assertIn("Русская аннотация.", rendered)
        self.assertNotIn("Raw English paper", rendered)
        self.assertNotIn("SCORE", rendered)

    def test_layout_budget_preserves_the_entire_joke(self):
        copy = "Шутка продолжается. " * 28 + "Здесь находится последняя смешная фраза."
        self.assertLessEqual(len(copy), 650)
        story = _story_markup({"section": "humor", "headline_ru": "Анекдот дня", "summary_ru": copy}, body_limit=550, copy_scale=0.8)
        self.assertIn("Здесь находится последняя смешная фраза.", story)

    @unittest.skipUnless(shutil.which("typst"), "Typst is required for layout integration checks")
    def test_newspaper_compiles_without_extra_pages_for_long_copy(self):
        for count, short in ((0, False), (1, False), (4, True), (5, True), (8, False), (15, False)):
            with self.subTest(stories=count, short=short), tempfile.TemporaryDirectory() as temp:
                items = [{
                    "id": str(index),
                    "section": ("research", "engineering", "news")[index % 3],
                    "headline_ru": 'Архитектура "AI-агентов" и #инструментов: воспроизводимость длительных вычислений, управление контекстом и проверка результатов на практике',
                    "deck_ru": "Подробный разбор архитектуры, проверки результатов и управления контекстом. " * 4,
                    "summary_ru": "Агент использует инструменты и проверяет результаты перед завершением задачи. Система сохраняет контекст и позволяет воспроизвести эксперимент. " * (6 if short else 30),
                    "why_it_matters_ru": "Подход помогает воспроизводить результаты и сравнивать системы. Инженеры могут проверить поведение агента на одинаковых задачах. " * 8,
                    "limitations_ru": ["Результаты требуют проверки в других условиях и на независимом наборе задач. " * 3],
                    "source_name": 'Источник с "кавычками" и #символом',
                    "source_url": "https://example.org/paper",
                } for index in range(count)]
                issue = {"issue_id": "2026-W39", "period_end": "2026-09-27", "items": items}
                path = Path(temp)
                source = path / "issue.typ"
                plan = _measured_plan(issue, shutil.which("typst"))
                self.assertEqual([item for page in plan for item in page["items"]], items[1:])
                self.assertTrue(all(page["height_mm"] <= 273 for page in plan))
                source.write_text(to_typst(issue, page_plan=plan), encoding="utf-8")
                result = subprocess.run(
                    [shutil.which("typst"), "compile", str(source), str(path / "page-{p}.svg")],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                pages = list(path.glob("page-*.svg"))
                self.assertEqual(len(pages), 1 + len(plan))
                for page in pages:
                    dimensions = ET.parse(page).getroot().attrib
                    self.assertAlmostEqual(float(dimensions["width"].removesuffix("pt")), 595.276, delta=0.1)
                    self.assertAlmostEqual(float(dimensions["height"].removesuffix("pt")), 841.89, delta=0.1)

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
