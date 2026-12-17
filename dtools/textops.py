"""Tab removal and line-ending conversion for text files."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from .common import is_binary


def _write_result(path: Path, data: bytes, in_place: bool) -> None:
    if not in_place:
        sys.stdout.buffer.write(data)
        return
    temp = path.with_name(path.name + ".dedupe-tmp")
    temp.write_bytes(data)
    shutil.copymode(path, temp)
    os.replace(temp, path)


def _process(paths: list[str], transform, in_place: bool) -> int:
    for raw in paths:
        path = Path(raw).expanduser().resolve()
        if not path.is_file():
            print(f"textops: no such file: {path}", file=sys.stderr)
            return 1
        data = path.read_bytes()
        if is_binary(data):
            print(f"skip binary file: {path}")
            continue
        # Work on bytes so non-UTF-8 text (latin-1, cp1252) survives untouched.
        result = transform(data)
        if result != data:
            _write_result(path, result, in_place)
    return 0


def cmd_detab(args) -> int:
    width = max(1, args.tabs)
    return _process(args.paths, lambda data: data.replace(b"\t", b" " * width), args.in_place)


def _convert(data: bytes, target: str) -> bytes:
    normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if target == "crlf":
        return normalized.replace(b"\n", b"\r\n")
    return normalized


def cmd_crlf(args) -> int:
    if args.to not in ("lf", "crlf"):
        print(f"crlf: invalid target: {args.to}", file=sys.stderr)
        return 1
    return _process(args.paths, lambda data: _convert(data, args.to), args.in_place)
