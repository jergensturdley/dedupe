"""Regression tests for data-safety fixes."""

from __future__ import annotations

import argparse
import http.client
import http.server
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dedupe as dedupe_mod
from dtools import server, textops


def _trash(tmp_path, monkeypatch) -> Path:
    trash = tmp_path / "trash"
    monkeypatch.setattr(dedupe_mod, "TRASH_ROOT", trash)
    return trash


def test_restore_keeps_file_when_original_path_is_taken(tmp_path, monkeypatch):
    trash = _trash(tmp_path, monkeypatch)
    target = tmp_path / "a.txt"
    target.write_text("precious")
    dedupe_mod.trash_files([target])
    target.write_text("new")
    manifest = next(trash.glob("*/manifest.json"))

    assert dedupe_mod.restore_batch(manifest) == 0
    assert target.read_text() == "new"
    assert (manifest.parent / "a.txt").read_text() == "precious"
    assert manifest.exists()


def test_restore_last_batch_ignores_corrupt_manifest(tmp_path, monkeypatch):
    trash = _trash(tmp_path, monkeypatch)
    target = tmp_path / "a.txt"
    target.write_text("x")
    dedupe_mod.trash_files([target])
    bad = trash / "zzzz-corrupt"
    bad.mkdir()
    (bad / "manifest.json").write_text("{")

    assert dedupe_mod.restore_last_batch() == 1
    assert target.exists()


def test_hardlinks_are_not_duplicates(tmp_path, monkeypatch):
    _trash(tmp_path, monkeypatch)
    (tmp_path / "x").write_bytes(b"z" * 5000)
    os.link(tmp_path / "x", tmp_path / "y")
    assert dedupe_mod.scan(tmp_path).groups == []


def test_scan_skips_trash_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(dedupe_mod, "TRASH_ROOT", tmp_path / ".dedupe_trash")
    (tmp_path / "keep.bin").write_bytes(b"q" * 5000)
    (tmp_path / "dup.bin").write_bytes(b"q" * 5000)
    dedupe_mod.trash_files([tmp_path / "dup.bin"])
    assert dedupe_mod.scan(tmp_path).groups == []


def test_verify_before_trash_skips_when_keeper_changed(tmp_path, monkeypatch):
    _trash(tmp_path, monkeypatch)
    for name in ("a", "b", "c"):
        (tmp_path / name).write_bytes(b"d" * 4000)
    groups = dedupe_mod.scan(tmp_path).groups
    group = groups[0]
    victims = [p for p in group.files if p != group.keeper]

    safe, stale = dedupe_mod.verify_before_trash(groups, victims)
    assert sorted(safe) == sorted(victims) and stale == []

    group.keeper.unlink()
    safe, stale = dedupe_mod.verify_before_trash(groups, victims)
    assert safe == [] and sorted(stale) == sorted(victims)


def test_trash_files_returns_only_moved(tmp_path, monkeypatch):
    trash = _trash(tmp_path, monkeypatch)
    real = tmp_path / "real.txt"
    real.write_text("x")
    moved = dedupe_mod.trash_files([real, tmp_path / "missing.txt"])
    assert moved == [real]
    manifest = next(trash.glob("*/manifest.json"))
    assert [e["stored"] for e in dedupe_mod.json.loads(manifest.read_text())["entries"]] == ["real.txt"]


def test_textops_in_place_keeps_bytes_and_mode(tmp_path):
    script = tmp_path / "s.sh"
    script.write_bytes(b"#!/bin/sh\n\techo caf\xe9\r\n")
    script.chmod(0o755)
    textops.cmd_detab(argparse.Namespace(paths=[str(script)], tabs=2, in_place=True))
    textops.cmd_crlf(argparse.Namespace(paths=[str(script)], to="lf", in_place=True))
    assert script.read_bytes() == b"#!/bin/sh\n  echo caf\xe9\n"
    assert script.stat().st_mode & 0o777 == 0o755


def test_serve_refuses_symlink_escape(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "ok.txt").write_text("ok")
    secret = tmp_path / "secret.txt"
    secret.write_text("secret")
    (shared / "leak.txt").symlink_to(secret)

    handler = server.build_handler(shared)
    handler.func.log_message = lambda *a: None
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        def get(path: str) -> int:
            conn = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1])
            conn.request("GET", path)
            return conn.getresponse().status

        assert get("/ok.txt") == 200
        assert get("/leak.txt") == 404
    finally:
        httpd.shutdown()
        httpd.server_close()
