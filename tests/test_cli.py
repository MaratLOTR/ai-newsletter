import datetime as dt
import json
import sys
from unittest.mock import Mock, call

import pytest

from pipeline import main as cli
from pipeline import render
from pipeline.net import FetchError


@pytest.fixture
def invoke(monkeypatch):
    monkeypatch.setattr(cli, "load_env", Mock())

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["newsletter", *args])
        cli.main()

    return run


@pytest.mark.parametrize("explicit", [True, False], ids=["issue-option", "latest-issue"])
def test_render_reads_saved_issue_and_reports_generated_file(invoke, monkeypatch, tmp_path, capsys, explicit):
    monkeypatch.setattr(render.shutil, "which", lambda _name: None)
    issue = {"issue_id": "cli-demo", "items": [], "period_end": "2026-12-01"}
    output = tmp_path / "issues"
    output.mkdir()
    saved = output / ("custom.json" if explicit else "latest.json")
    saved.write_text(json.dumps(issue), encoding="utf-8")
    args = ["--issue", str(saved)] if explicit else []

    invoke("render", "--output", str(output), *args)

    typst = output / "cli-demo.typ"
    assert json.loads(capsys.readouterr().out) == {"typst": str(typst), "pdf": None}
    assert 'paper: "a4"' in typst.read_text(encoding="utf-8")


@pytest.mark.parametrize("option, value, error", [
    ("--days", "0", "--days must be between"),
    ("--max-fetched", "0", "--max-fetched must be positive"),
    ("--min-score", "101", "--min-score must be between"),
    ("--issue", "missing-issue.json", "Ошибка сборки PDF"),
])
def test_render_exits_with_an_actionable_error(invoke, tmp_path, capsys, option, value, error):
    with pytest.raises(SystemExit) as exc:
        invoke("render", "--output", str(tmp_path), option, value)

    assert exc.value.code == 2
    assert error in capsys.readouterr().err


def test_check_config_accepts_bundled_sources_and_topics(invoke, capsys):
    invoke("check-config")

    assert "Конфигурация проверена" in capsys.readouterr().out


@pytest.mark.parametrize("source, diagnostic", [
    ({"id": "", "type": "rss"}, "id должен"),
    ({"id": "x", "type": "unknown"}, "неизвестный тип"),
    ({"id": "x", "type": "rss", "url": "https://example.org:fake"}, "полным адресом"),
    ({"id": "x", "type": "arxiv"}, "search_query"),
    ({"id": "x", "type": "openalex", "queries": [""]}, "queries"),
    ({"id": "x", "type": "huggingface", "limit": True}, "limit"),
    ({"id": "x", "type": "huggingface", "topics": "agents"}, "topics"),
    ({"id": "x", "type": "huggingface", "enabled": "true"}, "enabled"),
    ({"id": "x", "type": "huggingface", "name": " "}, "name"),
    ({"id": "x", "type": "huggingface", "section": None}, "section"),
    ({"id": "x", "type": "huggingface", "trust_weight": 1.5}, "trust_weight"),
])
def test_check_config_identifies_invalid_source_fields(invoke, tmp_path, capsys, source, diagnostic):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({"sources": [source]}), encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        invoke("check-config", "--sources", str(path))

    assert exc.value.code == 2
    assert diagnostic in capsys.readouterr().err


def test_load_env_preserves_existing_values_and_handles_quotes(tmp_path, monkeypatch):
    config = tmp_path / "example.env"
    config.write_text(
        '# Settings\n\nexport TEST_NEWSLETTER_TOKEN="quoted # value"\n'
        'TEST_NEWSLETTER_TITLE=paper # comment\nTEST_NEWSLETTER_KEEP=file\n'
        'not a setting\nnot-valid=value\n', encoding="utf-8",
    )
    monkeypatch.delenv("TEST_NEWSLETTER_TOKEN", raising=False)
    monkeypatch.delenv("TEST_NEWSLETTER_TITLE", raising=False)
    monkeypatch.setenv("TEST_NEWSLETTER_KEEP", "process")
    monkeypatch.delenv("not-valid", raising=False)

    cli.load_env(config)
    cli.load_env(tmp_path / "missing.env")

    assert cli.os.environ["TEST_NEWSLETTER_TOKEN"] == "quoted # value"
    assert cli.os.environ["TEST_NEWSLETTER_TITLE"] == "paper"
    assert cli.os.environ["TEST_NEWSLETTER_KEEP"] == "process"
    assert "not-valid" not in cli.os.environ


def test_run_once_passes_only_collected_items_to_build(invoke, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    collect = Mock(return_value={"items": 2, "item_ids": [14, 17]})
    build = Mock(return_value={"issue_id": "test-issue"})
    monkeypatch.setattr(cli, "collect", collect)
    monkeypatch.setattr(cli, "build", build)

    invoke("run-once", "--output", str(tmp_path), "--max-fetched", "5", "--max-items", "2")

    assert collect.call_args.kwargs["max_fetched"] == 5
    assert build.call_args.kwargs["max_items"] == 2
    assert build.call_args.kwargs["item_ids"] == [14, 17]
    output = capsys.readouterr().out
    collection, end = json.JSONDecoder().raw_decode(output)
    assert collection == {"items": 2, "item_ids": [14, 17]}
    assert json.loads(output[end:]) == {"issue_id": "test-issue"}


def test_run_once_does_not_replace_the_issue_when_collection_is_empty(invoke, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setattr(cli, "collect", Mock(return_value={"items": 0}))
    build = Mock()
    monkeypatch.setattr(cli, "build", build)

    with pytest.raises(RuntimeError, match="предыдущий выпуск сохранён"):
        invoke("run-once")

    build.assert_not_called()


def test_fetch_full_text_uses_canonical_article_when_arxiv_html_is_unavailable(monkeypatch):
    url = "https://example.org/paper"
    full_text = "Полный текст исследования. " * 20
    fetch = Mock(side_effect=[FetchError("HTML mirror unavailable"), f"<article>{full_text}</article>"])
    monkeypatch.setattr(cli, "fetch_text", fetch)

    assert cli._fetch_full_text({
        "canonical_url": url, "text": "Краткая аннотация.", "metadata": {"arxiv_id": "2612.00001"},
    }) == full_text.strip()
    assert [call.args[0] for call in fetch.call_args_list] == ["https://ar5iv.labs.arxiv.org/html/2612.00001", url]


@pytest.mark.parametrize("source_type, url", [("telegram", "https://example.org/post"), ("rss", "")])
def test_fetch_full_text_keeps_available_copy_without_a_fetchable_page(monkeypatch, source_type, url):
    fetch = Mock()
    monkeypatch.setattr(cli, "fetch_text", fetch)

    assert cli._fetch_full_text({"source_type": source_type, "canonical_url": url, "text": "Короткий текст."}) == "Короткий текст."
    fetch.assert_not_called()


def test_scheduler_retries_empty_collection_and_builds_the_daily_issue_once(invoke, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    clock = Mock(wraps=dt.datetime)
    # 01:00 and 09:00 in the publication's time zone.
    midnight_collection = dt.datetime(2026, 12, 4, 20, tzinfo=dt.timezone.utc)
    morning_build = dt.datetime(2026, 12, 5, 4, tzinfo=dt.timezone.utc)
    clock.now.side_effect = [midnight_collection, midnight_collection, morning_build, morning_build, morning_build]
    monkeypatch.setattr(cli.dt, "datetime", clock)
    sleep = Mock(side_effect=[None, None, None, None, KeyboardInterrupt])
    monkeypatch.setattr(cli.time, "sleep", sleep)
    store = Mock()
    store.has_issue.return_value = False
    monkeypatch.setattr(cli, "Store", Mock(return_value=store))
    collect = Mock(side_effect=[{"items": 1}, {"items": 0}, {"items": 1, "item_ids": [9]}])
    build = Mock()
    monkeypatch.setattr(cli, "collect", collect)
    monkeypatch.setattr(cli, "build", build)

    with pytest.raises(KeyboardInterrupt):
        invoke("scheduler", "--days", "1")

    assert collect.call_count == 3
    assert store.has_issue.call_args_list == [call("2026-12-05"), call("2026-12-05")]
    assert store.close.call_count == 2
    build.assert_called_once()
    assert build.call_args.kwargs["item_ids"] == [9]
    assert sleep.call_args_list == [call(30), call(30), call(60), call(30), call(30)]
