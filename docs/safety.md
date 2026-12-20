# Safety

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

## Out of scope

Secure delete, file split/join, two-way folder sync, and near-duplicate
image/audio detection. The first three work against the trash-first model or
duplicate the existing `backup`/`compare` tools; the last would pull in heavy
ML dependencies.
