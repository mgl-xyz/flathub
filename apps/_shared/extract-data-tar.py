#!/usr/bin/env python3
"""Safely extract a Debian data.tar archive into a fresh staging directory."""
from __future__ import annotations

import sys
import tarfile
from pathlib import Path, PurePosixPath


def reject(message: str) -> None:
    raise SystemExit(f"refusing unsafe Debian data archive: {message}")


def main() -> None:
    if len(sys.argv) != 3:
        reject("usage: extract-data-tar ARCHIVE DESTINATION")
    archive_path = Path(sys.argv[1])
    destination = Path(sys.argv[2]).resolve()

    if not archive_path.is_file():
        reject("archive file does not exist")
    if not destination.is_dir():
        reject("destination must be an existing directory")
    if any(destination.iterdir()):
        reject("destination must be empty")
    if not hasattr(tarfile, "data_filter"):
        reject("Python tarfile data_filter is required")

    try:
        with tarfile.open(archive_path, mode="r:*") as archive:
            members = archive.getmembers()
            if not members:
                reject("archive is empty")
            if len(members) > 250_000:
                reject("archive contains too many entries")

            seen: set[str] = set()
            total_regular_bytes = 0
            for member in members:
                raw_name = member.name
                if not raw_name or raw_name.startswith("/") or "\\" in raw_name:
                    reject(f"absolute, empty or backslash path: {raw_name!r}")
                parts = PurePosixPath(raw_name).parts
                if ".." in parts:
                    reject(f"parent traversal path: {raw_name!r}")
                normalized = PurePosixPath(raw_name).as_posix()
                if normalized in seen:
                    reject(f"duplicate archive path: {normalized!r}")
                seen.add(normalized)

                if not (member.isfile() or member.isdir() or member.issym() or member.islnk()):
                    reject(f"special file type is not allowed: {raw_name!r}")
                if member.isfile():
                    if member.size > 2 * 1024**3:
                        reject(f"single file exceeds 2 GiB: {raw_name!r}")
                    total_regular_bytes += member.size
                    if total_regular_bytes > 4 * 1024**3:
                        reject("unpacked regular files exceed 4 GiB")
                if member.issym() or member.islnk():
                    if member.linkname.startswith("/") or "\\" in member.linkname:
                        reject(f"absolute or backslash link target: {member.linkname!r}")

                try:
                    safe_member = tarfile.data_filter(member, str(destination))
                except (tarfile.FilterError, OSError, ValueError) as exc:
                    reject(f"unsafe member {raw_name!r}: {exc}")
                if safe_member is None:
                    reject(f"filtered member: {raw_name!r}")

            # Validate the complete member list before writing anything. The
            # data filter is also applied during extraction to re-check links
            # against the filesystem as it is created.
            archive.extractall(path=destination, members=members, filter="data")
    except (tarfile.TarError, OSError, EOFError) as exc:
        reject(str(exc))


if __name__ == "__main__":
    main()
