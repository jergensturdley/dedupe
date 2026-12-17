# dedupe

A duplicate file finder with a terminal UI, built on
[Textual](https://github.com/Textualize/textual). Scan a directory, review the
groups of identical files, then either trash the copies you don't need or
replace them with clones of the one you keep. Trashed files are moved, not
unlinked, and `dedupe --restore` brings back the most recent batch.

Detection is by content: group by size, sample the first and last 64 KiB, then
run a full BLAKE2b hash only on files that still match. Hashing is parallelized
across cores, and full hashes are cached in `~/.cache/dedupe/digests.sqlite`
(keyed by device, inode, size and mtime) so rescans skip unchanged files.
Symlinks are never followed or hashed.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/jergensturdley/dedupe.git
cd dedupe
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./dedupe
```

The `./dedupe` launcher picks up `.venv` automatically. For development, also
install `requirements-dev.txt` and run the tests:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/ -v
```

## Usage

```
dedupe [PATH ...]           TUI (defaults to the current directory)
dedupe --scan [PATH ...]    print a report; read-only
dedupe --json [PATH ...]    the same report as JSON
dedupe --restore            restore the most recent trash batch
dedupe --empty-trash        permanently delete trashed files
  --older-than DAYS         ...only batches older than DAYS
dedupe --keep STRATEGY      shortest | oldest | newest (default: shortest)
dedupe --prefer DIR         keep copies under DIR first (repeatable, earlier wins)
dedupe --exclude PATTERN    skip names or relative paths, e.g. node_modules (repeatable)
dedupe --sort ORDER         waste | name (default: waste)
dedupe --min-size N         ignore files smaller than N bytes
dedupe --link-mode MODE     clone | hardlink, used by "Link marked" (default: clone)
dedupe --no-cache           do not read or write the digest cache
```

Several paths scan as one set, so duplicates across folders or drives are
grouped together. Nested paths are only walked once.

Every action has both a button and a key. The buttons cover the common
operations: mark, keep this, open (platform default app), reveal (file
manager), copy path, info, preview, filter, delete marked, link marked, trash.
The keys: `space` mark, `a` select all in group, `d` delete marked, `l` link
marked, `r` rescan, `s`
re-sort, `g` cycle keeper strategy, `f` jump to the filter box, `v` open the
trash browser, `o`/`c`/`i`/`p` open, copy path, info, preview, `t` tools,
`q` quit.

The trash browser lists every deleted batch with its files, shows how much
space the trash holds, restores any batch (or the latest), and empties the
trash (`e`); the main view rescans after a restore.

### Link instead of delete

"Link marked" replaces each marked copy with a link to its keeper, so every
path keeps working and the space is still freed:

- `clone` (default): a copy-on-write clone (APFS `clonefile`, Linux reflink on
  Btrfs/XFS). Copies stay independent and keep their own timestamps. If the
  filesystem can't clone, the file is left untouched. Existing clones can't be
  told apart from real copies, so they still show up in later scans.
- `hardlink`: all paths become one file. Editing one in place changes all of
  them, so use this only for files nobody edits.

## Safety

- Deleted files are moved, never unlinked, until you empty the trash. Each
  batch has a manifest in `~/.dedupe_trash/<batch>/` recording every original
  path. Files on another volume go to `<volume>/.dedupe_trash/<batch>/`, so
  deleting from an external drive is a rename, not a copy onto your home disk.
- Space is freed only when the trash is emptied (`--empty-trash` or `e` in the
  trash browser).
- Before moving anything, each marked file and its keeper are re-checked
  against the scan (size, mtime, inode). Anything that changed is skipped.
- Hardlinks to the same inode are not reported as duplicates.
- Restore never overwrites: if the original path is taken again, that file
  stays in the trash batch.
- `--scan` is read-only.
- `unzip` and `arclist` reject path traversal and absolute paths in archives.

## File tools

The same launcher carries a set of small file tools as subcommands:

| Command | Description |
| --- | --- |
| `dedupe zip` | Create a zip archive |
| `dedupe unzip` | Extract a zip or tar archive |
| `dedupe arclist` | List archive contents, including nested archives |
| `dedupe backup` | Copy a tree with exclusions |
| `dedupe compare` | List added, removed and changed files between two trees |
| `dedupe treesize` | Show cumulative sizes of subfolders |
| `dedupe office` | Search text inside docx/xlsx/pptx/odt/ods files |
| `dedupe detab` | Replace tabs with spaces (skips binary files) |
| `dedupe crlf` | Convert line endings (lf/crlf) |
| `dedupe checksum` | Write a checksum list (md5/sha256/...) |
| `dedupe verify` | Verify a checksum list |
| `dedupe serve` | Share a file or folder over HTTP with a QR link |

Each takes `--help` for its options. The share server accepts a password via
`--password`, `--auth` (randomly generated), or the `DEDUPE_SHARE_PASSWORD`
environment variable.

## Out of scope

Secure delete, file split/join, two-way folder sync, and near-duplicate
image/audio detection. The first three work against the trash-first model or
duplicate the existing `backup`/`compare` tools; the last would pull in heavy
ML dependencies.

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
tests/          TUI tests (pytest)
docs/           screenshots
```

## License

[MIT](LICENSE)
