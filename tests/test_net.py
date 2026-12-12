from io import BytesIO
from unittest.mock import Mock, call
from urllib.error import HTTPError, URLError

import pytest

from pipeline import net


URL = "https://example.org/feed"


class HTTPResponse(BytesIO):
    def __init__(self, data, *, headers=None, status=200, url=URL):
        super().__init__(data)
        self.headers = headers or {}
        self.status = status
        self.url = url

    def geturl(self):
        return self.url


def test_fetch_preserves_response_and_request_metadata(monkeypatch):
    body = b"x" * (64 * 1024 + 1)
    response = HTTPResponse(body, headers={"Content-Type": "text/plain"}, status=201, url=URL + "?final=1")
    open_url = Mock(return_value=response)
    monkeypatch.setattr(net, "urlopen", open_url)

    assert net.fetch(URL, headers={"Accept": "text/plain"}, timeout=7, max_bytes=len(body)) == net.Response(
        URL + "?final=1", 201, {"content-type": "text/plain"}, body,
    )
    request, = open_url.call_args.args
    assert request.full_url == URL
    assert request.get_header("Accept") == "text/plain"
    assert open_url.call_args.kwargs == {"timeout": 7}
    assert response.closed


@pytest.mark.parametrize("headers", [{"Content-Length": "6"}, {}], ids=["declared", "streamed"])
def test_fetch_limits_response_size_before_returning_content(monkeypatch, headers):
    response = HTTPResponse(b"123456", headers=headers)
    open_url = Mock(return_value=response)
    monkeypatch.setattr(net, "urlopen", open_url)

    with pytest.raises(net.FetchError, match="response too large"):
        net.fetch(URL, max_bytes=5)

    open_url.assert_called_once()
    assert response.closed


@pytest.mark.parametrize("retry_after, delay", [("3", 3.0), ("invalid", 0.5), ("100", 30.0), (None, 0.5)])
def test_fetch_retries_a_rate_limit_with_bounded_delay(monkeypatch, retry_after, delay):
    headers = {} if retry_after is None else {"Retry-After": retry_after}
    error = HTTPError(URL, 429, "rate limited", headers, None)
    open_url = Mock(side_effect=[error, HTTPResponse(b"ok")])
    sleep = Mock()
    monkeypatch.setattr(net, "urlopen", open_url)
    monkeypatch.setattr(net.time, "sleep", sleep)

    assert net.fetch(URL, retries=1, backoff=0.5).body == b"ok"
    assert open_url.call_count == 2
    sleep.assert_called_once_with(delay)


@pytest.mark.parametrize("status, attempts", [(404, 1), (503, 3)])
def test_fetch_reports_http_status_when_it_gives_up(monkeypatch, status, attempts):
    error = HTTPError(URL, status, "failed", {}, None)
    open_url = Mock(side_effect=error)
    sleep = Mock()
    monkeypatch.setattr(net, "urlopen", open_url)
    monkeypatch.setattr(net.time, "sleep", sleep)

    with pytest.raises(net.FetchError, match=f"HTTP {status}"):
        net.fetch(URL, retries=2)

    assert open_url.call_count == attempts
    assert sleep.call_count == attempts - 1


def test_fetch_retries_temporary_network_errors_until_budget_is_spent(monkeypatch):
    monkeypatch.setattr(net, "urlopen", Mock(side_effect=URLError("offline")))
    sleep = Mock()
    monkeypatch.setattr(net.time, "sleep", sleep)

    with pytest.raises(net.FetchError, match="network error.*offline"):
        net.fetch(URL, retries=2, backoff=0.5)

    assert sleep.call_args_list == [call(0.5), call(1.0)]


@pytest.mark.parametrize("charset, encoding", [("windows-1251", "cp1251"), ("invalid", "utf-8"), ("", "utf-8")])
def test_fetch_text_decodes_declared_charset_or_falls_back_to_utf8(monkeypatch, charset, encoding):
    message = "Новости"
    headers = {"content-type": f"text/plain; charset={charset}; foo=bar"} if charset else {}
    monkeypatch.setattr(net, "fetch", Mock(return_value=net.Response(URL, 200, headers, message.encode(encoding))))

    assert net.fetch_text(URL) == message


@pytest.mark.parametrize("data", [b"not json", b"\xff"])
def test_fetch_json_rejects_malformed_responses(monkeypatch, data):
    fetch = Mock(return_value=net.Response(URL, 200, {}, data))
    monkeypatch.setattr(net, "fetch", fetch)

    with pytest.raises(net.FetchError, match="invalid JSON"):
        net.fetch_json(URL, headers={"Authorization": "Bearer test"})

    fetch.assert_called_once_with(URL, headers={"Accept": "application/json", "Authorization": "Bearer test"})


def test_fetch_json_and_fetch_bytes_return_decoded_and_raw_content(monkeypatch):
    body = b'{"ready":true}'
    monkeypatch.setattr(net, "fetch", Mock(return_value=net.Response(URL, 200, {}, body)))

    assert net.fetch_bytes(URL) == body
    assert net.fetch_json(URL) == {"ready": True}
