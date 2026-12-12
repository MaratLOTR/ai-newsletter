import datetime as dt
import json
from io import BytesIO
from unittest.mock import Mock

import pytest

from pipeline import ranking
from pipeline.net import FetchError


@pytest.fixture
def editorial_copy():
    return {
        "relevance": 4, "novelty": 2, "practical_value": 4,
        "evidence_quality": 3, "durable_value": 3,
        "headline_ru": "Оценка агентов", "summary_ru": "Авторы сравнили ответы на одних и тех же задачах.",
    }


def model_response(content, *, finish_reason="stop"):
    payload = {"choices": [{"message": {"content": content}, "finish_reason": finish_reason}]}
    return BytesIO(json.dumps(payload).encode("utf-8"))


def test_deepseek_score_retries_empty_response_and_accepts_fenced_json(monkeypatch, editorial_copy):
    endpoint = "https://example.org/chat/completions"
    monkeypatch.setenv("DEEPSEEK_BASE_URL", endpoint)
    open_url = Mock(side_effect=[model_response(None), model_response(f"```json\n{json.dumps(editorial_copy)}\n```")])
    monkeypatch.setattr(ranking.urllib.request, "urlopen", open_url)
    item = {
        "title": "Agent evaluation", "text": "Short excerpt", "full_text": "Full article",
        "metadata": {"section": "research"}, "section_settings": {"label": "Research"},
        "outbound_urls": [f"https://example.org/evidence/{i}" for i in range(12)],
    }

    assert ranking.deepseek_score(item, "test-key", model="test-model") == editorial_copy
    assert open_url.call_count == 2
    request, = open_url.call_args.args
    assert request.full_url == endpoint
    assert request.method == "POST"
    assert request.get_header("Authorization") == "Bearer test-key"
    payload = json.loads(request.data)
    assert payload["model"] == "test-model"
    article = json.loads(payload["messages"][1]["content"])["item"]
    assert article["section_label"] == "Research"
    assert article["text"] == item["full_text"]
    assert article["links"] == item["outbound_urls"][:10]


@pytest.mark.parametrize("override, finish, error", [
    ({}, "length", "truncated at max_tokens"),
    ({"relevance": True}, "stop", "score fields must be numbers"),
    ({"relevance": 3, "summary_ru": " "}, "stop", "misses editorial text"),
    ({"deck_ru": 7}, "stop", "editorial fields must be text"),
    ({"limitations_ru": [7]}, "stop", "limitations must be a list of text"),
])
def test_deepseek_score_rejects_unusable_editorial_output(monkeypatch, editorial_copy, override, finish, error):
    content = json.dumps({**editorial_copy, **override})
    open_url = Mock(side_effect=[model_response(content, finish_reason=finish) for _ in range(2)])
    monkeypatch.setattr(ranking.urllib.request, "urlopen", open_url)

    with pytest.raises(FetchError, match=error):
        ranking.deepseek_score({"title": "Test article"}, "test-key")

    assert open_url.call_count == 2


def test_deepseek_score_requires_the_complete_score(monkeypatch):
    content = json.dumps({"relevance": 4})
    open_url = Mock(side_effect=[model_response(content), model_response(content)])
    monkeypatch.setattr(ranking.urllib.request, "urlopen", open_url)

    with pytest.raises(FetchError, match="misses score fields"):
        ranking.deepseek_score({"text": "A short excerpt"}, "test-key")


@pytest.mark.parametrize("published_at, expected", [
    ("2026-12-05", 1.0), ("2026-11-18T12:00:00Z", 0.85), ("2026-01-01", 0.65),
    ("2024-01-01", 0.0), ("invalid", 0.65),
])
def test_freshness_uses_dates_with_or_without_a_timezone(published_at, expected):
    now = dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc)
    assert ranking.freshness_score({"published_at": published_at}, now) == expected


@pytest.mark.parametrize("source_type, metrics, expected", [
    ("telegram", {"views": 50_000, "reactions": 500}, 0.5),
    ("huggingface", {"upvotes": 250}, 1.0),
    ("openalex", {"cited_by_count": 25}, 0.5),
])
def test_signal_score_uses_the_metric_for_the_source(source_type, metrics, expected):
    assert ranking.signal_score({"source_type": source_type, "metrics": metrics}) == expected
