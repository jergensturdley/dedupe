"""Tests for trash management, linking, the digest cache and scan options."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from textual.widgets import Button

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dedupe as dedupe_mod
from dedupe import DedupeApp, scan

BIG = 300 * 1024  # above the sampling size, so these files reach the hash phase


def _trash(tmp_path, monkeypatch) -> Path:
    trash = tmp_path / "trash"
    monkeypatch.setattr(dedupe_mod, "TRASH_ROOT", trash)
    return trash


def _write(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


# -- trash management ----------------------------------------------------- #


def test_empty_trash_respects_age(tmp_path, monkeypatch):
    trash = _trash(tmp_path, monkeypatch)
    old = _write(tmp_path / "old.txt", b"o" * 100)
    new = _write(tmp_path / "new.txt", b"n" * 50)
    dedupe_mod.trash_files([old])
    old_manifest = next(trash.glob("*/manifest.json"))
    data = json.loads(old_manifest.read_text())
    data["created"] = (datetime.now() - timedelta(days=40)).isoformat(timespec="seconds")
    old_manifest.write_text(json.dumps(data))
    dedupe_mod.trash_files([new])

    assert dedupe_mod.trash_usage() == (2, 150)
    assert dedupe_mod.empty_trash(older_than_days=30) == (1, 100)
    assert not old_manifest.parent.exists()
    assert dedupe_mod.empty_trash() == (1, 50)
    assert dedupe_mod.trash_batches() == []


def test_volume_storage_restore_and_empty(tmp_path, monkeypatch):
    """Files stored outside the batch (per-volume trash) restore and empty."""
    _trash(tmp_path, monkeypatch)

    def fake_storage(original, batch, by_device):
        folder = tmp_path / "vol" / dedupe_mod.TRASH_NAME / batch.name
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    monkeypatch.setattr(dedupe_mod, "_storage_dir", fake_storage)
    one = _write(tmp_path / "data" / "one.bin", b"1" * 10)
    two = _write(tmp_path / "data" / "two.bin", b"2" * 20)

    dedupe_mod.trash_files([one])
    (manifest, data), = dedupe_mod.trash_batches()
    assert Path(data["entries"][0]["stored"]).is_absolute()
    assert dedupe_mod.restore_batch(manifest) == 1
    assert one.read_bytes() == b"1" * 10
    assert not (tmp_path / "vol" / dedupe_mod.TRASH_NAME / manifest.parent.name).exists()

    dedupe_mod.trash_files([two])
    assert dedupe_mod.empty_trash() == (1, 20)
    assert not any((tmp_path / "vol" / dedupe_mod.TRASH_NAME).iterdir())


def test_stored_path_ignores_paths_outside_trash(tmp_path):
    manifest = tmp_path / dedupe_mod.TRASH_NAME / "batch-1" / "manifest.json"
    assert (
        dedupe_mod._stored_path(manifest, {"stored": "/etc/passwd"})
        == manifest.parent / "passwd"
    )
    assert (
        dedupe_mod._stored_path(manifest, {"stored": "../../x"})
        == manifest.parent / "x"
    )
    elsewhere = f"/Volumes/X/{dedupe_mod.TRASH_NAME}/batch-1/a.bin"
    assert dedupe_mod._stored_path(manifest, {"stored": elsewhere}) == Path(elsewhere)


# -- link instead of delete ------------------------------------------------ #


def test_link_files_hardlink(tmp_path):
    keeper = _write(tmp_path / "keeper", b"k" * 1000)
    dup = _write(tmp_path / "dup", b"k" * 1000)
    assert dedupe_mod.link_files([(dup, keeper)], "hardlink") == [dup]
    assert os.stat(dup).st_ino == os.stat(keeper).st_ino
    assert scan(tmp_path).groups == []


def test_link_files_clone_keeps_metadata(tmp_path):
    keeper = _write(tmp_path / "keeper", b"c" * 1000)
    dup = _write(tmp_path / "dup", b"c" * 1000)
    os.utime(dup, (1_000_000, 1_000_000))
    try:
        dedupe_mod.clone_file(keeper, tmp_path / "probe")
    except OSError:
        pytest.skip("filesystem has no clone support")
    assert dedupe_mod.link_files([(dup, keeper)], "clone") == [dup]
    assert dup.read_bytes() == keeper.read_bytes()
    assert os.stat(dup).st_ino != os.stat(keeper).st_ino
    assert dup.stat().st_mtime == 1_000_000


def test_link_files_leaves_duplicate_on_failure(tmp_path):
    dup = _write(tmp_path / "dup", b"z" * 10)
    assert dedupe_mod.link_files([(dup, tmp_path / "missing")], "hardlink") == []
    assert dup.read_bytes() == b"z" * 10
    assert sorted(p.name for p in tmp_path.iterdir()) == ["dup"]


# -- digest cache ---------------------------------------------------------- #


def test_cache_skips_rehash_and_notices_changes(tmp_path, monkeypatch):
    root = tmp_path / "data"
    a = _write(root / "a.bin", b"a" * BIG)
    _write(root / "b.bin", b"a" * BIG)
    cache = tmp_path / "cache.sqlite"
    hashed: list[str] = []
    real = dedupe_mod.digest_file

    def counting(path, cancel=None):
        hashed.append(str(path))
        return real(path, cancel)

    monkeypatch.setattr(dedupe_mod, "digest_file", counting)

    assert len(scan(root, cache_path=cache).groups) == 1
    assert len(hashed) == 2
    hashed.clear()
    assert len(scan(root, cache_path=cache).groups) == 1
    assert hashed == []

    # Same size and sampled ends, different middle: must be re-hashed.
    data = bytearray(b"a" * BIG)
    data[BIG // 2] = ord("x")
    a.write_bytes(bytes(data))
    os.utime(a, ns=(1, 1))
    assert scan(root, cache_path=cache).groups == []
    assert hashed == [str(a)]


# -- scan options ---------------------------------------------------------- #


def test_exclude_multi_root_and_prefer(tmp_path):
    left = _write(tmp_path / "left" / "x.txt", b"same" * 100)
    right = _write(tmp_path / "right" / "deep" / "x.txt", b"same" * 100)
    _write(tmp_path / "left" / "node_modules" / "x.txt", b"same" * 100)

    result = scan(
        [tmp_path / "left", tmp_path / "right", tmp_path / "left" / "node_modules"],
        exclude=["node_modules"],
        prefer=[tmp_path / "right"],
    )
    assert result.roots == [tmp_path / "left", tmp_path / "right"]
    (group,) = result.groups
    assert sorted(group.files) == sorted([left, right])
    assert group.keeper == right


def test_json_report(tmp_path, capsys):
    _write(tmp_path / "a", b"j" * 100)
    _write(tmp_path / "b", b"j" * 100)
    assert dedupe_mod.main(["--json", "--no-cache", str(tmp_path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["roots"] == [str(tmp_path.resolve())]
    assert report["reclaimable"] == 100
    assert len(report["groups"][0]["files"]) == 2


# -- TUI ------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_tui_link_marked(tmp_path, monkeypatch):
    _trash(tmp_path, monkeypatch)
    root = tmp_path / "data"
    _write(root / "a.bin", b"l" * 5000)
    _write(root / "b.bin", b"l" * 5000)
    app = DedupeApp(root, "shortest", "waste", 0, link_mode="hardlink")
    async with app.run_test() as pilot:
        for _ in range(50):
            await pilot.pause(0.1)
            if app.groups:
                break
        app.query_one("#btn-select-all").press()
        await pilot.pause()
        app.query_one("#btn-link").press()
        await pilot.pause()
        app.screen.query_one("#confirm", Button).press()
        for _ in range(50):
            await pilot.pause(0.1)
            if not app.groups:
                break
        assert app.groups == []
    assert os.stat(root / "a.bin").st_ino == os.stat(root / "b.bin").st_ino


@pytest.mark.asyncio
async def test_tui_trash_screen_empties(tmp_path, monkeypatch):
    trash = _trash(tmp_path, monkeypatch)
    root = tmp_path / "data"
    dedupe_mod.trash_files([_write(root / "gone.bin", b"g" * 1234)])
    app = DedupeApp(root, "shortest", "waste", 0)
    async with app.run_test() as pilot:
        app.action_trash()
        await pilot.pause(0.3)
        assert "1.2 KB held" in str(app.screen.query_one("#trash-title").render())
        app.screen.query_one("#empty", Button).press()
        await pilot.pause(0.2)
        app.screen.query_one("#confirm", Button).press()
        for _ in range(30):
            await pilot.pause(0.1)
            if not list(trash.glob("*/manifest.json")):
                break
    assert not list(trash.glob("*/manifest.json"))
