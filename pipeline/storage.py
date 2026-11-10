"""SQLite persistence for raw items, scores and generated issues."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sqlite3
from pathlib import Path

from .text import fingerprint


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL,
  source_type TEXT NOT NULL,
  external_id TEXT,
  canonical_url TEXT,
  title TEXT NOT NULL,
  text TEXT NOT NULL DEFAULT '',
  full_text TEXT NOT NULL DEFAULT '',
  authors_json TEXT NOT NULL DEFAULT '[]',
  tags_json TEXT NOT NULL DEFAULT '[]',
  links_json TEXT NOT NULL DEFAULT '[]',
  metadata_json TEXT NOT NULL DEFAULT '{}',
  metrics_json TEXT NOT NULL DEFAULT '{}',
  published_at TEXT,
  first_seen_at TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  fingerprint TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'candidate'
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_items_identity ON items(source_type, source_id, external_id);
CREATE INDEX IF NOT EXISTS idx_items_published ON items(published_at);
CREATE INDEX IF NOT EXISTS idx_items_fingerprint ON items(fingerprint);
CREATE TABLE IF NOT EXISTS scores (
  item_id TEXT NOT NULL,
  scorer TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY(item_id, scorer)
);
CREATE TABLE IF NOT EXISTS issues (
  issue_id TEXT PRIMARY KEY,
  period_start TEXT NOT NULL,
  period_end TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL,
  stats_json TEXT NOT NULL DEFAULT '{}',
  error TEXT
);
"""


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def stable_id(item: dict) -> str:
    source_type = item.get("source_type", "unknown")
    external = item.get("external_id") or item.get("canonical_url") or item.get("title")
    arxiv = item.get("metadata", {}).get("arxiv_id")
    doi = item.get("metadata", {}).get("doi")
    if arxiv:
        key = f"arxiv:{arxiv}"
    elif doi:
        key = f"doi:{doi.lower()}"
    else:
        key = f"{source_type}:{external}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    def upsert_item(self, item: dict) -> str:
        item_id = stable_id(item)
        current = now_iso()
        title = item.get("title", "").strip() or "Без названия"
        text = item.get("text", "") or ""
        metadata = item.get("metadata", {}) or {}
        metrics = item.get("metrics", {}) or {}
        values = (
            item_id,
            item.get("source_id", "unknown"),
            item.get("source_type", "unknown"),
            item.get("external_id", ""),
            item.get("canonical_url", ""),
            title,
            text,
            item.get("full_text", "") or "",
            json.dumps(item.get("authors", []), ensure_ascii=False),
            json.dumps(item.get("tags", []), ensure_ascii=False),
            json.dumps(item.get("outbound_urls", []), ensure_ascii=False),
            json.dumps(metadata, ensure_ascii=False),
            json.dumps(metrics, ensure_ascii=False),
            item.get("published_at"),
            current,
            current,
            hashlib.sha256(text.encode("utf-8")).hexdigest(),
            fingerprint(title),
            item.get("status", "candidate"),
        )
        self.db.execute(
            """
            INSERT INTO items(
              id,source_id,source_type,external_id,canonical_url,title,text,full_text,
              authors_json,tags_json,links_json,metadata_json,metrics_json,published_at,
              first_seen_at,fetched_at,content_hash,fingerprint,status
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
              title=excluded.title,
              text=CASE WHEN length(excluded.text)>length(items.text) THEN excluded.text ELSE items.text END,
              full_text=CASE WHEN length(excluded.full_text)>length(items.full_text) THEN excluded.full_text ELSE items.full_text END,
              authors_json=excluded.authors_json,
              tags_json=excluded.tags_json,
              links_json=excluded.links_json,
              metadata_json=excluded.metadata_json,
              metrics_json=excluded.metrics_json,
              published_at=COALESCE(items.published_at, excluded.published_at),
              fetched_at=excluded.fetched_at,
              content_hash=excluded.content_hash
            """,
            values,
        )
        self.db.commit()
        return item_id

    def update_full_text(self, item_id: str, full_text: str) -> None:
        self.db.execute("UPDATE items SET full_text=?, fetched_at=? WHERE id=?", (full_text, now_iso(), item_id))
        self.db.commit()

    def items_since(self, since: str, until: str | None = None, *, item_ids: list[str] | None = None) -> list[dict]:
        if item_ids == []:
            return []
        query = "SELECT * FROM items WHERE COALESCE(published_at, first_seen_at) >= ?"
        params: list[str] = [since]
        if until:
            query += " AND COALESCE(published_at, first_seen_at) < ?"
            params.append(until)
        if item_ids is not None:
            query += " AND id IN (" + ",".join("?" for _ in item_ids) + ")"
            params.extend(item_ids)
        query += " ORDER BY COALESCE(published_at, first_seen_at) DESC"
        return [self._row(row) for row in self.db.execute(query, params).fetchall()]

    def all_items(self, since: str) -> list[dict]:
        return self.items_since(since)

    def save_score(self, item_id: str, scorer: str, payload: dict) -> None:
        self.db.execute(
            "INSERT INTO scores(item_id,scorer,payload_json,created_at) VALUES(?,?,?,?) "
            "ON CONFLICT(item_id,scorer) DO UPDATE SET payload_json=excluded.payload_json,created_at=excluded.created_at",
            (item_id, scorer, json.dumps(payload, ensure_ascii=False), now_iso()),
        )
        self.db.commit()

    def get_score(self, item_id: str, scorer: str) -> dict | None:
        row = self.db.execute("SELECT payload_json FROM scores WHERE item_id=? AND scorer=?", (item_id, scorer)).fetchone()
        return json.loads(row[0]) if row else None

    def save_issue(self, issue_id: str, period_start: str, period_end: str, payload: dict) -> None:
        self.db.execute(
            "INSERT OR REPLACE INTO issues(issue_id,period_start,period_end,payload_json,created_at) VALUES(?,?,?,?,?)",
            (issue_id, period_start, period_end, json.dumps(payload, ensure_ascii=False), now_iso()),
        )
        self.db.commit()

    def has_issue(self, issue_id: str) -> bool:
        return self.db.execute("SELECT 1 FROM issues WHERE issue_id=?", (issue_id,)).fetchone() is not None

    def save_collection(self, stats: dict) -> None:
        current = now_iso()
        self.db.execute(
            "INSERT INTO runs(run_id,kind,started_at,finished_at,status,stats_json) VALUES(?,?,?,?,?,?)",
            ("collect:" + current, "collect", current, current, "complete", json.dumps(stats, ensure_ascii=False)),
        )
        self.db.commit()

    def latest_collection_ids(self) -> list[str] | None:
        row = self.db.execute(
            "SELECT stats_json FROM runs WHERE kind='collect' AND status='complete' ORDER BY finished_at DESC LIMIT 1"
        ).fetchone()
        return json.loads(row[0]).get("item_ids", []) if row else None

    @staticmethod
    def _row(row: sqlite3.Row) -> dict:
        value = dict(row)
        for field in ("authors_json", "tags_json", "links_json", "metadata_json", "metrics_json"):
            target = field.removesuffix("_json")
            value[target] = json.loads(value.pop(field))
        return value
