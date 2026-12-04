from __future__ import annotations

import argparse
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline.main import _parse_section_targets, build, check_config, collect
from pipeline.ranking import classify, combine_score, editorial_context, sports_team_excluded
from pipeline.render import _article_page, _editorial_plan, _section_label, to_markdown, to_typst
from pipeline.sources import SourceResult, collect_source
from pipeline.storage import Store
from test_collection import article


class SectionTests(unittest.TestCase):
    def setUp(self):
        images = patch("pipeline.main.obtain_image", return_value=None)
        self.images = images.start()
        self.addCleanup(images.stop)

    def test_only_mens_first_teams_pass_sports_filter(self):
        for section in ("salavat", "tottenham"):
            for title in ("Spurs Women sign a player", "Tottenham Women's team", "Тоттенхэм: женская команда", "Состав U-21", "Молодёжная команда выиграла", "Новости Агидели"):
                with self.subTest(section=section, title=title):
                    item = {"metadata": {"section": section}, "title": title}
                    self.assertTrue(classify(item)[1])
            men = {"metadata": {"section": section}, "title": "Основная команда выиграла", "full_text": "Navigation: Spurs Women U21"}
            self.assertFalse(classify(men)[1])
            self.assertTrue(sports_team_excluded(men, {"headline_ru": "Трансфер женской команды"}))
        self.assertFalse(sports_team_excluded({"metadata": {"section": "interesting"}, "title": "Женщины в науке"}))

    def test_inner_pages_have_different_compositions(self):
        item = {"section": "research", "headline_ru": "Исследование", "summary_ru": "Текст исследования. " * 90}
        self.assertIn("composition: stacked", _article_page([item, item], 2))
        self.assertIn("composition: sidebar-left", _article_page([item, item], 5))
        self.assertIn("composition: sidebar-right", _article_page([item, item, item], 2))
        self.assertIn("composition: lead-and-briefs", _article_page([item, item, item], 3))

    def test_genre_ranking_does_not_penalize_jokes_for_lack_of_evidence(self):
        values = {"relevance": 4, "novelty": 3, "practical_value": 3, "evidence_quality": 0, "durable_value": 0}
        joke = {"metadata": {"section": "humor"}, "text": "Шутка.", "title": "Юмор"}
        self.assertEqual(combine_score(joke, values)["total"], 70)
        sport = {"metadata": {"section": "salavat"}, "title": "Новость клуба"}
        news_values = {**values, "novelty": 4, "evidence_quality": 3}
        self.assertEqual(combine_score(sport, news_values)["total"], 72)
        self.assertEqual(combine_score(sport, {**news_values, "durable_value": 5})["total"], 72)
        self.assertLess(combine_score(joke, {**values, "relevance": 1})["relevance"], 3)

    def test_dedicated_sources_pass_without_technical_keywords(self):
        for section in ("salavat", "tottenham", "interesting", "humor"):
            item = {"title": "Travel agent", "text": "Новости клуба и природы", "metadata": {"section": section}}
            self.assertEqual(classify(item), ([section], False))
        self.assertTrue(classify({"title": "Travel agent"})[1])

    def test_rss_and_telegram_propagate_section_and_satire(self):
        for source_type in ("rss", "telegram"):
            source = {"id": "satire", "type": source_type, "url": "https://example.org/feed", "section": "humor", "satire": True, "topics": ["cartoons"]}
            parser = "parse_feed" if source_type == "rss" else "parse_telegram"
            with patch("pipeline.sources.fetch_text", return_value="body"), patch(
                "pipeline.sources." + parser, return_value=[{"metadata": {}, "tags": []}]
            ):
                item = collect_source(source).items[0]
            self.assertEqual(item["metadata"]["section"], "humor")
            self.assertTrue(item["metadata"]["satire"])
            self.assertEqual(item["tags"], ["cartoons"])

    def test_section_limits_override_and_shortage_without_substitution(self):
        groups = ("tech", "salavat", "tottenham", "interesting", "humor")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, topics, db = root / "sources.json", root / "topics.json", root / "items.sqlite3"
            config.write_text(json.dumps({"sources": [
                {"id": group, "type": "rss", **({"section": group} if group != "tech" else {})}
                for group in groups
            ]}))
            targets = {"tech": 2, "salavat": 1, "tottenham": 1, "interesting": 1, "humor": 1}
            topics.write_text(json.dumps({"topics": {"agents": ["agent"]}, "section_targets": targets}))
            store = Store(db)
            ids = []
            for group, title, headline in (
                ("tottenham", "Spurs Women sign a player", "Новость женской команды"),
                ("salavat", "Клуб объявил трансфер", "Женская команда объявила трансфер"),
            ):
                other_team = article(f"other-{group}", group)
                other_team["title"] = title
                ident = store.upsert_item(other_team)
                ids.append(ident)
                store.save_score(ident, "deepseek", {
                    "total": 100, "relevance": 5, "novelty": 5, "evidence_quality": 5,
                    "practical_value": 5, "durable_value": 5, "headline_ru": headline, "summary_ru": "Новость клуба.",
                })
            joke = "— Как дела? — Лучше, чем вчера: вчера я ещё не знал этой шутки!"
            for group in groups:
                for index in range(3):
                    item = article(f"{group}-{index}", group)
                    if group == "humor":
                        item["text"] = joke if index == 0 else "Слишком длинная шутка. " * 50
                    ident = store.upsert_item(item)
                    ids.append(ident)
                    store.save_score(ident, "deepseek", {
                        "total": 90, "relevance": 5, "category": "research", "headline_ru": "Заголовок",
                        "summary_ru": "Пересказ.", "why_it_matters_ru": "Неуместный вывод для шутки.",
                    })
            store.save_collection({"item_ids": ids})
            store.close()
            with patch.dict(os.environ, {}, clear=True), patch("pipeline.main.write_issue"):
                issue = build(config, topics, db, root, max_items=6)
                self.assertEqual(issue["run_stats"]["section_counts"], targets)
                self.assertFalse(any("женск" in item["headline_ru"].lower() or "Women" in item["title"] for item in issue["items"]))
                self.assertTrue(all(item["team_scope"] == "men_first_team" for item in issue["items"] if item["section"] in {"salavat", "tottenham"}))
                humor = next(item for item in issue["items"] if item["section"] == "humor")
                self.assertEqual(humor["summary_ru"], joke)
                self.assertEqual(humor["headline_ru"], "Анекдот дня")
                self.assertFalse(humor["why_it_matters_ru"])
                self.assertFalse(humor["deck_ru"])
                self.assertIn("ТОТТЕНХЭМ", to_typst(issue))
                self.assertIn("ХОККЕЙ / САЛАВАТ ЮЛАЕВ", to_typst(issue))
                with self.assertLogs(level="WARNING"):
                    short = build(config, topics, db, root, max_items=7, section_targets={"salavat": 4, "tech": 3})
                self.assertEqual(short["run_stats"]["shortage"], 1)
                self.assertEqual(short["run_stats"]["section_shortages"]["salavat"], 1)
                self.assertEqual(short["run_stats"]["section_counts"]["tech"], 3)
                unrestricted = build(config, topics, db, root, max_items=7, section_targets={})
                self.assertEqual(len(unrestricted["items"]), 7)
                self.assertFalse(unrestricted["run_stats"]["section_targets"])

    def test_satire_is_explicitly_labeled(self):
        self.assertEqual(_section_label({"section": "humor", "satire": True}), "ЮМОР / САТИРА")

    def test_short_joke_shares_a_page_and_last_four_stories_form_two_pairs(self):
        items = [{"id": str(index), "summary_ru": "Текст. " * length} for index, length in enumerate((200, 120, 25, 200, 200, 100, 100, 100, 200))]
        pages = _editorial_plan(items)
        self.assertEqual([len(page["items"]) for page in pages], [3, 2, 2, 2])
        self.assertEqual([item["id"] for page in pages for item in page["items"]], [item["id"] for item in items])

    def test_cli_limits_validate_names_counts_and_duplicates(self):
        self.assertEqual(_parse_section_targets("tech=8,astrophysics=2,history=0"), {"tech": 8, "astrophysics": 2, "history": 0})
        self.assertEqual(_parse_section_targets("none"), {})
        for value in ("bad id=1", "tech=-1", "tech=1.5", "tech=1,tech=2", "tech", ""):
            with self.assertRaises(argparse.ArgumentTypeError):
                _parse_section_targets(value)

    def test_check_config_detects_typos_duplicates_and_missing_sections(self):
        with tempfile.TemporaryDirectory() as temp:
            sources = Path(temp) / "sources.json"
            topics = Path(temp) / "topics.json"
            source = {"id": "news", "type": "rss", "url": "https://example.org/feed", "section": "city"}
            settings = {"sections": {"city": {"label": "ГОРОД"}}, "section_targets": {"city": 2}}
            cases = [
                ([{**source, "sectoin": "city"}], settings, "sectoin"),
                ([source, source], settings, "повторяющийся id"),
                ([source, {**source, "id": "other"}], settings, "один URL"),
                ([{**source, "section": "missing"}], settings, "неизвестную рубрику.*missing"),
                ([source], {**settings, "section_targets": {"missing": 2}}, "section_targets.*missing"),
                ([source], {**settings, "sections": {"city": {"lable": "ГОРОД"}}}, "sections.city.*lable"),
            ]
            for entries, rules, error in cases:
                with self.subTest(error=error):
                    sources.write_text(json.dumps({"sources": entries}), encoding="utf-8")
                    topics.write_text(json.dumps(rules), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, error):
                        check_config(sources, topics)
            sources.write_text(json.dumps({"sources": [source]}), encoding="utf-8")
            topics.write_text(json.dumps(settings), encoding="utf-8")
            check_config(sources, topics)

    def test_custom_configs_control_collection_selection_and_rendering(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, topics, db = root / "sources.json", root / "topics.json", root / "items.sqlite3"
            sources = [
                {"id": "science", "type": "rss", "name": "Научный журнал"},
                {"id": "archive", "type": "atom", "name": "Архив", "section": "history"},
                {"id": "removed", "type": "rss", "name": "Выключенная лента"},
            ]
            settings = {
                "topics": {"astronomy": ["ЭкзоПЛАНЕТ"]},
                "exclude": ["Гороскоп"],
                "sections": {
                    "astronomy": {"label": "АСТРОНОМИЯ", "short_label": "КОСМОС"},
                    "history": {"label": "ИСТОРИЯ", "exclude": ["реклама"]},
                },
                "section_targets": {"astronomy": 1, "history": 1},
            }
            config.write_text(json.dumps({"sources": sources}))
            topics.write_text(json.dumps(settings))

            def fetch(source, *, limit):
                titles = {
                    "science": ["Открыта экзопланета", "Гороскоп и экзопланета", "Agent tools"],
                    "archive": ["Найдены письма XIX века", "Реклама архива"],
                    "removed": ["Снимок экзопланеты"],
                }
                source_id = source["id"]
                items = [dict(article(f"{source_id}-{index}", source_id), title=title)
                         for index, title in enumerate(titles[source_id])]
                return SourceResult(source_id, source["type"], items)

            with patch("pipeline.main.collect_source", side_effect=fetch):
                self.assertEqual(collect(config, db)["items"], 6)
            sources[-1]["enabled"] = False
            config.write_text(json.dumps({"sources": sources}))
            score = {
                "relevance": 5, "novelty": 5, "practical_value": 5, "evidence_quality": 5,
                "durable_value": 5, "headline_ru": "Заголовок", "summary_ru": "Текст выпуска.",
            }
            with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test"}, clear=True), patch("pipeline.main.write_issue"), patch(
                "pipeline.main.deepseek_score", return_value=score,
            ) as model:
                with self.assertRaisesRegex(ValueError, "section_targets"):
                    build(config, topics, db, root, section_targets={"unknown": 1})
                issue = build(config, topics, db, root, max_items=2)
                self.assertEqual(issue["run_stats"]["candidates"], 2)
                self.assertEqual(issue["run_stats"]["source_counts"], {
                    "science": {"in_period": 3, "matched": 1, "selected": 1},
                    "archive": {"in_period": 2, "matched": 1, "selected": 1},
                })
                self.assertEqual(issue["run_stats"]["section_counts"], settings["section_targets"])
                self.assertEqual({item["source_name"] for item in issue["items"]}, {"Архив", "Научный журнал"})
                contexts = {context["section"]: context for context in (
                    editorial_context(call.args[0]) for call in model.call_args_list
                )}
                self.assertEqual(contexts["astronomy"]["topics"], settings["topics"])
                self.assertIn("АСТРОНОМИЯ", to_markdown(issue))
                model.reset_mock()
                settings["sections"]["astronomy"]["short_label"] = "ПЛАНЕТЫ"
                settings["sections"]["astronomy"]["label"] = "ЭКЗОПЛАНЕТЫ"
                topics.write_text(json.dumps(settings))
                updated = build(config, topics, db, root, max_items=2)
                model.assert_called_once()
            self.assertIn("КОСМОС", to_typst(issue))
            self.assertIn("ПЛАНЕТЫ", to_typst(updated))
            self.assertIn("ЭКЗОПЛАНЕТЫ", to_markdown(updated))


if __name__ == "__main__":
    unittest.main()
