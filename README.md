# dedupe

Find duplicate files in a terminal UI, then trash or link the copies safely.

![Duplicate groups with a marked copy and file info](docs/img/main.png)

- **Content-based scan**: groups by size, samples, then full BLAKE2b hashes,
  with a digest cache so rescans are fast.
- **Mouse or keyboard**: every action has a button and a key; filter, preview,
  open, reveal and copy paths.
- **Trash first**: deletes move files to a trash with per-batch manifests;
  restore any batch or empty it later.
- **Link instead of delete**: replace copies with copy-on-write clones or
  hardlinks so every path keeps working.
- **File tools**: zip, unzip, backup, compare, treesize, checksum and verify,
  office text search, HTTP share with a QR link.
- **Headless mode**: `--scan` and `--json` reports for scripts.

![Tools screen running a checksum](docs/img/tools.png)

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/jergensturdley/dedupe.git
cd dedupe
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./dedupe ~/Downloads
```

The `./dedupe` launcher uses `.venv`. Run `./dedupe --help` for options and
`./dedupe <tool> --help` for each file tool.

## Docs

| Page | Scope |
| --- | --- |
| [Usage](docs/usage.md) | CLI options, keys, trash browser, link modes, how scanning works |
| [Safety](docs/safety.md) | What is moved, checked and never overwritten; out of scope |
| [File tools](docs/tools.md) | Subcommands and the HTTP share server |
| [Development](docs/development.md) | Tests, layout, screenshots, releases |

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/
```

## License

[MIT](LICENSE)
