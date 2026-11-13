from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from pipeline.images import MAX_BYTES, html_images, image_info, obtain_image
from pipeline.net import FetchError, Response, fetch_public
from pipeline.parsers import parse_feed, parse_telegram
from pipeline import parsers
from pipeline.storage import Store

ROOT = Path(__file__).resolve().parents[1]
PHOTO = (ROOT / 'ai_newspaper_demo_full/assets/research_chart.jpg').read_bytes()
PAGE = 'https://example.org/story'
IMAGE = dict(url='https://cdn.example.org/a.jpg', page_url=PAGE, caption='График', credit='Автор')
RSS = '''<rss xmlns:media="http://search.yahoo.com/mrss/" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>
<title>Статья</title><link>https://example.org/story</link>
<media:group><media:content url="/photo.jpg" medium="image"/><media:description>Подпись</media:description><media:credit>Автор</media:credit></media:group>
<media:content url="/movie.mp4" medium="video"/>
<enclosure url="/attached.png" type="image/png"/>
<content:encoded><![CDATA[<figure><img src="/inline.jpg" alt="alt"><figcaption>Схема работы</figcaption></figure>]]></content:encoded>
</item></channel></rss>'''


class DiscoveryTests(unittest.TestCase):
    @unittest.skipIf(parsers.feedparser is None, 'feedparser is not installed locally')
    def test_installed_feedparser_preserves_media_caption(self):
        values = parse_feed(RSS, 'test')[0]['metadata']['image_candidates']
        self.assertEqual(values[0]['caption'], 'Подпись')
        self.assertEqual(values[0]['credit'], 'Автор')
        self.assertEqual(len(values), 3)

    def test_stdlib_rss_media_enclosure_and_full_content(self):
        with patch('pipeline.parsers.feedparser', None):
            values = parse_feed(RSS, 'test')[0]['metadata']['image_candidates']
        self.assertEqual([v['url'] for v in values], [
            'https://example.org/photo.jpg', 'https://example.org/attached.png', 'https://example.org/inline.jpg'])
        self.assertEqual((values[0]['caption'], values[0]['credit']), ('Подпись', 'Автор'))
        self.assertEqual(values[-1]['caption'], 'Схема работы')

    def test_feedparser_branch_and_atom_alternate_url(self):
        entry = dict(title='Статья', link=PAGE, media_content=[dict(url='/photo.jpg', medium='image')],
                     media_thumbnail=[dict(url='/photo.jpg')], media_credit=[dict(content='Автор')],
                     links=[dict(rel='enclosure', href='/attached.png', type='image/png')],
                     content=[dict(value='<img src="/inline.jpg" alt="Схема">')])
        parser = SimpleNamespace(parse=lambda body: SimpleNamespace(entries=[entry]))
        with patch('pipeline.parsers.feedparser', parser):
            values = parse_feed('malformed XML accepted by feedparser', 'test')[0]['metadata']['image_candidates']
        self.assertEqual(len(values), 3)
        self.assertEqual(values[0]['credit'], 'Автор')
        self.assertEqual(values[-1]['caption'], 'Схема')
        atom = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Статья</title>
        <link rel="enclosure" href="https://cdn.example.org/photo.png" type="image/png"/>
        <link rel="alternate" href="https://example.org/story"/><content type="html">&lt;img src="relative.jpg"/&gt;</content></entry></feed>'''
        with patch('pipeline.parsers.feedparser', None):
            item = parse_feed(atom, 'test')[0]
        self.assertEqual(item['canonical_url'], PAGE)
        self.assertEqual(item['metadata']['image_candidates'][-1]['url'], 'https://example.org/relative.jpg')

    def test_atom_xhtml_content(self):
        atom = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Статья</title>
        <link href="https://example.org/story"/><content type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">
        <figure><img src="/photo.png"/><figcaption>Схема</figcaption></figure></div></content></entry></feed>'''
        with patch('pipeline.parsers.feedparser', None):
            image = parse_feed(atom, 'test')[0]['metadata']['image_candidates'][0]
        self.assertEqual(image['url'], 'https://example.org/photo.png')
        self.assertEqual(image['caption'], 'Схема')

    def test_telegram_only_message_photos(self):
        body = '''<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="news/12">
        <a class="tgme_widget_message_user_photo" style="background-image:url('https://cdn.example.org/avatar.jpg')"></a>
        <a class="tgme_widget_message_video_player" style="background-image:url('https://cdn.example.org/video.jpg')"></a>
        <a class="tgme_widget_message_photo_wrap" style="background-image:url('https://cdn.example.org/photo.jpg')"></a>
        <div class="tgme_widget_message_text">Текст статьи</div></div></div>'''
        images = parse_telegram(body, 'news', 'https://t.me/s/news')[0]['metadata']['image_candidates']
        self.assertEqual([i['url'] for i in images], ['https://cdn.example.org/photo.jpg'])
        self.assertEqual(images[0]['page_url'], 'https://t.me/news/12')

    def test_cover_priority_relative_urls_and_no_inline_fallback(self):
        html = '''<meta name="twitter:image" content="/twitter.png"><meta property="og:image" content="//cdn.example.org/og.jpg">
        <meta property="og:image:alt" content="Диаграмма"><img src="/avatar.jpg">'''
        values = html_images(html, PAGE, covers=True)
        self.assertEqual([v['url'] for v in values], ['https://cdn.example.org/og.jpg', 'https://example.org/twitter.png'])
        self.assertEqual(values[0]['caption'], 'Диаграмма')

    def test_malformed_image_url_does_not_reject_the_article(self):
        values = html_images('<img src="http://[bad"><img src="data:image/png;base64,abc"><img src="/valid.png">', PAGE)
        self.assertEqual([v['url'] for v in values], ['https://example.org/valid.png'])

    def test_candidates_round_trip_through_existing_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'items.db')
            self.addCleanup(store.close)
            store.upsert_item(dict(source_id='test', source_type='rss', external_id='a', title='a',
                                   metadata=dict(image_candidates=[IMAGE])))
            item = store.all_items('2000-01-01')[0]
            self.assertEqual(item['metadata']['image_candidates'], [IMAGE])


class DownloadTests(unittest.TestCase):
    def test_download_is_portable_cached_and_atomic(self):
        with tempfile.TemporaryDirectory() as folder, patch('pipeline.images.fetch_public', return_value=Response(IMAGE['url'], 200, {}, PHOTO)) as fetch:
            item = dict(metadata=dict(image_candidates=[IMAGE]))
            first = obtain_image(item, folder)
            second = obtain_image(item, folder)
            self.assertEqual(first, second)
            fetch.assert_called_once_with(IMAGE['url'])
            self.assertFalse(Path(first['path']).is_absolute())
            self.assertEqual((Path(folder) / first['path']).read_bytes(), PHOTO)
            self.assertEqual(len(list((Path(folder) / 'assets').iterdir())), 1)
            self.assertGreaterEqual(first['width'], 200)

    def test_bad_candidate_then_cover_then_next_candidate(self):
        native = dict(IMAGE, url='https://cdn.example.org/bad.jpg')
        covers = b'<meta property="og:image" content="/broken.png"><meta name="twitter:image" content="/good.jpg">'
        responses = [FetchError('404'), Response(PAGE, 200, {'content-type': 'text/html'}, covers),
                     Response(PAGE + '/broken', 200, {}, b'not an image'), Response(PAGE, 200, {}, PHOTO)]
        with tempfile.TemporaryDirectory() as folder, patch('pipeline.images.fetch_public', side_effect=responses) as fetch:
            with self.assertLogs('pipeline.images', level='WARNING'):
                image = obtain_image(dict(canonical_url=PAGE, metadata=dict(image_candidates=[native])), folder)
            self.assertEqual(image['url'], 'https://example.org/good.jpg')
            self.assertEqual(fetch.call_count, 4)

    def test_huggingface_page_and_image_failure_are_optional(self):
        with tempfile.TemporaryDirectory() as folder, patch('pipeline.images.fetch_public', side_effect=FetchError('unavailable')) as fetch:
            with self.assertLogs('pipeline.images', level='WARNING'):
                result = obtain_image(dict(canonical_url='https://arxiv.org/abs/123',
                                           outbound_urls=['https://huggingface.co/papers/123', 'https://arxiv.org/pdf/123']), folder)
            self.assertIsNone(result)
            self.assertEqual(fetch.call_count, 2)
            self.assertFalse((Path(folder) / 'assets').exists())

    def test_image_formats_and_dimension_limits(self):
        self.assertEqual(image_info(PHOTO)[0], 'jpg')
        png = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>II', 400, 300) + bytes(9)
        self.assertEqual(image_info(png), ('png', 400, 300))
        webp = b'RIFF' + bytes(4) + b'WEBPVP8X' + bytes(8) + (399).to_bytes(3, 'little') + (299).to_bytes(3, 'little')
        self.assertEqual(image_info(webp), ('webp', 400, 300))
        for data in (b'GIF89a', b'not image', PHOTO[:10], PHOTO + bytes(MAX_BYTES),
                     png[:16] + struct.pack('>II', 199, 300) + png[24:],
                     png[:16] + struct.pack('>II', 10000, 10000) + png[24:]):
            with self.assertRaises(ValueError):
                image_info(data)


class PublicFetchTests(unittest.TestCase):
    def setUp(self):
        self.dns = self.enterContext(patch('pipeline.net.socket.getaddrinfo', return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 80))]))
        self.sock = self.enterContext(patch('pipeline.net.socket.socket')).return_value
        self.connection = self.enterContext(patch('pipeline.net.http.client.HTTPConnection')).return_value
        self.connection.getresponse.return_value = self.response()

    @staticmethod
    def response(status=200, headers=None, body=b'body'):
        result = MagicMock(status=status)
        headers = headers or {}
        result.getheader.side_effect = headers.get
        result.getheaders.return_value = list(headers.items())
        result.read.return_value = body
        return result

    def test_dns_pinning_and_timeout(self):
        result = fetch_public('http://example.org/photo')
        self.assertEqual(result.body, b'body')
        self.sock.connect.assert_called_once_with(('93.184.216.34', 80))
        self.sock.settimeout.assert_called_once_with(10)

    def test_https_keeps_certificate_verification_and_sni(self):
        with patch('pipeline.net.ssl.create_default_context') as context:
            fetch_public('https://example.org/photo')
        context.return_value.wrap_socket.assert_called_once_with(self.sock, server_hostname='example.org')

    def test_redirect_limit(self):
        self.connection.getresponse.return_value = self.response(302, {'Location': '/again'})
        with self.assertRaises(FetchError):
            fetch_public('http://example.org/photo')
        self.assertEqual(self.connection.request.call_count, 6)

    def test_private_dns_and_redirect_blocked_before_second_request(self):
        self.connection.getresponse.return_value = self.response(302, {'Location': 'http://127.0.0.1/private'})
        with self.assertRaises(FetchError):
            fetch_public('http://example.org/photo')
        self.assertEqual(self.connection.request.call_count, 1)
        for address in ('127.0.0.1', '10.0.0.1', '169.254.169.254', '::1', '224.0.0.1', 'ff02::1'):
            self.dns.return_value = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (address, 80))]
            with self.assertRaises(FetchError):
                fetch_public('http://example.org/photo')

    def test_redirect_to_private_hostname_and_mixed_dns(self):
        public = self.dns.return_value[0]
        private = (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('192.168.1.2', 80))
        self.dns.side_effect = [[public], [private]]
        self.connection.getresponse.return_value = self.response(302, {'Location': 'http://private.example.org/photo'})
        with self.assertRaises(FetchError):
            fetch_public('http://example.org/photo')
        self.assertEqual(self.connection.request.call_count, 1)
        self.dns.side_effect = None
        self.dns.return_value = [public, private]
        with self.assertRaises(FetchError):
            fetch_public('http://example.org/photo')

    def test_public_redirect_checked_and_retry_is_bounded(self):
        self.connection.getresponse.side_effect = [self.response(302, {'Location': '/next'}), self.response()]
        fetch_public('http://example.org/photo')
        self.assertEqual(self.dns.call_count, 2)
        self.connection.request.assert_called_with('GET', '/next', headers=unittest.mock.ANY)
        self.connection.getresponse.side_effect = TimeoutError('timeout')
        self.connection.request.reset_mock()
        with self.assertRaises(FetchError):
            fetch_public('http://example.org/photo')
        self.assertEqual(self.connection.request.call_count, 2)

    def test_declared_and_streamed_size_and_http_errors(self):
        for response in (self.response(headers={'Content-Length': '9'}), self.response(body=b'123456789'), self.response(404)):
            self.connection.getresponse.return_value = response
            with self.assertRaises(FetchError):
                fetch_public('http://example.org/photo', max_bytes=8)
        for url in ('file:///etc/passwd', 'http://localhost/p', 'http://user:password@example.org/p'):
            with self.assertRaises(FetchError):
                fetch_public(url)


if __name__ == '__main__':
    unittest.main()
