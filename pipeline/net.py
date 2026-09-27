"""Small dependency-free HTTP helpers.

The collector intentionally uses the Python standard library so the first
iteration can be tested without installing anything in the user's workspace.
"""

from __future__ import annotations

import json
import ipaddress
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class FetchError(RuntimeError):
    """An upstream source could not be read."""


@dataclass
class Response:
    url: str
    status: int
    headers: dict[str, str]
    body: bytes


def fetch(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 25,
    retries: int = 3,
    backoff: float = 1.0,
    max_bytes: int = 8 * 1024 * 1024,
) -> Response:
    _validate_public_url(url)
    request_headers = {
        "User-Agent": "TheAgentTimesCollector/0.1 (+https://example.invalid/newsletter)",
        "Accept": "*/*",
    }
    if headers:
        request_headers.update(headers)

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            request = Request(url, headers=request_headers)
            with urlopen(request, timeout=timeout) as response:
                final_url = response.geturl()
                _validate_public_url(final_url)
                declared_length = response.headers.get("Content-Length")
                if declared_length and int(declared_length) > max_bytes:
                    raise FetchError(f"response too large for {url}")
                chunks: list[bytes] = []
                total = 0
                while True:
                    chunk = response.read(min(64 * 1024, max_bytes - total + 1))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                    if total > max_bytes:
                        raise FetchError(f"response too large for {url}")
                return Response(
                    url=final_url,
                    status=getattr(response, "status", 200),
                    headers={k.lower(): v for k, v in response.headers.items()},
                    body=b"".join(chunks),
                )
        except HTTPError as exc:
            last_error = exc
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt >= retries:
                raise FetchError(f"HTTP {exc.code} for {url}") from exc
            retry_after = exc.headers.get("Retry-After")
            try:
                delay = float(retry_after) if retry_after else backoff * (2**attempt)
            except ValueError:
                delay = backoff * (2**attempt)
            time.sleep(min(delay, 30.0))
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt >= retries:
                raise FetchError(f"network error for {url}: {exc}") from exc
            time.sleep(min(backoff * (2**attempt), 30.0))
    raise FetchError(f"could not fetch {url}: {last_error}")


def _validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise FetchError(f"unsupported URL: {url}")
    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
        raise FetchError(f"private hostname blocked: {hostname}")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return
    if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
        raise FetchError(f"private address blocked: {hostname}")


def fetch_text(url: str, **kwargs) -> str:
    response = fetch(url, **kwargs)
    charset = "utf-8"
    content_type = response.headers.get("content-type", "")
    if "charset=" in content_type:
        charset = content_type.split("charset=", 1)[1].split(";", 1)[0].strip()
    try:
        return response.body.decode(charset, errors="replace")
    except LookupError:
        return response.body.decode("utf-8", errors="replace")


def fetch_bytes(url: str, **kwargs) -> bytes:
    return fetch(url, **kwargs).body


def fetch_json(url: str, **kwargs):
    body = fetch(url, headers={"Accept": "application/json", **kwargs.pop("headers", {})}, **kwargs).body
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FetchError(f"invalid JSON from {url}") from exc
