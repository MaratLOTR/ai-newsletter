"""JSON settings shared by collection, ranking and rendering."""

import json
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCES = ROOT / "config" / "sources.json"
DEFAULT_TOPICS = ROOT / "config" / "topics.json"


def load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def default_topics() -> dict:
    return load_json(DEFAULT_TOPICS)
