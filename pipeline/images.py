"""Source images: discovery, bounded downloads and portable local assets."""
from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path
import re
import struct
import tempfile
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urldefrag

from .net import FetchError, fetch_public

LOGGER = logging.getLogger(__name__)
MAX_BYTES = 8 * 1024 * 1024


def candidate(url, page_url, caption="", credit=""):
    if not isinstance(url, str) or not url.strip():
        return None
    try:
        url = urldefrag(urljoin(page_url, url.strip()))[0]
        parsed = urlparse(url)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    return dict(url=url, page_url=page_url, caption=caption.strip()[:400] if isinstance(caption, str) else '',
                credit=credit.strip()[:200] if isinstance(credit, str) else '')


def unique_candidates(values):
    seen, result = set(), []
    for value in values:
        if value and value['url'] not in seen:
            result.append(value)
            seen.add(value['url'])
    return result


class ImageHTMLParser(HTMLParser):
    def __init__(self, page_url):
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.images = []
        self.meta = {}
        self.figure_start = None
        self.in_caption = False
        self.caption = []

    def handle_starttag(self, tag, attrs):
        tag = tag.rsplit(':', 1)[-1]
        a = dict(attrs)
        if tag == 'figure':
            self.figure_start = len(self.images)
        if tag == 'figcaption':
            self.in_caption = True
            self.caption = []
        if tag == 'img':
            value = candidate(a.get('data-src') or a.get('src'), self.page_url,
                              a.get('alt') or a.get('title', ''))
            if value and (a.get('data-src') or a.get('src')):
                self.images.append(value)
        if tag == 'meta':
            key = (a.get('property') or a.get('name') or '').lower()
            if a.get('content'):
                self.meta.setdefault(key, a['content'])

    def handle_endtag(self, tag):
        tag = tag.rsplit(':', 1)[-1]
        if tag == 'figcaption':
            self.in_caption = False
            if self.figure_start is not None:
                for image in self.images[self.figure_start:]:
                    image['caption'] = ' '.join(self.caption)[:400]
        if tag == 'figure':
            self.figure_start = None

    def handle_data(self, text):
        if self.in_caption and text.strip():
            self.caption.append(text.strip())


def html_images(body, page_url, *, covers=False):
    parser = ImageHTMLParser(page_url)
    parser.feed(body)
    if not covers:
        return unique_candidates(parser.images)
    return unique_candidates([
        candidate(parser.meta[key], page_url,
                  parser.meta.get('og:image:alt' if key.startswith('og:') else 'twitter:image:alt', ''))
        for key in ('og:image', 'og:image:url', 'twitter:image', 'twitter:image:src')
        if key in parser.meta
    ])


def image_info(body):
    """Read raster dimensions without an imaging dependency; Typst decodes later."""
    extension = None
    width = height = 0
    if body.startswith(b'\x89PNG\r\n\x1a\n') and len(body) >= 33 and body[12:16] == b'IHDR':
        width, height = struct.unpack('>II', body[16:24])
        extension = 'png'
    elif body.startswith(b'\xff\xd8'):
        pos = 2
        while pos + 4 <= len(body):
            if body[pos] != 255:
                break
            while pos < len(body) and body[pos] == 255:
                pos += 1
            if pos >= len(body):
                break
            marker = body[pos]
            pos += 1
            if marker in (0xD9, 0xDA):
                break
            if marker == 0x01 or 0xD0 <= marker <= 0xD7:
                continue
            if pos + 2 > len(body):
                break
            length = int.from_bytes(body[pos:pos + 2], 'big')
            if length < 2 or pos + length > len(body):
                break
            if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF} and length >= 8:
                height, width = struct.unpack('>HH', body[pos + 3:pos + 7])
                extension = 'jpg'
                break
            pos += length
    elif len(body) >= 30 and body[:4] == b'RIFF' and body[8:12] == b'WEBP':
        kind = body[12:16]
        if kind == b'VP8X':
            width = 1 + int.from_bytes(body[24:27], 'little')
            height = 1 + int.from_bytes(body[27:30], 'little')
        elif kind == b'VP8 ' and body[23:26] == b'\x9d\x01\x2a':
            width, height = (n & 0x3FFF for n in struct.unpack('<HH', body[26:30]))
        elif kind == b'VP8L' and body[20] == 0x2F:
            bits = int.from_bytes(body[21:25], 'little')
            width, height = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        extension = 'webp'
    if not extension or min(width, height) < 200 or width * height > 40_000_000 or len(body) > MAX_BYTES:
        raise ValueError('unsupported, damaged, oversized or too small image')
    return extension, width, height


def _download(value, output_dir):
    assets = Path(output_dir) / 'assets'
    digest = hashlib.sha256(value['url'].encode()).hexdigest()
    for suffix in ('jpg', 'png', 'webp'):
        path = assets / f'{digest}.{suffix}'
        if path.is_file():
            try:
                with path.open('rb') as cached:
                    body = cached.read(MAX_BYTES + 1)
                ext, width, height = image_info(body)
                if ext == suffix:
                    return dict(value, path=f'assets/{path.name}', width=width, height=height)
            except (ValueError, OSError):
                pass
    response = fetch_public(value['url'])
    ext, width, height = image_info(response.body)
    assets.mkdir(parents=True, exist_ok=True)
    path = assets / f'{digest}.{ext}'
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=assets, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(response.body)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return dict(value, path=f'assets/{path.name}', width=width, height=height)


def obtain_image(item, output_dir):
    """Try native attachments before page covers; a failure never rejects a story."""
    tried = set()

    def try_candidates(values):
        for value in unique_candidates(values):
            if value['url'] in tried:
                continue
            tried.add(value['url'])
            try:
                return _download(value, output_dir)
            except (FetchError, ValueError, OSError) as error:
                LOGGER.warning('Image skipped %s: %s', value['url'], error)
        return None

    result = try_candidates(item.get('metadata', {}).get('image_candidates', []))
    if result:
        return result
    pages = [item.get('canonical_url', '')]
    pages += [url for url in item.get('outbound_urls', []) if url.startswith('https://huggingface.co/papers/')]
    for page in dict.fromkeys(pages):
        if not page or re.search(r'\.pdf(?:[?#]|$)', page, re.I):
            continue
        try:
            response = fetch_public(page, max_bytes=2 * 1024 * 1024)
            content_type = response.headers.get('content-type', '').lower()
            if content_type and 'html' not in content_type:
                continue
            charset = re.search(r'charset=["\']?([\w-]+)', content_type)
            try:
                html = response.body.decode(charset[1] if charset else 'utf-8', errors='replace')
            except LookupError:
                html = response.body.decode('utf-8', errors='replace')
            result = try_candidates(html_images(html, response.url, covers=True))
            if result:
                return result
        except (FetchError, ValueError, OSError) as error:
            LOGGER.warning('Image page skipped %s: %s', page, error)
    return None
