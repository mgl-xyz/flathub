#!/usr/bin/env python3
"""Build a tiny synthetic .deb and exercise the real apply_extra in bwrap."""
from __future__ import annotations

import io
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def add_bytes(archive: tarfile.TarFile, name: str, data: bytes, mode: int = 0o644) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = mode
    archive.addfile(info, io.BytesIO(data))


def make_deb(destination: Path) -> Path:
    with tempfile.TemporaryDirectory(prefix="cursor-deb-fixture-") as td:
        work = Path(td)
        (work / "debian-binary").write_text("2.0\n", encoding="ascii")

        with tarfile.open(work / "control.tar.gz", "w:gz") as control:
            add_bytes(control, "./control", b"Package: cursor\nVersion: 0.0.0-test\nArchitecture: amd64\n")

        with tarfile.open(work / "data.tar.xz", "w:xz") as data:
            add_bytes(data, "usr/share/applications/cursor.desktop",
                      b"[Desktop Entry]\nType=Application\nName=Cursor\nExec=/usr/share/cursor/cursor %F\n")
            add_bytes(data, "usr/share/cursor/cursor", b"#!/bin/sh\nexit 0\n", 0o755)
            add_bytes(data, "usr/share/cursor/resources/app/package.json", b'{"name":"cursor"}')

        deb = destination / "cursor-fixture.deb"
        subprocess.run(
            ["ar", "cr", str(deb), "debian-binary", "control.tar.gz", "data.tar.xz"],
            cwd=work,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return deb


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="cursor-apply-extra-test-") as td:
        deb = make_deb(Path(td))
        subprocess.run(
            ["bash", str(ROOT / "scripts/test-apply-extra.sh"),
             str(ROOT / "apps/com.cursor.Cursor"), "cursor.deb", str(deb)],
            check=True,
        )
    print("synthetic .deb apply_extra integration test passed")


if __name__ == "__main__":
    main()
