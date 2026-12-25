import sqlite3

import pytest

from evidenceguard.storage import Catalog


def test_catalog(tmp_path):
    db = Catalog(tmp_path)
    db.register(dict(id="a", name="x.png", size=8, sha256="abc", width=2, height=4, mode="L"))
    key = db.create({"kind": "analysis"}, ["a", "a"])
    assert db.run(key)["status"] == "queued"
    db.start(key)
    folder = db.runs / key / "nested"
    folder.mkdir(parents=True)
    file = folder / "data.json"
    file.write_bytes(b"{}")
    db.finish(key, {"ok": True})
    reopened = Catalog(tmp_path)
    reopened.recover()
    assert reopened.run(key)["summary"] == {"ok": True}
    assert reopened.artifact(key, "nested/data.json") == file
    assert reopened.history(True, 5, 0)[0]["id"] == "a"
    assert reopened.history(False, 5, 1) == []
    with pytest.raises(KeyError):
        reopened.artifact(key, "../catalog.sqlite3")
    with pytest.raises(ValueError):
        reopened.start(key)


def test_atomic_and_interrupted(tmp_path):
    db = Catalog(tmp_path)
    with pytest.raises(sqlite3.IntegrityError):
        db.create({"kind": "jpeg"}, ["unknown"])
    assert db.history(False, 5, 0) == []
    a, b, c = [db.create({"kind": "jpeg"}, []) for _ in range(3)]
    db.start(a)
    db.start(c)
    db.finish(c, error="bad input")
    db.recover()
    assert all(db.run(k)["status"] == "failed" for k in (a, b, c))
    assert db.run(c)["error"] == "bad input"
    with pytest.raises(KeyError):
        db.image("unknown")


def test_exclusive_owner(tmp_path):
    first = Catalog(tmp_path)
    second = Catalog(tmp_path)
    with first.ownership():
        with pytest.raises(RuntimeError):
            with second.ownership():
                pytest.fail("Second owner entered")
    with second.ownership():
        second.recover()
