#!/usr/bin/env python3
"""Regenerate the README screenshots in docs/img/ from a throwaway demo folder.

Usage:
    python scripts/docs_screenshots.py [--root /tmp/demo] [--png]

Builds a small demo tree with real duplicate content under --root, points
HOME at a temp dir (so the trash and digest cache stay out of your home),
drives the TUI headless and saves SVG screenshots. With --png, renders each
SVG to PNG through Playwright's headless Chromium (pip install playwright).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs" / "img"
SIZE = (140, 36)


def build_demo(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root)
    files = {
        "Photos/2024/beach-001.jpg": b"\xff\xd8beach" * 40000,
        "Photos/2024/beach-002.jpg": b"\xff\xd8sunset" * 30000,
        "Photos/2024/mountain.jpg": b"\xff\xd8ridge" * 52000,
        "Photos/Imported/IMG_0412.jpg": b"\xff\xd8beach" * 40000,
        "Photos/Imported/IMG_0413.jpg": b"\xff\xd8sunset" * 30000,
        "Downloads/beach-001 (1).jpg": b"\xff\xd8beach" * 40000,
        "Downloads/installer-2.4.dmg": b"DMG0" * 900000,
        "Downloads/installer-2.4 (1).dmg": b"DMG0" * 900000,
        "Downloads/report-final.pdf": b"%PDF-1.7 report" * 9000,
        "Documents/Reports/report-final.pdf": b"%PDF-1.7 report" * 9000,
        "Documents/Reports/report-draft.pdf": b"%PDF-1.7 draft" * 7000,
        "Documents/notes.txt": b"Meeting notes\n" * 40,
        "Documents/Archive/notes.txt": b"Meeting notes\n" * 40,
        "Music/Album/01 - Intro.mp3": b"ID3intro" * 60000,
        "Music/Copies/01 - Intro.mp3": b"ID3intro" * 60000,
    }
    for rel, data in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


async def wait_for(pilot, condition, attempts: int = 100) -> None:
    for _ in range(attempts):
        await pilot.pause(0.1)
        if condition():
            return
    raise RuntimeError("timed out waiting for the UI")


async def shoot(root: Path) -> list[Path]:
    import dedupe
    from textual.widgets import Input

    shots: list[Path] = []

    def save(app, name: str) -> None:
        shots.append(Path(app.save_screenshot(filename=f"{name}.svg", path=str(OUT))))

    app = dedupe.DedupeApp(root, "shortest", "waste", 0)
    async with app.run_test(size=SIZE) as pilot:
        await wait_for(pilot, lambda: len(app.groups) >= 5 and app.current >= 0)
        app.query_one("#files").focus()
        app.file_index = 1
        await pilot.press("space")
        await pilot.pause(0.3)
        app.query_one("#btn-info").press()
        await pilot.pause(0.5)
        save(app, "main")

        await pilot.press("t")
        await pilot.pause(0.5)
        screen = app.screen
        names = [spec[0] for spec in screen.TOOL_SPECS]
        screen.query_one("#tool-list").index = names.index("checksum")
        await pilot.pause(0.3)
        args = screen.query_one("#args", Input)
        args.value = "Photos/Imported --algo sha256"
        args.focus()
        await pilot.press("enter")
        await pilot.pause(1.5)
        save(app, "tools")
    return shots


def to_png(svgs: list[Path]) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.environ.get("CHROME") or None,
        )
        page = browser.new_page(device_scale_factor=2)
        for svg in svgs:
            page.goto(svg.resolve().as_uri())
            box = page.locator("svg").bounding_box()
            page.set_viewport_size({"width": int(box["width"]) + 1, "height": int(box["height"]) + 1})
            page.locator("svg").screenshot(path=str(svg.with_suffix(".png")))
            svg.unlink()
        browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default="/tmp/demo", help="demo folder (rebuilt)")
    parser.add_argument("--png", action="store_true", help="render SVGs to PNG")
    args = parser.parse_args()

    root = Path(args.root)
    build_demo(root)
    os.environ["HOME"] = tempfile.mkdtemp(prefix="dedupe-home-")
    os.chdir(root)
    sys.path.insert(0, str(REPO))
    OUT.mkdir(parents=True, exist_ok=True)
    shots = asyncio.run(shoot(root))
    if args.png:
        to_png(shots)
    for shot in shots:
        print(shot.with_suffix(".png") if args.png else shot)
    return 0


if __name__ == "__main__":
    sys.exit(main())
