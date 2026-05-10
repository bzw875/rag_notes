from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ScanChange:
    path: Path
    doc_id: str
    sha256: str
    mtime: int
    change_type: str  # added, modified, unchanged


def stable_doc_id(path: str) -> str:
    return hashlib.sha256(path.encode("utf-8")).hexdigest()[:24]


class IndexState:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                rel_path TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                mtime INTEGER NOT NULL
            )
            """
        )
        self.conn.commit()

    def all_rows(self) -> dict[str, tuple[str, str, int]]:
        rows = self.conn.execute("SELECT rel_path, doc_id, sha256, mtime FROM files").fetchall()
        return {r[0]: (r[1], r[2], r[3]) for r in rows}

    def upsert(self, rel_path: str, doc_id: str, sha256: str, mtime: int) -> None:
        self.conn.execute(
            """
            INSERT INTO files(rel_path, doc_id, sha256, mtime) VALUES (?, ?, ?, ?)
            ON CONFLICT(rel_path) DO UPDATE SET
                doc_id=excluded.doc_id,
                sha256=excluded.sha256,
                mtime=excluded.mtime
            """,
            (rel_path, doc_id, sha256, mtime),
        )
        self.conn.commit()

    def remove(self, rel_path: str) -> None:
        self.conn.execute("DELETE FROM files WHERE rel_path = ?", (rel_path,))
        self.conn.commit()

    def clear_all(self) -> None:
        self.conn.execute("DELETE FROM files")
        self.conn.commit()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_notes(notes_dir: str | Path, state: IndexState) -> tuple[list[ScanChange], list[tuple[str, str]]]:
    notes_path = Path(notes_dir)
    known = state.all_rows()
    seen: set[str] = set()
    changes: list[ScanChange] = []

    for file in sorted(notes_path.rglob("*")):
        if not file.is_file() or file.suffix.lower() not in {".md", ".mdx"}:
            continue
        rel_path = str(file.relative_to(notes_path))
        seen.add(rel_path)
        digest = file_sha256(file)
        mtime = int(file.stat().st_mtime)
        doc_id = stable_doc_id(rel_path)
        prev = known.get(rel_path)
        if prev is None:
            changes.append(ScanChange(file, doc_id, digest, mtime, "added"))
        elif prev[1] != digest:
            changes.append(ScanChange(file, doc_id, digest, mtime, "modified"))

    deleted: list[tuple[str, str]] = []
    for rel_path, (doc_id, _sha, _mtime) in known.items():
        if rel_path not in seen:
            deleted.append((rel_path, doc_id))

    return changes, deleted
