# Usage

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
dedupe --version            print the version
```

Several paths scan as one set, so duplicates across folders or drives are
grouped together. Nested paths are only walked once.

## How duplicates are found

Detection is by content: group by size, sample the first and last 64 KiB, then
run a full BLAKE2b hash only on files that still match. Hashing runs in a
thread pool, and full hashes are cached in `~/.cache/dedupe/digests.sqlite`
(or `$XDG_CACHE_HOME/dedupe/`), keyed by device, inode, size and mtime, so
rescans skip unchanged files. Symlinks are never followed or hashed.

## Main screen

Every action has both a button and a key. The buttons cover the common
operations: mark, keep this, open (platform default app), reveal (file
manager), copy path, info, preview, filter, delete marked, link marked, trash.

| Key | Action |
| --- | --- |
| `space` | mark or unmark the selected file |
| `a` | select all copies in the group |
| `d` | delete marked (moves them to the trash) |
| `l` | link marked (see below) |
| `r` | rescan |
| `s` | re-sort groups |
| `g` | cycle keeper strategy |
| `f` | jump to the filter box |
| `o` / `c` / `i` / `p` | open, copy path, info, preview |
| `v` | trash browser |
| `t` | tools screen |
| `q` | quit |

## Trash browser

Lists every deleted batch with its files and shows how much space the trash
holds.

| Key | Action |
| --- | --- |
| `r` | restore the selected batch |
| `l` | restore the latest batch |
| `e` | empty the trash |
| `F5` | refresh |
| `escape` | back |

The main view rescans after a restore.

## Link instead of delete

"Link marked" replaces each marked copy with a link to its keeper, so every
path keeps working and the space is still freed:

- `clone` (default): a copy-on-write clone (APFS `clonefile`, Linux reflink on
  Btrfs/XFS). Copies stay independent and keep their own timestamps. If the
  filesystem can't clone, the file is left untouched. Existing clones can't be
  told apart from real copies, so they still show up in later scans.
- `hardlink`: all paths become one file. Editing one in place changes all of
  them, so use this only for files nobody edits.
