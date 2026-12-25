#!/usr/bin/env python3
"""Build synthetic Debian payloads and exercise each real apply_extra script."""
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


def make_deb(
    destination: Path,
    filename: str,
    desktop_path: str,
    exec_line: str,
    binary_path: str,
) -> Path:
    with tempfile.TemporaryDirectory(prefix="flatpak-deb-fixture-") as td:
        work = Path(td)
        (work / "debian-binary").write_text("2.0\n", encoding="ascii")

        with tarfile.open(work / "control.tar.gz", "w:gz") as control:
            add_bytes(control, "./control", b"Package: fixture\nVersion: 0.0.0-test\nArchitecture: amd64\n")

        with tarfile.open(work / "data.tar.xz", "w:xz") as data:
            add_bytes(
                data,
                desktop_path,
                (
                    "[Desktop Entry]\nType=Application\nName=Fixture\n"
                    f"Exec={exec_line}\n"
                ).encode(),
            )
            add_bytes(data, binary_path, b"#!/bin/sh\nexit 0\n", 0o755)
            app_dir = str(Path(binary_path).parent)
            add_bytes(data, f"{app_dir}/resources/app/package.json", b'{"name":"fixture"}')

        deb = destination / filename
        subprocess.run(
            ["ar", "cr", str(deb), "debian-binary", "control.tar.gz", "data.tar.xz"],
            cwd=work,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return deb


def run_case(app_id: str, filename: str, desktop_path: str, exec_line: str, binary_path: str) -> None:
    with tempfile.TemporaryDirectory(prefix=f"{app_id}-apply-extra-") as td:
        deb = make_deb(Path(td), filename, desktop_path, exec_line, binary_path)
        subprocess.run(
            [
                "bash",
                str(ROOT / "scripts/test-apply-extra.sh"),
                str(ROOT / f"apps/{app_id}"),
                filename,
                str(deb),
            ],
            check=True,
            timeout=300,
        )


def main() -> None:
    run_case(
        "com.cursor.Cursor",
        "cursor.deb",
        "usr/share/applications/cursor.desktop",
        "/usr/share/cursor/cursor %F",
        "usr/share/cursor/cursor",
    )
    run_case(
        "com.qoder.ide",
        "qoder-ide.deb",
        "usr/share/applications/qoder.desktop",
        '"/usr/share/qoder-ide/qoder-ide" %F',
        "usr/share/qoder-ide/qoder-ide",
    )
    print("Cursor and Qoder synthetic .deb apply_extra integration tests passed")


if __name__ == "__main__":
    main()
