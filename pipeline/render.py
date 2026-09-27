"""Render issue data as JSON, editorial Markdown, and a newspaper PDF."""

from __future__ import annotations

import json
import html
import logging
import re
import shutil
import subprocess
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - optional dependency
    Draft202012Validator = None


LOGGER = logging.getLogger(__name__)


ISSUE_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["issue_id", "generated_at", "timezone", "period_start", "period_end", "items", "run_stats"],
    "properties": {
        "issue_id": {"type": "string", "minLength": 1},
        "generated_at": {"type": "string", "minLength": 1},
        "timezone": {"const": "Asia/Yekaterinburg"},
        "period_start": {"type": "string"},
        "period_end": {"type": "string"},
        "items": {"type": "array", "maxItems": 15, "items": {"$ref": "#/$defs/item"}},
        "run_stats": {"type": "object"},
    },
    "$defs": {
        "item": {
            "type": "object",
            "required": ["id", "rank", "section", "source_name", "source_url", "score", "headline_ru", "summary_ru"],
            "properties": {
                "id": {"type": "string"},
                "rank": {"type": "integer", "minimum": 1, "maximum": 15},
                "section": {"enum": ["news", "engineering", "research"]},
                "source_name": {"type": "string"},
                "source_url": {"type": "string"},
                "score": {"type": "object", "required": ["total"]},
                "headline_ru": {"type": "string"},
                "summary_ru": {"type": "string"},
            },
        }
    },
}


def write_issue(output_dir: str | Path, issue: dict) -> tuple[Path, Path]:
    validate_issue(issue)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    issue_id = issue["issue_id"]
    json_path = output / f"{issue_id}.json"
    md_path = output / f"{issue_id}.md"
    json_path.write_text(json.dumps(issue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(to_markdown(issue), encoding="utf-8")
    (output / "latest.json").write_text(json_path.read_text(encoding="utf-8"), encoding="utf-8")
    (output / "latest.md").write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8")
    write_newspaper(output, issue)
    return json_path, md_path


def write_newspaper(output_dir: str | Path, issue: dict) -> tuple[Path, Path | None]:
    """Render an issue as a newspaper Typst source and, when available, PDF.

    The structured issue remains the source of truth.  The generated Typst is
    deliberately self-contained, so a build does not depend on the demo
    template's images or on a working directory chosen by the caller.
    """

    output = Path(output_dir)
    issue_id = issue["issue_id"]
    typst_path = output / f"{issue_id}.typ"
    typst_source = to_typst(issue)
    typst_path.write_text(typst_source, encoding="utf-8")
    (output / "latest.typ").write_text(typst_source, encoding="utf-8")

    typst = shutil.which("typst")
    if typst is None:
        LOGGER.warning("typst is not installed; wrote %s without compiling a PDF", typst_path)
        return typst_path, None

    pdf_dir = output.parent / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = pdf_dir / "the-agent-times.pdf"
    result = subprocess.run(
        [typst, "compile", str(typst_path), str(pdf_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"Typst не собрал газетный выпуск: {details}")
    return typst_path, pdf_path


def to_typst(issue: dict) -> str:
    """Build a self-contained newspaper layout from an issue dictionary."""

    items = issue.get("items", [])
    issue_date = issue.get("period_end", "")
    issue_id = issue.get("issue_id", "")
    topic_line = _topic_line(items)
    parts = [_typst_preamble()]
    parts.append(_masthead(issue_date, issue_id, topic_line))
    page_plan = _editorial_plan(items[1:])
    parts.append(_cover_page(items, 1 + len(page_plan)))
    for page_number, page in enumerate(page_plan, start=2):
        if page["kind"] == "quotes":
            parts.append(_quote_page(items, page_number, issue_date))
        else:
            parts.append(_article_page(page["items"], page_number, issue_date))
    return "\n\n".join(parts) + "\n"


def _distribute_pages(items: list[dict], page_count: int) -> list[list[dict]]:
    """Distribute materials across a fixed number of newspaper pages."""

    groups: list[list[dict]] = []
    base, extra = divmod(len(items), page_count)
    cursor = 0
    for index in range(page_count):
        size = base + (1 if index < extra else 0)
        groups.append(items[cursor : cursor + size])
        cursor += size
    return groups


def _editorial_plan(items: list[dict]) -> list[dict]:
    """Build a dense issue of 10 to 12 pages, including the cover."""

    if not items:
        return [{"kind": "quotes", "items": []} for _ in range(9)]

    article_page_count = min(11, max(8, len(items) - 2 if len(items) > 2 else 1))
    groups = _distribute_pages(items, min(len(items), article_page_count))
    pages = [{"kind": "articles", "items": group} for group in groups]
    while len(pages) < max(9, article_page_count):
        pages.append({"kind": "quotes", "items": []})
    return pages


def _best_compact_pair(items: list[dict]) -> int:
    if len(items) < 2:
        return -1
    lengths = [
        len(_clean_text(item.get("summary_ru") or item.get("text") or ""))
        + len(_clean_text(item.get("why_it_matters_ru") or ""))
        for item in items
    ]
    return min(range(len(items) - 1), key=lambda index: lengths[index] + lengths[index + 1])


def _cover_page(items: list[dict], page_count: int) -> str:
    if not items:
        return """#v(8mm)
#rule()
#v(4mm)
#align(center)[#text(size: 16pt, weight: "bold")[#text("Выпуск пока пуст")]]
#v(2mm)
#align(center)[#meta([Материалы, прошедшие редакционный порог, еще не найдены.], size: 8pt, fill: muted)]
"""
    side = items[1:2]
    briefs = items[2:4]
    side_markup = (
        _article(side[0], size=11.2, summary_limit=780, title_limit=105)
        if side
        else "#meta([Редакционный материал готовится к публикации.], size: 8pt)"
    )
    brief_grid = ""
    if briefs:
        brief_grid = f'''#v(3.2mm)
#rule()
#v(1.7mm)
#meta([КОРОТКО / ЧТО ЕЩЁ В НОМЕРЕ], size: 6.2pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: ({", ".join(["1fr"] * len(briefs))}),
  gutter: 3.2mm,
  {", ".join(f"[{_article(item, size=9.6, summary_limit=380, title_limit=105, include_why=False)}]" for item in briefs)}
)
'''
    return f'''#v(1mm)
#grid(
  columns: (2.15fr, 1fr),
  gutter: 0mm,
  [{_article(items[0], size=20.5, lead=True, summary_limit=1450, title_limit=180)}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[{side_markup}]],
)
{brief_grid}
#v(1.8mm)
#heavy-rule()
#v(1.1mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([ПОЛОС В ВЫПУСКЕ], weight: "bold") #v(0.8mm) {page_count}],
  [#meta([ОТОБРАНО МАТЕРИАЛОВ], weight: "bold") #v(0.8mm) {len(items)}],
  [#meta([ОСНОВНОЙ ФОКУС], weight: "bold") #v(0.8mm) #text({_typst_string(_section_label(items[0]))})],
)
'''


def _contents_page(items: list[dict], page_plan: list[dict], issue_date: str) -> str:
    entries: list[str] = []
    if items:
        entries.append(f'''#block(breakable: false)[
  #meta([ПОЛОСА 1 / #text({_typst_string(_section_label(items[0]))})], weight: "bold")
  #v(0.7mm)
  #text(size: 10.2pt, weight: "bold")[#text({_typst_string(_truncate_text(items[0].get("headline_ru") or items[0].get("title") or "Без заголовка", 105))})]
  #v(0.7mm)
  #meta([#text({_typst_string(items[0].get("source_name") or "Источник")}) #h(1fr) SCORE {_typst_string(items[0].get("score", {}).get("total", "—"))}/100], size: 5.6pt, fill: muted)
  #v(1.7mm)
  #rule()
  #v(2.2mm)
]''')
    for page_number, page in enumerate(page_plan, start=3):
        if page["kind"] == "quotes":
            entries.append(f'''#block(breakable: false)[
  #meta([ПОЛОСА {page_number} / #text("ЦИТАТЫ ВЫПУСКА")], weight: "bold")
  #v(0.7mm)
  #text(size: 10.2pt, weight: "bold")[#text("Цитаты и выводы выпуска")]
  #v(0.7mm)
  #meta([Редакционная подборка], size: 5.6pt, fill: muted)
  #v(1.7mm)
  #rule()
  #v(2.2mm)
]''')
            continue
        for item in page["items"]:
            title = _truncate_text(item.get("headline_ru") or item.get("title") or "Без заголовка", 105)
            entries.append(f'''#block(breakable: false)[
  #meta([ПОЛОСА {page_number} / #text({_typst_string(_section_label(item))})], weight: "bold")
  #v(0.7mm)
  #text(size: 10.2pt, weight: "bold")[#text({_typst_string(title)})]
  #v(0.7mm)
  #meta([#text({_typst_string(item.get("source_name") or "Источник")}) #h(1fr) SCORE {_typst_string(item.get("score", {}).get("total", "—"))}/100], size: 5.6pt, fill: muted)
  #v(1.7mm)
  #rule()
  #v(2.2mm)
]''')
    if not entries:
        entries.append("#meta([В этом выпуске пока нет материалов.], size: 8pt, fill: muted)")
    split_at = (len(entries) + 1) // 2
    left_entries = "".join(entries[:split_at])
    right_entries = "".join(entries[split_at:])
    return f'''#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text({_typst_string(_format_date(issue_date))})])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([СОДЕРЖАНИЕ / 12 ПОЛОС])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([СОДЕРЖАНИЕ / КАРТА ВЫПУСКА], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 22pt, weight: "bold", fill: ink)[#text("Двенадцать полос о системах, которые действуют")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 6mm,
  [
    {left_entries}
  ],
  [
    {right_entries}
  ],
)
'''


def _article_page(items: list[dict], page_number: int, issue_date: str) -> str:
    section = _section_label(items[0]) if items else "РЕДАКЦИОННАЯ ПОЛОСА"
    if len(items) == 1:
        item = items[0]
        source_text = _article_source_text(item)
        quote_block = _quote_markup(item, size=11.4, limit=420)
        if len(source_text) < 8000:
            limitations = " ".join(
                f"{index}. {_clean_text(value)}"
                for index, value in enumerate(item.get("limitations_ru") or [], start=1)
            ) or "Ограничения в исходном материале отдельно не перечислены."
            articles = f'''#block(width: 100%)[
  {_article_heading(item, size=16.0, title_limit=180)}
]
#v(3mm)
{quote_block}
#v(2.6mm)
#article-source({_typst_string(_clean_text(item.get("source_name") or "Источник"))}, {_typst_string(_clean_text(item.get("source_url") or "https://example.org"))})
#v(2.2mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 0mm,
  [#meta([ТЕКСТ МАТЕРИАЛА], size: 5.5pt, weight: "bold") #v(1.1mm) {_paragraph_markup(source_text, 5200)}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[
    #meta([РЕДАКЦИОННЫЙ КОНСПЕКТ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    {_paragraph_markup(item.get("summary_ru") or "", 2400)}
    #v(2mm)
    #rule()
    #v(1.2mm)
    #meta([ПОЧЕМУ ЭТО ВАЖНО], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    {_paragraph_markup(item.get("why_it_matters_ru") or "", 1500)}
  ]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[
    #meta([ОГРАНИЧЕНИЯ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    {_paragraph_markup(limitations, 2200)}
    #v(2mm)
    #rule()
    #v(1.2mm)
    #meta([ИСХОДНАЯ АННОТАЦИЯ], size: 5.5pt, weight: "bold")
    #v(1.1mm)
    {_paragraph_markup(item.get("text") or "", 1500)}
  ]],
)'''
        else:
            articles = f'''#block(width: 100%)[
  {_article_heading(item, size=16.0, title_limit=180)}
]
#v(3mm)
{quote_block}
#v(2.6mm)
#article-source({_typst_string(_clean_text(item.get("source_name") or "Источник"))}, {_typst_string(_clean_text(item.get("source_url") or "https://example.org"))})
#v(1.5mm)
#columns(3)[
  {_paragraph_markup(source_text, 5200)}
]'''
    elif items:
        left, right = items
        short_pair = max(len(_article_source_text(item)) for item in items) < 20000
        pair_limit = 5000 if short_pair else 3200
        followup = f'''#v(3mm)
#heavy-rule()
#v(1.3mm)
#meta([РЕДАКЦИОННЫЕ ВЫВОДЫ], size: 5.7pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#meta([#text({_typst_string(_truncate_text(left.get("headline_ru") or left.get("title") or "Материал", 76))})], size: 5.4pt, weight: "bold") #v(0.8mm) {_paragraph_markup(left.get("why_it_matters_ru") or "", 620)}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#meta([#text({_typst_string(_truncate_text(right.get("headline_ru") or right.get("title") or "Материал", 76))})], size: 5.4pt, weight: "bold") #v(0.8mm) {_paragraph_markup(right.get("why_it_matters_ru") or "", 620)}]],
)''' if short_pair else ""
        articles = f'''#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [{_article(left, size=10.4, summary_limit=pair_limit, title_limit=118)}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[{_article(right, size=10.4, summary_limit=pair_limit, title_limit=118)}]],
 )
{followup}'''
    else:
        articles = '''#v(8mm)
#align(center)[#text(size: 16pt, weight: "bold")[#text("Редакционная полоса")]]
#v(2mm)
#align(center)[#meta([На этой полосе нет отдельного материала. Выпуск сохраняет формат 10–12 страниц.], size: 8pt, fill: muted)]'''
    article_layout = articles
    return f'''#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text({_typst_string(_format_date(issue_date))})])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([#text({_typst_string(section)})])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА {page_number} / #text({_typst_string(section)})], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text({_typst_string(section)})]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
{article_layout}
'''


def _quote_page(items: list[dict], page_number: int, issue_date: str) -> str:
    quotes = []
    for item in items[:11]:
        quote = _article_quote(item, 240)
        title = _truncate_text(item.get("headline_ru") or item.get("title") or "Без заголовка", 85)
        quotes.append(f'''#block(breakable: false)[
  #meta([#text({_typst_string(_section_label(item))})], size: 5.4pt, weight: "bold")
  #v(0.8mm)
  #text(size: 9.8pt, weight: "bold")[#text({_typst_string(title)})]
  #v(1mm)
  #rule()
  #v(1mm)
  #text(size: 9.1pt, style: "italic", fill: ink)[#text({_typst_string(f"«{quote}»")})]
  #v(1mm)
  #rule()
  #v(0.8mm)
  #meta([#text({_typst_string(item.get("source_name") or "Источник")})], size: 5.3pt, fill: muted)
  #v(2.8mm)
]''')
    if not quotes:
        quotes.append("#meta([Выпуск без цитатной подборки.], size: 8pt, fill: muted)")
    columns = [quotes[index::3] for index in range(3)]
    conclusions = items[-2:]
    conclusion_band = ""
    if len(conclusions) == 2:
        conclusion_band = f'''#v(3mm)
#heavy-rule()
#v(1.3mm)
#meta([РЕДАКЦИОННЫЕ ВЫВОДЫ], size: 5.7pt, weight: "bold")
#v(1.2mm)
#grid(
  columns: (1fr, 1fr),
  gutter: 0mm,
  [#meta([#text({_typst_string(_truncate_text(conclusions[0].get("headline_ru") or conclusions[0].get("title") or "Материал", 88))})], size: 5.4pt, weight: "bold") #v(0.8mm) {_paragraph_markup(conclusions[0].get("why_it_matters_ru") or "", 720)}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[#meta([#text({_typst_string(_truncate_text(conclusions[1].get("headline_ru") or conclusions[1].get("title") or "Материал", 88))})], size: 5.4pt, weight: "bold") #v(0.8mm) {_paragraph_markup(conclusions[1].get("why_it_matters_ru") or "", 720)}]],
)'''
    return f'''#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text({_typst_string(_format_date(issue_date))})])],
  [#align(center)[#text(font: "PT Serif", size: 7.8pt, weight: "bold")[THE AGENT TIMES]]],
  [#align(right)[#meta([ЦИТАТЫ ВЫПУСКА])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА {page_number} / РЕДАКЦИОННАЯ ПОДБОРКА], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 23pt, weight: "bold", fill: ink)[#text("Цитаты выпуска")]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 3.2mm,
  [{"".join(columns[0])}],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[{"".join(columns[1])}]],
  [#block(stroke: (left: 0.32pt), inset: (left: 3.2mm))[{"".join(columns[2])}]],
)
{conclusion_band}
'''


def _typst_preamble() -> str:
    return """#set page(
  paper: "a4",
  margin: (x: 9.8mm, top: 8mm, bottom: 10.5mm),
  numbering: "1",
  number-align: right + bottom,
)
#set text(
  font: "PT Serif",
  lang: "ru",
  size: 8pt,
  kerning: true,
)
#set par(
  justify: true,
  leading: 0.52em,
  spacing: 0.58em,
)
#set columns(gutter: 3.2mm)

#let ink = luma(12)
#let muted = luma(48)
#let rule() = line(length: 100%, stroke: (paint: luma(42), thickness: 0.32pt))
#let heavy-rule() = line(length: 100%, stroke: (paint: ink, thickness: 0.82pt))
#let vrule() = rect(width: 0.35pt, height: 100%, fill: muted, stroke: none)
#let meta(body, size: 6.1pt, weight: "regular", fill: ink) = text(
  font: "PT Serif",
  size: size,
  weight: weight,
  tracking: 0.035em,
  fill: fill,
  body,
)
#let article-meta(label, score, size: 5.9pt) = meta(
  [#text(label) #h(1fr) #text(score)],
  size: size,
  weight: "bold",
)
#let article-source(name, url) = block(breakable: false)[
  #v(1.1mm)
  #meta([ИСТОЧНИК / #link(url)[#text(name)]], size: 5.45pt, fill: muted)
]
#let text-copy(value) = text(value)

#show link: set text(fill: muted)
"""


def _article_heading(item: dict, *, size: float, title_limit: int | None = None) -> str:
    title = _truncate_text(item.get("headline_ru") or item.get("title") or "Без заголовка", title_limit)
    deck = _truncate_text(item.get("deck_ru") or "", 420)
    label = _section_label(item)
    score = item.get("score", {}).get("total", "—")
    deck_block = (
        f'''#v(1mm)
#block(width: 100%)[
  #set par(justify: false)
  #text(size: 8.8pt, style: "italic", fill: luma(28))[#text({_typst_string(deck)})]
]'''
        if deck
        else ""
    )
    return f'''#article-meta({_typst_string(label)}, {_typst_string(f"SCORE {score}/100")})
#v(0.9mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.14em)
  #text(size: {size + 1.2}pt, weight: "bold", fill: ink, hyphenate: false)[#text({_typst_string(title)})]
]
{deck_block}'''


def _article_source_text(item: dict) -> str:
    full_text = _clean_article_text(item.get("full_text") or "", item)
    if len(full_text) >= 300:
        return full_text
    return _clean_article_text(
        item.get("summary_ru") or item.get("text") or "Материал без аннотации.",
        item,
    )


def _clean_article_text(value: object, item: dict | None = None) -> str:
    """Turn scraped article HTML/Markdown text into readable newspaper copy."""

    text = html.unescape(str(value or ""))
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    source_url = _clean_text((item or {}).get("source_url") or "").lower()
    is_arxiv = "arxiv" in source_url or "ar5iv" in source_url

    if is_arxiv:
        section_markers = [
            match
            for pattern in (r"\bAbstract\s*:?\s*", r"\bIntroduction\b")
            for match in [re.search(pattern, text[:5000], flags=re.IGNORECASE)]
            if match
        ]
        if section_markers:
            marker = min(section_markers, key=lambda match: match.start())
            text = text[marker.end() :]

        stop_markers = (
            r"Submission history",
            r"Current browse context",
            r"References\s*&\s*Citations",
            r"Bibliographic and Citation Tools",
            r"Code, Data and Media Associated with this Article",
        )
        stop_positions = [
            match.start()
            for marker in stop_markers
            if (match := re.search(marker, text, flags=re.IGNORECASE))
        ]
        if stop_positions:
            text = text[: min(stop_positions)]

    # Keep link labels, discard destinations and raw URLs.
    for _ in range(2):
        text = re.sub(
            r"\[([^\[\]\n]{1,500})\]\(\s*(?:https?://|www\.)[^)]*\)",
            r"\1",
            text,
        )
    text = re.sub(r"(?<!\w)(?:https?://|www\.)\S+", " ", text)
    text = text.replace("††", " ").replace("†", " ")
    text = text.replace("\\[", "[").replace("\\]", "]")
    text = text.replace("**", "").replace("`", "")

    # Remove citation-only brackets left after the Markdown links are gone.
    text = re.sub(r"\[\s*(?:\d{1,3}\s*,?\s*)+\]", " ", text)
    text = re.sub(r"\[\s*(?:v\d+|Figure\s*\d+|S\d+(?:\.F\d+)?)\s*\]", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\[\s*\]", " ", text)

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return text.strip()


def _paragraph_markup(
    value: object,
    limit: int | None = None,
    *,
    inline_quote: str | None = None,
    inline_quote_style: str = "bold-italic",
) -> str:
    paragraphs = _split_paragraphs(value, limit)
    markup: list[str] = []
    for index, paragraph in enumerate(paragraphs):
        paragraph_content = f'#text({_typst_string(paragraph)})'
        if inline_quote and index == min(1, len(paragraphs) - 1):
            sentences = re.split(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁ0-9«\"(])", paragraph)
            pivot = max(1, len(sentences) // 2)
            prefix = " ".join(sentences[:pivot]).strip()
            suffix = " ".join(sentences[pivot:]).strip()
            style_args = {
                "bold": 'weight: "bold"',
                "italic": 'style: "italic"',
                "bold-italic": 'weight: "bold", style: "italic"',
            }.get(inline_quote_style, 'weight: "bold", style: "italic"')
            styled_quote = (
                f'#text({style_args}, fill: ink)'
                f'[#text({_typst_string(f"«{inline_quote}»")})]'
            )
            pieces = [f'#text({_typst_string(prefix)})', styled_quote]
            if suffix:
                pieces.append(f'#text({_typst_string(" " + suffix)})')
            paragraph_content = " ".join(pieces)
        markup.append(f'''#block(width: 100%)[
  #set par(justify: true, leading: 0.54em)
  {paragraph_content}
]''')
        if index < len(paragraphs) - 1:
            markup.append("#v(1.2mm)")
    return "\n".join(markup)


def _article_quote(item: dict, limit: int = 420) -> str:
    explicit = _clean_text(item.get("quote_ru") or item.get("quote") or "")
    if explicit:
        return _truncate_text(explicit, limit)

    raw = _article_source_text(item)
    raw = re.sub(r"\s+", " ", raw).strip()
    candidates = re.split(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁ0-9«\"(])", raw)
    for candidate in candidates:
        candidate = candidate.strip(" -•")
        if not 70 <= len(candidate) <= 360:
            continue
        if re.search(r"\b(authors?|submitted|references?|bibliographic|citation tools|copyright)\b", candidate, re.IGNORECASE):
            continue
        return _truncate_text(candidate, limit)
    return _truncate_text(raw or "Материал отобран редакцией.", limit)


def _quote_markup(item: dict, *, size: float = 10.0, limit: int = 360) -> str:
    quote = _article_quote(item, limit)
    if not quote:
        return ""
    return f'''#v(2.2mm)
#rule()
#v(1.2mm)
#block(breakable: false)[
  #set par(justify: false, leading: 0.18em)
  #meta([ЦИТАТА ИЗ МАТЕРИАЛА], size: 5.5pt, weight: "bold")
  #v(0.8mm)
  #text(size: {size}pt, style: "italic", fill: ink)[#text({_typst_string(f"«{quote}»")})]
]
#v(1.2mm)
#rule()'''


def _inline_quote_style(item: dict) -> str:
    """Choose a stable typographic treatment for an inline pull quote."""

    signature = _clean_text(item.get("id") or item.get("source_url") or item.get("headline_ru"))
    return ("bold", "italic", "bold-italic")[sum(map(ord, signature)) % 3]


def _split_paragraphs(value: object, limit: int | None = None) -> list[str]:
    raw = str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not raw:
        return ["Материал без аннотации."]

    source_blocks = [
        re.sub(r"[ \t]+", " ", block).strip()
        for block in re.split(r"\n\s*\n|\n", raw)
        if block.strip()
    ]
    paragraphs: list[str] = []
    for block in source_blocks:
        sentences = re.split(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁ0-9«\"(])", block)
        if len(sentences) == 1:
            paragraphs.append(block)
            continue
        current: list[str] = []
        current_length = 0
        for sentence in sentences:
            if current and current_length + len(sentence) + 1 > 620:
                paragraphs.append(" ".join(current).strip())
                current = []
                current_length = 0
            current.append(sentence.strip())
            current_length += len(sentence) + 1
        if current:
            paragraphs.append(" ".join(current).strip())

    if limit is None:
        return paragraphs
    result: list[str] = []
    remaining = limit
    for paragraph in paragraphs:
        if remaining <= 0:
            break
        if len(paragraph) > remaining:
            if remaining > 80:
                result.append(_truncate_text(paragraph, remaining))
            break
        result.append(paragraph)
        remaining -= len(paragraph) + 1
    return result or [_truncate_text(raw, limit)]


def _masthead(issue_date: str, issue_id: str, topic_line: str) -> str:
    return f'''#grid(
  columns: (1fr, auto, 1fr),
  align: (left, center, right),
  [#meta([СМУК / РЕДАКЦИЯ])],
  [#meta([#text({_typst_string(f"NXXX, {_format_date(issue_date)}, A,001")})], weight: "bold")],
  [#align(right)[#meta([#text({_typst_string(f"ПОГОДА / {topic_line}")})])]],
)
#v(1.3mm)
#heavy-rule()
#v(0.8mm)
#align(center)[#text(font: "PT Serif", size: 34pt, weight: "bold", fill: ink)[#text("THE AGENT TIMES")]]
#v(0.7mm)
#grid(
  columns: (1fr, 1.4fr, 1fr),
  align: (left, center, right),
  [#meta([#text({_typst_string(f"VOL. I / № {issue_id}")})])],
  [#meta([#text({_typst_string(_format_date(issue_date))})], weight: "bold")],
  [#align(right)[#meta([ЦЕНА ВЫПУСКА: 0 ₽])]],
)
#v(0.9mm)
#rule()
#v(2.8mm)
'''


def _lead_section(items: list[dict]) -> str:
    lead = items[0]
    if len(items) == 1:
        return _article(lead, size=21.5, lead=True)
    side = items[1]
    return f'''#grid(
  columns: (2.15fr, 1fr),
  gutter: 4.8mm,
  [
    {_article(lead, size=21.5, lead=True)}
  ],
  [
    {_article(side, size=11.2)}
  ],
)
'''


def _secondary_section(items: list[dict]) -> str:
    articles = ",\n".join(f"[{_article(item, size=10.2)}]" for item in items)
    return f'''#v(4mm)
#heavy-rule()
#v(1.8mm)
#meta([КОРОТКО / РЕДАКЦИОННЫЙ ОТБОР], size: 6.2pt, weight: "bold")
#v(1.4mm)
#rule()
#v(2.4mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 4.2mm,
  {articles}
)
'''


def _continuation_page(items: list[dict], page_number: int, issue_date: str) -> str:
    section = _section_label(items[0]) if items else "THE AGENT TIMES"
    articles = "\n#v(3.4mm)\n".join(_article(item, size=10.4) for item in items)
    return f'''#pagebreak()
#grid(
  columns: (1fr, 1fr, 1fr),
  [#meta([#text({_typst_string(_format_date(items[0].get("published_at") or issue_date))})])],
  [#align(center)[#meta([THE AGENT TIMES], weight: "bold")]],
  [#align(right)[#meta([#text({_typst_string(section)})])]],
)
#v(1.2mm)
#rule()
#v(2.7mm)
#meta([ПОЛОСА {page_number} / #text({_typst_string(section)})], size: 6.2pt, weight: "bold")
#v(1.2mm)
#block(width: 100%)[
  #set par(justify: false, leading: 0.12em)
  #text(size: 18pt, weight: "bold", fill: ink)[#text({_typst_string(section)})]
]
#v(2.2mm)
#heavy-rule()
#v(3.5mm)
#columns(2)[
  {articles}
]
'''


def _article(
    item: dict,
    *,
    size: float,
    lead: bool = False,
    summary_limit: int | None = None,
    title_limit: int | None = None,
    include_why: bool = True,
) -> str:
    source_name = _clean_text(item.get("source_name") or "Источник")
    source_url = _clean_text(item.get("source_url") or "https://example.org")
    heading = _article_heading(item, size=size, title_limit=title_limit)
    body = _paragraph_markup(
        _article_source_text(item),
        summary_limit,
    )
    why_block = _quote_markup(item, size=9.8, limit=360) if include_why else ""
    compact_rule = "\n  #v(2.4mm)\n  #rule()" if not lead else ""
    return f'''#block(width: 100%, breakable: true)[
  {heading}
  #v(1.3mm)
  {body}
  {why_block}
  #article-source({_typst_string(source_name)}, {_typst_string(source_url)})
  {compact_rule}
]'''


def _typst_footer() -> str:
    return '''#v(5mm)
#heavy-rule()
#v(1.8mm)
#grid(
  columns: (1fr, auto),
  [#meta([THE AGENT TIMES / РЕДАКЦИОННЫЙ ВЫПУСК])],
  [#meta([ТЕКСТЫ: АВТОМАТИЧЕСКИЙ ОТБОР / ПРОВЕРКА: РЕДАКЦИЯ])],
)
'''


def _section_label(item: dict) -> str:
    section = item.get("section", "news")
    return {
        "research": "RESEARCH / STUDIES",
        "engineering": "ENGINEERING / TOOLS",
        "news": "NEWS / SIGNALS",
    }.get(section, "NEWS / SIGNALS")


def _topic_line(items: list[dict]) -> str:
    tags: list[str] = []
    for item in items:
        for tag in item.get("tags", []):
            label = _clean_text(tag).upper()
            if label and label not in tags:
                tags.append(label)
            if len(tags) == 4:
                return " / ".join(tags)
    return "AI / AGENTS / BACKEND / EVAL"


def _format_date(value: str) -> str:
    if not value:
        return "БЕЗ ДАТЫ"
    return value[:10].replace("-", ".")


def _clean_text(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _truncate_text(value: object, limit: int | None) -> str:
    text = _clean_text(value)
    if limit is None or len(text) <= limit:
        return text
    shortened = text[: max(1, limit - 1)].rsplit(" ", 1)[0].strip()
    return f"{shortened}…"


def _typst_string(value: object) -> str:
    return json.dumps(_clean_text(value), ensure_ascii=False)


def validate_issue(issue: dict) -> None:
    if Draft202012Validator is not None:
        errors = sorted(Draft202012Validator(ISSUE_SCHEMA).iter_errors(issue), key=lambda error: list(error.path))
        if errors:
            location = ".".join(str(part) for part in errors[0].path) or "root"
            raise ValueError(f"issue.json schema error at {location}: {errors[0].message}")
        return
    required = {"issue_id", "generated_at", "timezone", "period_start", "period_end", "items", "run_stats"}
    missing = required - set(issue)
    if missing:
        raise ValueError(f"issue.json missing fields: {sorted(missing)}")


def to_markdown(issue: dict) -> str:
    lines = [
        f"# The Agent Times — выпуск {issue['issue_id']}",
        "",
        f"Период: {issue['period_start']} — {issue['period_end']}",
        "",
    ]
    if not issue.get("items"):
        lines.extend(["Материалы, прошедшие порог качества, не найдены.", ""])
    for item in issue.get("items", []):
        lines.extend([
            f"## {item['rank']}. {item.get('headline_ru') or item['title']}",
            "",
            f"**{item['section']} · {item['source_name']} · {item.get('publication_status', 'материал')} · {item['score']['total']}/100**",
            "",
            item.get("deck_ru") or "",
            "",
            item.get("summary_ru") or item.get("text", ""),
            "",
            f"**Почему важно:** {item.get('why_it_matters_ru') or 'Материал соответствует заданной тематике.'}",
            "",
        ])
        limitations = item.get("limitations_ru") or []
        if limitations:
            lines.append("**Ограничения:** " + "; ".join(limitations))
            lines.append("")
        lines.append(f"Источник: [{item['source_name']}]({item['source_url']})")
        lines.append("")
    return "\n".join(lines)
