"""Small dependency-free HTTP helpers.

The collector intentionally uses the Python standard library so the first
iteration can be tested without installing anything in the user's workspace.
"""

from __future__ import annotations

import json
import ipaddress
import http.client
import socket
import ssl
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, urljoin, urldefrag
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


def fetch_public(url: str, *, max_bytes: int = 8 * 1024 * 1024) -> Response:
    """Bounded image/page fetch; pin connections to checked public DNS answers.

    Redirects are followed manually so every destination is checked before
    connecting. No ambient proxy or credentials are sent to image hosts.
    """
    for attempt in range(2):
        current = urldefrag(url)[0]
        try:
            for hop in range(6):
                _validate_public_url(current)
                parsed = urlparse(current)
                if parsed.username is not None or parsed.password is not None:
                    raise FetchError("credentials in image URL are not supported")
                port = parsed.port or (443 if parsed.scheme == "https" else 80)
                answers = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
                addresses = [ipaddress.ip_address(row[4][0]) for row in answers]
                if not addresses or any(not address.is_global or address.is_reserved or address.is_multicast for address in addresses):
                    raise FetchError(f"non-public DNS address blocked: {parsed.hostname}")
                family, kind, proto, _, address = answers[0]
                connection = http.client.HTTPConnection(parsed.hostname, port, timeout=10)
                try:
                    sock = socket.socket(family, kind, proto)
                    connection.sock = sock
                    sock.settimeout(10)
                    sock.connect(address)
                    if parsed.scheme == "https":
                        connection.sock = ssl.create_default_context().wrap_socket(sock, server_hostname=parsed.hostname)
                    target = parsed.path or "/"
                    if parsed.query:
                        target += "?" + parsed.query
                    connection.request("GET", target, headers={
                        "User-Agent": "TheAgentTimesCollector/0.1",
                        "Accept": "image/png,image/jpeg,image/webp,text/html;q=0.5,*/*;q=0.1",
                        "Accept-Encoding": "identity",
                    })
                    response = connection.getresponse()
                    if response.status in {301, 302, 303, 307, 308}:
                        location = response.getheader("Location")
                        if not location or hop == 5:
                            raise FetchError("invalid or excessive image redirect")
                        current = urldefrag(urljoin(current, location))[0]
                        continue
                    if response.status == 429 or response.status >= 500:
                        raise OSError(f"HTTP {response.status}")
                    if response.status != 200:
                        raise FetchError(f"HTTP {response.status} for {current}")
                    length = response.getheader("Content-Length")
                    if length and int(length) > max_bytes:
                        raise FetchError("image/page response too large")
                    body = response.read(max_bytes + 1)
                    if len(body) > max_bytes:
                        raise FetchError("image/page response too large")
                    return Response(current, response.status, dict((k.lower(), v) for k, v in response.getheaders()), body)
                finally:
                    connection.close()
        except (OSError, http.client.HTTPException) as exc:
            if attempt:
                raise FetchError(f"image/page network error: {exc}") from exc
        except ValueError as exc:
            raise FetchError(f"invalid image/page URL or response: {exc}") from exc
    raise FetchError("image/page fetch failed")
