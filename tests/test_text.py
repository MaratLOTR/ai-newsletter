from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pipeline import text


def test_clean_html_keeps_visible_copy_and_unique_links():
    html = """
    <header> Новости &amp; статьи </header>
    <template><svg><text>Скрытая подпись</text></svg>Скрытый текст</template>
    <script>internal()</script><style>.hidden{}</style>
    <p> Читайте <a href="../paper">статью <b>здесь</b></a>
    и <a href="../paper">сохраните</a> её.</p>
    """

    assert text.clean_html(html, base_url="https://example.org/news/today") == (
        "Новости & статьи Читайте статью здесь и сохраните её.",
        ["https://example.org/paper"],
    )


def test_extract_main_text_keeps_links_from_the_original_page(monkeypatch):
    html = '<nav><a href="/references">Ссылки</a></nav><p>Текст статьи.</p>'
    extracted = "Основной текст публикации. " * 12
    extract = Mock(return_value=extracted)
    monkeypatch.setattr(text, "trafilatura", SimpleNamespace(extract=extract))

    assert text.extract_main_text(html, url="https://example.org/article") == (
        extracted.strip(), ["https://example.org/references"],
    )
    assert extract.call_args.kwargs["include_comments"] is False


@pytest.mark.parametrize("primary_result", ["Слишком короткий текст", RuntimeError("extractor failed")])
def test_extract_main_text_uses_secondary_parser_when_primary_is_unusable(monkeypatch, primary_result):
    extract = Mock(side_effect=[primary_result])
    monkeypatch.setattr(text, "trafilatura", SimpleNamespace(extract=extract))
    nav = Mock()
    links = [SimpleNamespace(attributes={"href": value}) for value in ("/z", "/a", "/z", "")]
    tree = Mock()
    tree.css.side_effect = [[nav], links]
    tree.body.text.return_value = " Статья   без  меню "
    monkeypatch.setattr(text, "SelectolaxHTMLParser", Mock(return_value=tree))

    assert text.extract_main_text("<article />", url="https://example.org/page") == (
        "Статья без меню", ["https://example.org/a", "https://example.org/z"],
    )
    nav.decompose.assert_called_once_with()


def test_extract_main_text_falls_back_to_stdlib_when_secondary_parser_fails(monkeypatch):
    monkeypatch.setattr(text, "trafilatura", None)
    monkeypatch.setattr(text, "SelectolaxHTMLParser", Mock(side_effect=RuntimeError("parser failed")))

    assert text.extract_main_text('<p><a href="/ref">Текст статьи</a></p>') == (
        "Текст статьи", ["/ref"],
    )


def test_title_fingerprint_and_truncation_are_stable():
    assert text.fingerprint("  Ёлка: новости! ") == text.fingerprint("елка новости")
    assert text.fingerprint("Ёлка: новости") != text.fingerprint("Ёлка в городе")
    assert text.truncate("Один два три", 9) == "Один два…"
