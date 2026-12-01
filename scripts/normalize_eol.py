"""Normalize CRLF -> LF for source files so text edits match exactly.

Safe because git core.autocrlf=true stores LF anyway.
"""
from __future__ import annotations

import sys
from pathlib import Path

targets = sys.argv[1:]
for raw in targets:
    p = Path(raw)
    data = p.read_bytes()
    if b"\r\n" in data:
        p.write_bytes(data.replace(b"\r\n", b"\n"))
        print("normalized", p)
    else:
        print("already LF", p)
