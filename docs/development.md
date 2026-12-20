# Development

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/ -v
```

## Layout

```
dedupe.py       TUI application and entry point
dedupe          launcher script (uses .venv if present)
dtools/         subcommand implementations
  archives.py   zip/unzip/arclist
  checksum.py   checksum/verify
  common.py     shared helpers (walking, hashing, formatting)
  compare.py    backup/compare/treesize
  office.py     office document text search
  server.py     HTTP share server with QR
  textops.py    detab/crlf
tests/          pytest suite (TUI, scanning, hardening)
scripts/        docs screenshot generator
docs/           documentation and screenshots
```

## Screenshots

`scripts/docs_screenshots.py` rebuilds `docs/img/` from a throwaway demo
folder (default `/tmp/demo`) with HOME pointed at a temp dir, so no real files
or paths appear. `--png` renders the SVGs through Playwright:

```bash
.venv/bin/pip install playwright && .venv/bin/playwright install chromium
.venv/bin/python scripts/docs_screenshots.py --png
```

Set `CHROME=/path/to/chrome` to use an installed Chrome instead.

## Releases

The version lives in `__version__` in `dedupe.py` (`dedupe --version`).
Releases are tagged `v<version>`.
