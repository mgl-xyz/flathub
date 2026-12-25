#!/usr/bin/env python3
"""Adversarial tests for the Cursor extra-data tar extractor."""
from __future__ import annotations

import io
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = ROOT / "apps/com.cursor.Cursor/extract-data-tar.py"


def add_file(archive: tarfile.TarFile, name: str, data: bytes = b"payload") -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    archive.addfile(info, io.BytesIO(data))


def run_case(name: str, entries: list[tuple[str, str, str | bytes]]) -> tuple[int, Path, tempfile.TemporaryDirectory]:
    tmp = tempfile.TemporaryDirectory(prefix="flatpak-safe-extract-")
    root = Path(tmp.name)
    archive_path = root / "data.tar"
    destination = root / "stage"
    destination.mkdir()
    with tarfile.open(archive_path, "w") as archive:
        for kind, member_name, value in entries:
            if kind == "file":
                add_file(archive, member_name, value if isinstance(value, bytes) else value.encode())
            elif kind == "symlink":
                info = tarfile.TarInfo(member_name)
                info.type = tarfile.SYMTYPE
                info.linkname = str(value)
                archive.addfile(info)
            elif kind == "device":
                info = tarfile.TarInfo(member_name)
                info.type = tarfile.CHRTYPE
                info.devmajor = 1
                info.devminor = 3
                archive.addfile(info)
    result = subprocess.run(
        [sys.executable, str(EXTRACTOR), str(archive_path), str(destination)],
        text=True,
        capture_output=True,
        check=False,
    )
    return result.returncode, destination, tmp


def expect_rejected(name: str, entries: list[tuple[str, str, str | bytes]]) -> None:
    code, destination, tmp = run_case(name, entries)
    if code == 0:
        raise AssertionError(f"{name}: malicious archive unexpectedly extracted")
    if any(destination.iterdir()):
        raise AssertionError(f"{name}: extractor wrote files before rejecting the archive")
    tmp.cleanup()


def main() -> None:
    code, destination, tmp = run_case(
        "safe",
        [
            ("file", "usr/share/cursor/resources/app/package.json", b'{"name":"cursor"}'),
            ("symlink", "usr/share/cursor/resources/current", "app"),
        ],
    )
    if code != 0:
        raise AssertionError(f"safe archive rejected: {code}")
    if not (destination / "usr/share/cursor/resources/app/package.json").is_file():
        raise AssertionError("safe archive did not extract its regular file")
    if not (destination / "usr/share/cursor/resources/current").is_symlink():
        raise AssertionError("safe relative symlink was not preserved")
    tmp.cleanup()

    expect_rejected("parent traversal", [("file", "../escaped", b"no")])
    expect_rejected("absolute path", [("file", "/tmp/escaped", b"no")])
    expect_rejected("symlink escape", [("symlink", "usr/share/cursor/out", "../../../../tmp/outside")])
    expect_rejected("special device", [("device", "dev/fake", "")])
    expect_rejected(
        "duplicate member",
        [("file", "usr/share/cursor/a", b"one"), ("file", "usr/share/cursor/a", b"two")],
    )
    print("safe extraction tests passed")


if __name__ == "__main__":
    main()
