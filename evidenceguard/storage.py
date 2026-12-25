"""SQLite catalog for the single-process local API."""

from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from typing import Iterator
from uuid import uuid4


class Catalog:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.images = self.root / "images"
        self.runs = self.root / "runs"
        self.images.mkdir(parents=True, exist_ok=True)
        self.runs.mkdir(exist_ok=True)
        with self.connect() as db:
            if db.execute("PRAGMA user_version").fetchone()[0] not in (0, 1):
                raise RuntimeError("Unsupported catalog version")
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS images(
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, size INTEGER NOT NULL,
                    sha256 TEXT NOT NULL, width INTEGER, height INTEGER, mode TEXT,
                    created TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS runs(
                    id TEXT PRIMARY KEY, kind TEXT NOT NULL, request TEXT NOT NULL,
                    status TEXT CHECK(status IN ('queued','running','completed','failed')),
                    summary TEXT, error TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
                    started TEXT, finished TEXT);
                CREATE TABLE IF NOT EXISTS inputs(
                    run_id TEXT REFERENCES runs(id), image_id TEXT REFERENCES images(id),
                    PRIMARY KEY(run_id,image_id));
                CREATE TABLE IF NOT EXISTS artifacts(
                    run_id TEXT REFERENCES runs(id), name TEXT, size INTEGER NOT NULL,
                    PRIMARY KEY(run_id,name));
                PRAGMA user_version=1;
            """)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.root / "catalog.sqlite3", timeout=10)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @contextmanager
    def ownership(self) -> Iterator[None]:
        """Acquire a process lifetime lock without blocking catalog readers."""
        lock = sqlite3.connect(self.root / "service-lock.sqlite3", timeout=0)
        try:
            try:
                lock.execute("BEGIN EXCLUSIVE")
            except sqlite3.OperationalError as exc:
                raise RuntimeError("Cannot acquire exclusive API data directory lock") from exc
            yield
        finally:
            lock.close()

    def recover(self) -> None:
        with self.connect() as db:
            db.execute("""UPDATE runs SET status='failed', error='Interrupted before completion',
                       finished=CURRENT_TIMESTAMP WHERE status IN ('running','queued')""")

    def register(self, image: dict) -> None:
        with self.connect() as db:
            db.execute("""INSERT INTO images(id,name,size,sha256,width,height,mode)
                       VALUES(:id,:name,:size,:sha256,:width,:height,:mode)""", image)

    def image(self, key: str) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT * FROM images WHERE id=?", (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            return dict(row)

    def create(self, request: dict, ids: list[str]) -> str:
        key = uuid4().hex
        with self.connect() as db:
            db.execute("INSERT INTO runs(id,kind,request,status) VALUES(?,?,?,'queued')",
                       (key, request["kind"], json.dumps(request, allow_nan=False)))
            db.executemany("INSERT INTO inputs VALUES(?,?)", [(key, i) for i in set(ids)])
        return key

    def start(self, key: str) -> None:
        with self.connect() as db:
            if not db.execute("""UPDATE runs SET status='running', started=CURRENT_TIMESTAMP
                               WHERE id=? AND status='queued'""", (key,)).rowcount:
                raise ValueError("Run is not queued")

    def finish(self, key: str, summary: dict | None = None, error: str | None = None) -> None:
        with self.connect() as db:
            if not db.execute("""UPDATE runs SET status=?, summary=?, error=?, finished=CURRENT_TIMESTAMP
                               WHERE id=? AND status='running'""",
                              ("failed" if error else "completed", json.dumps(summary, allow_nan=False),
                               error, key)).rowcount:
                raise ValueError("Run is not running")
            if not error:
                folder = self.runs / key
                files = [(key, p.relative_to(folder).as_posix(), p.stat().st_size)
                         for p in folder.rglob("*") if p.is_file()]
                db.executemany("INSERT INTO artifacts VALUES(?,?,?)", files)

    def run(self, key: str) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT * FROM runs WHERE id=?", (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            data = dict(row)
            data["request"] = json.loads(data["request"])
            data["summary"] = json.loads(data["summary"] or "null")
            data["artifacts"] = [dict(r) for r in db.execute(
                "SELECT name,size FROM artifacts WHERE run_id=? ORDER BY name", (key,))]
            return data

    def history(self, images: bool, limit: int, offset: int) -> list[dict]:
        query = "SELECT * FROM images" if images else "SELECT id,kind,status,created,finished FROM runs"
        with self.connect() as db:
            return [dict(r) for r in db.execute(query + " ORDER BY rowid DESC LIMIT ? OFFSET ?",
                                               (limit, offset))]

    def artifact(self, key: str, name: str) -> Path:
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM artifacts WHERE run_id=? AND name=?",
                              (key, name)).fetchone():
                raise KeyError(name)
        folder = self.runs / key
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise KeyError(name)
        return path
