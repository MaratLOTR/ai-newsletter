"""Render issue data as JSON, editorial Markdown, and a newspaper PDF."""

from __future__ import annotations

import json
import html
import logging
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from .settings import default_topics, publication_settings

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
                "section": {"type": "string", "minLength": 1},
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
    publication = publication_settings()
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    issue_id = issue["issue_id"]
    json_path = output / f"{issue_id}.json"
    md_path = output / f"{issue_id}.md"
    json_path.write_text(json.dumps(issue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(to_markdown(issue, publication=publication), encoding="utf-8")
    (output / "latest.json").write_text(json_path.read_text(encoding="utf-8"), encoding="utf-8")
    (output / "latest.md").write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8")
    write_newspaper(output, issue, publication=publication)
    return json_path, md_path


def write_newspaper(output_dir: str | Path, issue: dict, *, publication: dict | None = None) -> tuple[Path, Path | None]:
    """Render an issue as a newspaper Typst source and, when available, PDF.

    The structured issue remains the source of truth.  The generated Typst is
    deliberately self-contained, so a build does not depend on the demo
    template's images or on a working directory chosen by the caller.
    """

    publication = publication if publication is not None else publication_settings()
    output = Path(output_dir)
    issue_id = issue["issue_id"]
    typst_path = output / f"{issue_id}.typ"
    typst = shutil.which("typst")
    page_plan = _measured_plan(issue, typst, publication=publication) if typst else None
    typst_source = to_typst(issue, page_plan=page_plan, publication=publication)
    output.mkdir(parents=True, exist_ok=True)
    typst_path.write_text(typst_source, encoding="utf-8")
    (output / "latest.typ").write_text(typst_source, encoding="utf-8")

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


def _typst_preamble(issue: dict, publication: dict | None) -> list[str]:
    publication = publication if publication is not None else publication_settings()
    return [
        f'#let issue-id = {_typst_string(issue.get("issue_id", ""))}',
        f'#let issue-date = {_typst_string(_format_date(issue.get("period_end", "")))}',
        f'#let publication-name = {_typst_string(publication["name"])}',
        f'#let publication-subtitle = {_typst_string(publication["subtitle"])}',
        f'#let accent = rgb({_typst_string(publication["accent_color"])})',
        Path(__file__).with_name("newspaper.typ").read_text(encoding="utf-8"),
    ]


def to_typst(issue: dict, *, page_plan: list[dict] | None = None, publication: dict | None = None) -> str:
    """Render saved editorial copy; collecting or scoring is not part of layout."""
    items = issue.get("items", [])
    parts = [
        *_typst_preamble(issue, publication),
        _masthead(" / ".join(dict.fromkeys(_short_section_label(item) for item in items))),
        _cover_page(items),
    ]
    for page_number, page in enumerate(page_plan if page_plan is not None else _editorial_plan(items[1:]), start=2):
        parts.append(_article_page(page["items"], page_number, copy_scale=page.get("copy_scale", 1)))
    return "\n\n".join(parts) + "\n"


def _measured_plan(issue: dict, typst: str, *, publication: dict | None = None) -> list[dict]:
    """Pack whole articles using their typeset height, keeping font sizes unchanged."""
    items = issue.get("items", [])[1:]
    if not items:
        return []
    scales = (0.8, 1.0, 1.2, 1.4, 1.6, 2.0, 2.6, 3.2)
    probes = _typst_preamble(issue, publication)
    for start in range(len(items)):
        for count in range(1, min(4, len(items) - start) + 1):
            for style in range(4):
                for index, scale in enumerate(scales):
                    key = f"{start}:{count}:{style}:{index}"
                    body = _article_page(items[start:start + count], style + 4, copy_scale=scale).removeprefix('#pagebreak()\n')
                    probes.append(f'#context [#metadata((key: "{key}", height: measure(block(width: 190mm)[{body}]).height / 1mm)) <page-measure>]')
    with tempfile.TemporaryDirectory(prefix="newspaper-layout-") as temp:
        path = Path(temp) / "measure.typ"
        path.write_text("\n".join(probes), encoding="utf-8")
        result = subprocess.run([typst, "query", str(path), "<page-measure>", "--field", "value"], capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"Typst не измерил газетные полосы: {result.stderr.strip()}")
    heights = {row["key"]: row["height"] for row in json.loads(result.stdout)}
    available = 273  # A4 minus existing top/bottom margins, with 2 mm for rounding.

    @lru_cache(maxsize=None)
    def pack(start: int, page: int) -> tuple:
        if start == len(items):
            return (0, 0, [])
        best = None
        for count in range(1, min(4, len(items) - start) + 1):
            tail = pack(start + count, page + 1)
            if tail is None:
                continue
            for index, scale in enumerate(scales):
                height = heights[f"{start}:{count}:{page % 4}:{index}"]
                if height > available:
                    continue
                candidate = (1 + tail[0], (available - height) ** 2 + tail[1],
                             [{"items": items[start:start + count], "copy_scale": scale, "height_mm": height}] + tail[2])
                if best is None or candidate[:2] < best[:2]:
                    best = candidate
        return best

    packed = pack(0, 2)
    if packed is None:
        raise RuntimeError("Материалы не помещаются в A4 при текущей типографике.")
    LOGGER.info("layout: %d inner pages; occupied heights: %s mm", packed[0], [round(page["height_mm"]) for page in packed[2]])
    return packed[2]


def _editorial_plan(items: list[dict]) -> list[dict]:
    """Pack short copy together instead of reserving a page for each story."""
    pages = []
    cursor = 0
    while cursor < len(items):
        count = min(2, len(items) - cursor)
        for compact_count in (4, 3):
            group = items[cursor:cursor + compact_count]
            lengths = [len(_article_copy(item)) for item in group]
            if compact_count == 3 and len(items) - cursor == 4:
                continue  # Two pairs avoid leaving one story on a separate final page.
            if len(group) == compact_count and (
                all(length <= 1200 for length in lengths)
                or compact_count == 3 and sum(length <= 1200 for length in lengths) >= 2 and sum(lengths) <= 3600
            ):
                count = compact_count
                break
        pages.append({"items": items[cursor:cursor + count]})
        cursor += count
    return pages


def _sentences(value: object) -> list[str]:
    text = _clean_text(value)
    return re.split(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁ0-9«\"(])", text) if text else []


def _excerpt(value: object, limit: int) -> str:
    result: list[str] = []
    size = 0
    for sentence in _sentences(value):
        if size + len(sentence) > limit:
            break
        result.append(sentence)
        size += len(sentence) + 1
    return " ".join(result) or _truncate_text(value, limit)


def _article_copy(item: dict) -> str:
    return _clean_article_text(
        item.get("summary_ru") or item.get("text") or item.get("full_text") or "Материал без аннотации.",
        item,
    )


def _balanced_columns(value: object, count: int, *, sentence_boundaries: bool = True) -> list[str]:
    """Preserve reading order; newspaper flow may continue a sentence in the next column."""
    sentences = _sentences(value) if sentence_boundaries else _clean_text(value).split()
    count = min(count, len(sentences))
    columns: list[str] = []
    for remaining_columns in range(count, 1, -1):
        target = sum(map(len, sentences)) / remaining_columns
        lengths = []
        size = 0
        for sentence in sentences[:len(sentences) - remaining_columns + 1]:
            size += len(sentence)
            lengths.append(abs(size - target))
        split = min(range(len(lengths)), key=lengths.__getitem__) + 1
        columns.append(" ".join(sentences[:split]))
        sentences = sentences[split:]
    if sentences:
        columns.append(" ".join(sentences))
    return columns


def _copy_markup(value: object) -> str:
    # Short paragraphs give narrow columns a readable rhythm.
    sentences = _sentences(value)
    paragraphs: list[str] = []
    paragraph: list[str] = []
    for sentence in sentences:
        if paragraph and len(" ".join(paragraph)) + len(sentence) > 360:
            paragraphs.append(" ".join(paragraph))
            paragraph = []
        paragraph.append(sentence)
    if paragraph:
        paragraphs.append(" ".join(paragraph))
    return "\n\n".join(f'#text({_typst_string(paragraph)})' for paragraph in paragraphs)


def _column_markup(value: object, count: int, *, sentence_boundaries: bool = True) -> str:
    columns = _balanced_columns(value, count, sentence_boundaries=sentence_boundaries)
    if not columns:
        return ""
    return '#grid(columns: (' + ', '.join(['1fr'] * len(columns)) + '), gutter: 4mm,\n' + ',\n'.join(
        f'[{_copy_markup(column)}]' for column in columns
    ) + '\n)'


def _heading(item: dict, size: float, title_limit: int = 160) -> str:
    title = _clean_text(item.get("headline_ru") or item.get("title") or "Без заголовка")
    # A bounded headline keeps malformed or unusually verbose input printable.
    title = _truncate_text(title, title_limit)
    size = size - 2 if len(title) > 100 else size
    return f'#headline([#text({_typst_string(title)})], size: {size}pt)'


def _source_markup(item: dict) -> str:
    name = _truncate_text(item.get("source_name") or "Источник", 60)
    url = _clean_text(item.get("source_url"))
    return f'#article-source({_typst_string(name)}, {_typst_string(url)})'


def _brief(item: dict, limit: int, size: float) -> str:
    title = _clean_text(item.get("headline_ru") or item.get("title"))
    if size >= 14 and len(title) > 90:
        limit = min(limit, 320)
    return f'''#block(breakable: false)[
#label([#text({_typst_string(_section_label(item))})])
{_heading(item, size, title_limit=80 if size >= 14 else 90)}
{_copy_markup(_excerpt(_article_copy(item), limit))}
{_source_markup(item)}
]'''


def _insight(item: dict) -> tuple[str, str]:
    sentences = _sentences(item.get("why_it_matters_ru"))
    if not sentences:
        return "", ""
    return _excerpt(sentences[0], 320), _excerpt(" ".join(sentences[1:]), 650)


def _limitations(item: dict, limit: int = 360) -> str:
    values = item.get("limitations_ru") or []
    if not values:
        return ""
    if isinstance(values, str):
        values = [values]
    copy = _excerpt(" ".join(_clean_text(value) for value in values[:3]), limit)
    return f'''#label([ЧТО СТОИТ ПРОВЕРИТЬ])
#set text(size: 9.3pt)
{_copy_markup(copy)}'''


def _masthead(topic_line: str) -> str:
    return f'''#grid(columns: (1fr, auto),
  meta(text(publication-subtitle), weight: "bold", fill: ink),
  meta([№ #text(issue-id)]),
)
#v(1mm)
#rule(heavy: true)
#align(center)[
  #set par(leading: 0.25em, spacing: 0pt, justify: false)
  #text(size: 37.5pt, weight: "bold", tracking: -0.035em, publication-name)
]
#grid(columns: (1fr, auto),
  meta([#text({_typst_string(_truncate_text(topic_line, 60))})]),
  meta([#text(issue-date)], weight: "bold", fill: ink),
)
#v(1.5mm)
#rule(heavy: true)
#v(4mm)'''


def _cover_page(items: list[dict]) -> str:
    if not items:
        return '#headline([Выпуск пока пуст], size: 26pt)\nМатериалы, прошедшие редакционный порог, ещё не найдены.'
    lead = items[0]
    title = _clean_text(lead.get("headline_ru") or lead.get("title"))
    lead_copy = _column_markup(_excerpt(_article_copy(lead), 1450 if len(title) <= 100 else 1250), 2)
    insight, _ = _insight(lead)
    lead_markup = f'''#label([ГЛАВНАЯ ТЕМА / #text({_typst_string(_section_label(lead))})])
{_heading(lead, 24, title_limit=100)}
{_deck_markup(lead)}
{lead_copy}
'''
    if insight:
        lead_markup += f'''#v(3mm)
#rule()
#v(2mm)
#label([ПОЧЕМУ ЭТО ВАЖНО])
#text(size: 12pt, style: "italic")[#text({_typst_string(insight)})]
'''
    lead_markup += _source_markup(lead)
    side = '\n#v(4mm)\n#rule()\n#v(3mm)\n'.join(_brief(item, 500, 14) for item in items[1:3])
    if side:
        cover = f'''#grid(columns: (2fr, 1fr), gutter: 4mm,
  [{lead_markup}],
  block(stroke: (left: hairline), inset: (left: 4mm))[{side}],
)'''
    else:
        cover = lead_markup
    briefs = items[3:5]
    if briefs:
        cover += '''\n#v(4mm)
#rule(heavy: true)
#v(3mm)
'''
        cover += '#grid(columns: (' + ', '.join(['1fr'] * len(briefs)) + '), gutter: 4mm,\n'
        cover += ',\n'.join(f'[{_brief(item, 160, 13)}]' for item in briefs) + '\n)'
    return cover


def _deck_markup(item: dict, limit: int = 260) -> str:
    deck = _excerpt(item.get("deck_ru"), limit)
    return f'#deck([#text({_typst_string(deck)})])' if deck else ""


def _why_markup(item: dict, limit: int = 220) -> str:
    insight, _ = _insight(item)
    if not insight:
        return ""
    label = "ПОЧЕМУ ЭТО ИНТЕРЕСНО" if _section_genre(item) != "general" else "ГЛАВНЫЙ ВЫВОД"
    return f'''#v(2mm)
#label([{label}])
#block[
  #set par(justify: false, leading: 0.35em)
  #text(size: 11.5pt, style: "italic")[#text({_typst_string(_excerpt(insight, limit))})]
]'''


def _story_markup(item: dict, *, title_size: float = 18, body_limit: int = 1200, columns: int = 1, deck_limit: int = 150, insight: bool = False, copy_scale: float = 1) -> str:
    copy = _article_copy(item)
    body = copy if _section_genre(item) == "humor" and not item.get("satire") else _excerpt(copy, int(body_limit * copy_scale))
    return f'''#label([#text({_typst_string(_section_label(item))})])
{_heading(item, title_size, title_limit=140 if title_size >= 18 else 110)}
{_deck_markup(item, deck_limit) if deck_limit else ""}
{_column_markup(body, columns, sentence_boundaries=False) if columns > 1 else _copy_markup(body)}
{_why_markup(item) if insight else ""}
{_source_markup(item)}'''


def _wide_story(item: dict, *, compact: bool = False, copy_scale: float = 1) -> str:
    length = len(_article_copy(item))
    columns = 3 if length > 1100 else 2 if length > 500 else 1
    return _story_markup(item, title_size=22 if compact else 24, body_limit=1250 if compact else 1550,
                         columns=columns, deck_limit=180, insight=True, copy_scale=copy_scale)


def _sidebar_stories(items: list[dict], page_number: int, copy_scale: float) -> str:
    lead = _story_markup(items[0], title_size=24, body_limit=1750, columns=2, deck_limit=200, insight=True, copy_scale=copy_scale)
    rail = '\n#v(3mm)\n#rule()\n#v(3mm)\n'.join(
        _story_markup(item, title_size=16 if len(items) == 2 else 14,
                      body_limit=1250 if len(items) == 2 else 650 if _section_genre(item) == "humor" else 550,
                      deck_limit=120 if len(items) == 2 else 0, copy_scale=copy_scale)
        for item in items[1:]
    )
    if page_number % 4 in {1, 3}:
        return f'''// composition: sidebar-left
#grid(columns: (1fr, 2fr), gutter: 4mm,
  [{rail}],
  block(stroke: (left: hairline), inset: (left: 4mm))[{lead}],
)'''
    return f'''// composition: sidebar-right
#grid(columns: (2fr, 1fr), gutter: 4mm,
  [{lead}],
  block(stroke: (left: hairline), inset: (left: 4mm))[{rail}],
)'''


def _article_page(items: list[dict], page_number: int, *, copy_scale: float = 1) -> str:
    humor_rail = len(items) == 3 and any(_section_genre(item) == "humor" for item in items)
    if humor_rail or len(items) == 4 and _section_genre(items[0]) == "humor":
        lead_index = max(range(len(items)), key=lambda index: len(_article_copy(items[index])))
        items = [items[lead_index], *items[:lead_index], *items[lead_index + 1:]]
    section = _section_label(items[0])
    if any(_section_label(item) != section for item in items):
        section = "НОВОСТИ / ПОДБОРКА"
    header = f'''#pagebreak()
#running-head([#text({_typst_string(section)})])
'''
    if len(items) == 4 and page_number % 4 in {2, 3}:
        return header + _sidebar_stories(items[:3], page_number, copy_scale) + '\n#v(4mm)\n#rule(heavy: true)\n#v(3mm)\n' + _story_markup(
            items[3], title_size=18, body_limit=700, columns=3, deck_limit=0, copy_scale=copy_scale,
        )
    if len(items) == 2 and page_number % 2 == 0:
        return header + '// composition: stacked\n' + _wide_story(items[0], copy_scale=copy_scale) + '\n#v(4mm)\n#rule(heavy: true)\n#v(4mm)\n' + _wide_story(items[1], compact=True, copy_scale=copy_scale)

    if len(items) == 4 or len(items) == 3 and not humor_rail and page_number % 4 in {0, 3}:
        columns = len(items) - 1
        briefs = []
        for index, item in enumerate(items[1:]):
            story = _story_markup(item, title_size=15 if columns == 3 else 18,
                                  body_limit=700 if columns == 3 else 850, deck_limit=0, copy_scale=copy_scale)
            if index:
                story = f'#block(stroke: (left: hairline), inset: (left: 4mm))[{story}]'
            briefs.append(f'[{story}]')
        return header + '// composition: lead-and-briefs\n' + _wide_story(items[0], compact=True, copy_scale=copy_scale) + f'''
#v(4mm)
#rule(heavy: true)
#v(4mm)
#grid(columns: ({', '.join(['1fr'] * columns)}), gutter: 4mm,
  {', '.join(briefs)},
)'''

    if len(items) >= 2:
        return header + _sidebar_stories(items, page_number, copy_scale)

    item = items[0]
    insight, rest = _insight(item)
    body = _excerpt(_article_copy(item), int(2000 * copy_scale))
    heading = f'''#label([РАЗБОР / #text({_typst_string(section)})])
{_heading(item, 27)}
{_deck_markup(item)}
#rule(heavy: true)
#v(4mm)
'''
    insight_markup = f'#block[\n#set par(justify: false, leading: 0.3em)\n#text(size: 14pt, style: "italic")[#text({_typst_string(insight)})]\n]' if insight else ""
    if page_number % 2 == 0:
        return header + heading + f'''#block[
  #set text(size: 11pt)
  #set par(leading: 0.65em)
  {_column_markup(_excerpt(body, 1750), 3)}
]
#v(4mm)
#rule(heavy: true)
#v(3mm)
#label([ПРАКТИЧЕСКИЙ СМЫСЛ])
{insight_markup}
{_column_markup(_excerpt(rest, 440), 2)}
#v(4mm)
#grid(columns: (2fr, 1fr), gutter: 5mm,
  [{_limitations(item)}],
  [{_source_markup(item)}],
)
'''

    return header + heading + f'''#grid(columns: (2fr, 1fr), gutter: 4mm,
  [#set text(size: 10.2pt)
   {_column_markup(body, 2)}
   {_source_markup(item)}],
  block(stroke: (left: hairline), inset: (left: 4mm))[
    #label([ПРИМЕНЕНИЕ])
    {_copy_markup(rest)}
    #v(4mm)
    {_limitations(item, 480)}
  ],
)
#v(4mm)
#rule(heavy: true)
#v(3mm)
#label([ГЛАВНЫЙ ВЫВОД])
{insight_markup}
'''


def _legacy_section(item: dict) -> dict:
    return default_topics().get("sections", {}).get(item.get("section"), {})


def _section_genre(item: dict) -> str:
    return item.get("section_genre") or _legacy_section(item).get("genre", "general")


def _short_section_label(item: dict) -> str:
    return item.get("section_short_label") or _legacy_section(item).get("short_label", "ТЕХНОЛОГИИ")


def _section_label(item: dict) -> str:
    if item.get("satire"):
        return f"{_short_section_label(item)} / САТИРА"
    label = item.get("section_label") or _legacy_section(item).get("label")
    if label:
        return label
    return {
        "research": "ИССЛЕДОВАНИЯ / МОДЕЛИ",
        "engineering": "ИНЖЕНЕРИЯ / ИНСТРУМЕНТЫ",
        "news": "НОВОСТИ / ЭКОСИСТЕМА",
    }.get(item.get("section"), "ТЕХНОЛОГИИ")


def _format_date(value: str) -> str:
    months = ("ЯНВАРЯ", "ФЕВРАЛЯ", "МАРТА", "АПРЕЛЯ", "МАЯ", "ИЮНЯ", "ИЮЛЯ", "АВГУСТА", "СЕНТЯБРЯ", "ОКТЯБРЯ", "НОЯБРЯ", "ДЕКАБРЯ")
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", value)
    if match and 1 <= int(match[2]) <= 12:
        return f"{int(match[3])} {months[int(match[2]) - 1]} {match[1]}"
    return value[:30] or "БЕЗ ДАТЫ"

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


def to_markdown(issue: dict, *, publication: dict | None = None) -> str:
    publication = publication if publication is not None else publication_settings()
    lines = [
        f"# {publication['name']} — выпуск {issue['issue_id']}",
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
            f"**{_section_label(item)} · {item['source_name']} · {item.get('publication_status', 'материал')} · {item['score']['total']}/100**",
            "",
            item.get("deck_ru") or "",
            "",
            item.get("summary_ru") or item.get("text", ""),
            "",
        ])
        if item.get("why_it_matters_ru"):
            lines.extend([f"**Почему важно:** {item['why_it_matters_ru']}", ""])
        limitations = item.get("limitations_ru") or []
        if limitations:
            lines.append("**Ограничения:** " + "; ".join(limitations))
            lines.append("")
        lines.append(f"Источник: [{item['source_name']}]({item['source_url']})")
        lines.append("")
    return "\n".join(lines)
