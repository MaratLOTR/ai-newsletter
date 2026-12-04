"""JSON settings shared by collection, ranking and rendering."""

import json
import re
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCES = ROOT / "config" / "sources.json"
DEFAULT_TOPICS = ROOT / "config" / "topics.json"
DEFAULT_PUBLICATION = ROOT / "config" / "publication.json"
PUBLICATION_DEFAULTS = {
    "name": "THE AGENT TIMES",
    "subtitle": "ПЕРСОНАЛЬНАЯ ГАЗЕТА",
    "accent_color": "#963F32",
}


def load_json(path: str | Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: ожидается JSON-объект")
    return data


def check_fields(data: dict, allowed, location: str) -> None:
    unknown = sorted(data.keys() - allowed)
    if unknown:
        raise ValueError(f"{location}: неизвестные поля: {', '.join(unknown)}")


def publication_settings() -> dict:
    try:
        configured = load_json(DEFAULT_PUBLICATION)
    except FileNotFoundError:
        configured = {}
    check_fields(configured, PUBLICATION_DEFAULTS.keys(), str(DEFAULT_PUBLICATION))
    publication = PUBLICATION_DEFAULTS | configured
    if not isinstance(publication["name"], str) or not publication["name"].strip():
        raise ValueError(f"{DEFAULT_PUBLICATION}: name должно быть непустой строкой")
    if not isinstance(publication["subtitle"], str):
        raise ValueError(f"{DEFAULT_PUBLICATION}: subtitle должно быть строкой")
    color = publication["accent_color"]
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError(f"{DEFAULT_PUBLICATION}: accent_color должно быть цветом в формате #RRGGBB")
    return {key: value.strip() for key, value in publication.items()}


@lru_cache(maxsize=1)
def default_topics() -> dict:
    return load_json(DEFAULT_TOPICS)
