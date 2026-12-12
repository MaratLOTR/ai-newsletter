import datetime as dt
from urllib.parse import parse_qs, urlparse
from unittest.mock import Mock

import pytest

from pipeline import sources
from pipeline.net import FetchError


def test_arxiv_adapter_parses_entries_and_applies_collection_budget(monkeypatch):
    atom = """
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>arXiv results</title>
      <entry>
        <id>http://arxiv.org/abs/2612.00001v2</id>
        <title>Agent\n  reliability</title>
        <summary>Results\n  from a benchmark.</summary>
        <published>2026-12-01T10:00:00Z</published>
        <author><name>Test Author</name><affiliation>Example University</affiliation></author>
        <category term="cs.AI" />
      </entry>
    </feed>
    """
    fetch = Mock(return_value=atom)
    monkeypatch.setattr(sources, "fetch_text", fetch)

    result = sources.collect_source({
        "id": "papers", "type": "arxiv", "search_query": "cat:cs.AI",
        "max_results": 100, "topics": ["research", "cs.AI"], "section": "research",
    }, limit=2)

    assert result.error is None
    paper, = result.items
    query = parse_qs(urlparse(fetch.call_args.args[0]).query)
    assert query["search_query"] == ["cat:cs.AI"]
    assert query["max_results"] == ["2"]
    assert paper["canonical_url"] == "https://arxiv.org/abs/2612.00001v2"
    assert paper["title"] == "Agent reliability"
    assert paper["text"] == "Results from a benchmark."
    assert paper["authors"] == ["Test Author"]
    assert paper["tags"] == ["cs.AI", "research"]
    assert paper["metadata"]["section"] == "research"
    assert paper["metadata"]["publication_status"] == "preprint"


def test_openalex_deduplicates_results_and_keeps_the_richer_abstract(monkeypatch):
    doi = "https://doi.org/10.0000/example"
    first = {"doi": doi, "title": "Agent reliability", "publication_date": "2026-12-02"}
    richer = {
        **first,
        "abstract_inverted_index": {"results": [2], "reproduce": [1], "We": [0]},
        "authorships": [{"author": {"display_name": "Test Author"}}, {}],
        "primary_topic": {"display_name": "Agents"},
        "cited_by_count": 12,
    }
    second = {"id": "https://openalex.org/W2", "title": "Other paper", "publication_date": "2026-12-01"}
    fetch = Mock(side_effect=[{"results": [first]}, {"results": [richer, second]}])
    monkeypatch.setattr(sources, "fetch_json", fetch)
    monkeypatch.setenv("OPENALEX_API_KEY", "test-token")

    result = sources.collect_source(
        {"id": "papers", "type": "openalex", "queries": ["agents", "evaluation"], "topics": ["research"]},
        now=dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc),
        limit=2,
    )

    assert result.error is None
    assert [item["external_id"] for item in result.items] == ["10.0000/example", second["id"]]
    paper = result.items[0]
    assert paper["text"] == "We reproduce results"
    assert paper["authors"] == ["Test Author"]
    assert paper["tags"] == ["Agents", "research"]
    assert paper["metrics"] == {"cited_by_count": 12}
    assert paper["outbound_urls"] == [doi]
    assert result.items[1]["outbound_urls"] == []
    requests = [parse_qs(urlparse(call.args[0]).query) for call in fetch.call_args_list]
    assert [request["per-page"] for request in requests] == [["2"], ["1"]]
    assert all(call.kwargs["headers"] == {"Authorization": "Bearer test-token"} for call in fetch.call_args_list)


def test_huggingface_accepts_wrapped_results_and_ignores_entries_without_ids():
    payload = {"papers": [{"paper": {"title": "Missing ID"}}, {
        "id": "2612.00002", "publishedAt": "2026-12-02",
        "paper": {"ai_summary": "Summary", "authors": ["unstructured", {"name": "Test Author"}], "upvotes": 15},
    }]}

    paper, = sources.parse_huggingface(payload, {"id": "hf", "type": "huggingface"})

    assert paper["title"] == "2612.00002"
    assert paper["text"] == "Summary"
    assert paper["authors"] == ["Test Author"]
    assert paper["metrics"] == {"upvotes": 15}


@pytest.mark.parametrize("failure", [FetchError("feed unavailable"), OSError("network unavailable")])
def test_collect_source_returns_adapter_errors_without_aborting_collection(monkeypatch, failure):
    monkeypatch.setattr(sources, "fetch_text", Mock(side_effect=failure))

    result = sources.collect_source({"id": "feed", "type": "rss", "url": "https://example.org/feed"})

    assert result == sources.SourceResult("feed", "rss", [], str(failure))
