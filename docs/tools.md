# File tools

The same launcher carries a set of small file tools as subcommands. They are
also on the Tools screen in the TUI (`t`), which runs them and shows the
output.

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

Each takes `--help` for its options.

## Sharing over HTTP

`dedupe serve [PATH]` listens on `0.0.0.0:8000` by default (`--host`,
`--port`). It accepts a password via `--password`, `--auth` (randomly
generated), or the `DEDUPE_SHARE_PASSWORD` environment variable. `--png FILE`
saves the QR code as an image.
