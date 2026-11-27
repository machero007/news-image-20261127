#!/usr/bin/env python3
"""Entry point for make.fun news-image-20261127.

Copies the bundled entry.png to /output/entry.png so the make.fun runner
can find it. Standard library only; no network access.
"""

import hashlib
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
DST_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
DST = os.path.join(DST_DIR, "entry.png")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if os.path.abspath(SRC) == os.path.abspath(DST):
        print("source and destination are the same file; nothing to copy")
        return
    os.makedirs(DST_DIR, exist_ok=True)
    shutil.copyfile(SRC, DST)
    assert _sha256(SRC) == _sha256(DST), "copied file hash mismatch"
    print("copied %s -> %s (sha256 %s)" % (SRC, DST, _sha256(DST)))


if __name__ == "__main__":
    main()
