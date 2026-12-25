#!/usr/bin/env python3
"""Resolve vendor updates, pin exact payload bytes, and verify apply_extra before PR."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+_-]{0,79}$")
RELEASE_RE = re.compile(
    r'(?ms)^    <release version="([^"]+)" date="[^"]+">.*?^    </release>\n'
)
MAX_DOWNLOAD_BYTES = 2 * 1024**3


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def validate_https_url(url: str, allowed_hosts: set[str]) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() not in allowed_hosts:
        fail(f"refusing URL outside the HTTPS vendor allowlist: {url}")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        fail(f"refusing URL with credentials or non-standard port: {url}")


class AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str]):
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_https_url(newurl, self.allowed_hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_and_pin(url: str, allowed_hosts: set[str], destination: Path) -> tuple[str, int]:
    validate_https_url(url, allowed_hosts)
    opener = urllib.request.build_opener(AllowlistedRedirectHandler(allowed_hosts))
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "mgl-xyz-flatpak-update-check/1.0"},
    )
    digest = hashlib.sha256()
    total = 0
    with opener.open(request, timeout=45) as response, destination.open("wb") as output:
        validate_https_url(response.geturl(), allowed_hosts)
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > MAX_DOWNLOAD_BYTES:
            fail(f"vendor payload exceeds 2 GiB: {url}")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_DOWNLOAD_BYTES:
                fail(f"vendor payload exceeded 2 GiB while downloading: {url}")
            digest.update(chunk)
            output.write(chunk)
    if total == 0:
        fail(f"vendor returned an empty payload: {url}")
    if content_length and total != int(content_length):
        fail(f"Content-Length mismatch for {url}: header={content_length}, received={total}")
    return digest.hexdigest(), total


def load_current_sources(manifest: dict, arches: list[str]) -> dict[str, dict]:
    current: dict[str, dict] = {}
    for module in manifest.get("modules") or []:
        for source in module.get("sources") or []:
            if source.get("type") != "extra-data":
                continue
            only_arches = source.get("only-arches") or []
            for arch in only_arches:
                if arch in current:
                    fail(f"multiple extra-data sources currently map to {arch}")
                current[arch] = source
    if set(current) != set(arches):
        fail(f"current extra-data architecture set {sorted(current)} does not match descriptor {sorted(arches)}")
    return current


def run_resolver(app_dir: Path, command: str) -> dict:
    command_path = Path(command)
    if command_path.is_absolute() or ".." in command_path.parts or len(command_path.parts) != 1:
        fail(f"update.command must be a single script filename in the app directory: {command}")
    script_path = app_dir / command_path.name
    if not script_path.is_file():
        fail(f"missing update resolver: {script_path}")
    result = subprocess.run(
        ["bash", str(script_path)],
        cwd=app_dir,
        text=True,
        capture_output=True,
        timeout=300,
        check=False,
    )
    if result.returncode:
        fail(f"resolver failed for {app_dir.name}: {result.stderr[-3000:]}")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        fail(f"resolver did not return JSON for {app_dir.name}: {exc}")
    return data


def update_metainfo(path: Path, version: str, release_date: str) -> None:
    content = path.read_text(encoding="utf-8")
    if not re.search(r"<releases>", content):
        fail(f"metainfo has no <releases> section: {path}")

    # Remove an older duplicate of the version, then put the new release first.
    duplicate = re.compile(
        rf'(?ms)^    <release version="{re.escape(version)}" date="[^"]+">.*?^    </release>\n'
    )
    content = duplicate.sub("", content)
    match = RELEASE_RE.search(content)
    release = (
        f'    <release version="{version}" date="{release_date}">\n'
        f'      <description></description>\n'
        f'    </release>\n'
    )
    if match:
        content = content[: match.start()] + release + content[match.end() :]
    else:
        content = content.replace("<releases>", "<releases>\n" + release, 1)
    path.write_text(content, encoding="utf-8")


def update_one(descriptor_path: Path, dry_run: bool, verify_current: bool) -> bool:
    app_dir = descriptor_path.parent
    descriptor = yaml.safe_load(descriptor_path.read_text(encoding="utf-8"))
    app_id = descriptor["id"]
    arches = descriptor["build"]["arches"]
    manifest_path = app_dir / descriptor["build"]["manifest"]
    manifest_text = manifest_path.read_text(encoding="utf-8")
    manifest = yaml.safe_load(manifest_text)
    current = load_current_sources(manifest, arches)
    allowed_hosts = set((descriptor.get("policy") or {}).get("allowed_download_hosts") or [])
    if not allowed_hosts:
        fail(f"{app_id}: no allowed_download_hosts in descriptor")

    update = descriptor.get("update") or {}
    command = update.get("command")
    if not isinstance(command, str):
        fail(f"{app_id}: update.command is required")
    command_path = Path(command)
    if command_path.is_absolute() or ".." in command_path.parts or len(command_path.parts) != 1:
        fail(f"{app_id}: update.command must be a single local script filename")
    resolver_path = app_dir / command_path.name
    allowed_api_hosts = set((descriptor.get("policy") or {}).get("allowed_update_api_hosts") or [])
    if not allowed_api_hosts:
        fail(f"{app_id}: no allowed_update_api_hosts in descriptor")
    resolver_text = resolver_path.read_text(encoding="utf-8")
    literal_urls = re.findall(r"https?://[A-Za-z0-9.-]+", resolver_text)
    for literal_url in literal_urls:
        parsed_resolver_url = urllib.parse.urlparse(literal_url)
        if parsed_resolver_url.scheme != "https" or parsed_resolver_url.hostname not in allowed_api_hosts | allowed_hosts:
            fail(f"{app_id}: unapproved resolver endpoint {literal_url}")
    resolved = run_resolver(app_dir, command)

    version = resolved.get("version")
    release_date = resolved.get("releaseDate")
    sources = resolved.get("sources")
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        fail(f"{app_id}: invalid resolver version: {version!r}")
    try:
        date.fromisoformat(release_date)
    except (TypeError, ValueError):
        fail(f"{app_id}: invalid releaseDate: {release_date!r}")
    if not isinstance(sources, list):
        fail(f"{app_id}: resolver sources must be a list")

    resolved_by_arch: dict[str, dict] = {}
    for source in sources:
        if not isinstance(source, dict):
            fail(f"{app_id}: malformed resolver source")
        arch = source.get("arch")
        filename = source.get("filename")
        url = source.get("url")
        if arch not in arches or arch in resolved_by_arch:
            fail(f"{app_id}: duplicate or unsupported resolver architecture: {arch!r}")
        if not isinstance(filename, str) or not re.fullmatch(r"[A-Za-z0-9._+-]+", filename):
            fail(f"{app_id}: invalid payload filename: {filename!r}")
        if filename != current[arch].get("filename"):
            fail(f"{app_id}: payload filename changed for {arch}; this requires a manual packaging review")
        if not isinstance(url, str):
            fail(f"{app_id}: invalid download URL for {arch}")
        validate_https_url(url, allowed_hosts)
        resolved_by_arch[arch] = {"filename": filename, "url": url}

    if set(resolved_by_arch) != set(arches):
        fail(f"{app_id}: resolver architectures {sorted(resolved_by_arch)} do not match {sorted(arches)}")

    metainfo_path = app_dir / f"{app_id}.metainfo.xml"
    release_match = re.search(r'<release version="([^"]+)" date="([^"]+)"', metainfo_path.read_text(encoding="utf-8"))
    current_version = release_match.group(1) if release_match else ""
    metadata_changed = current_version != version or any(
        current[arch].get("url") != resolved_by_arch[arch]["url"] for arch in arches
    )
    if not metadata_changed and not verify_current:
        print(f"UP-TO-DATE: {app_id} {version}")
        return False
    if dry_run:
        if metadata_changed:
            print(f"WOULD-UPDATE: {app_id} {current_version or '<unknown>'} -> {version}")
        else:
            print(f"WOULD-VERIFY-PINS: {app_id} {version}")
        return True

    new_sources: dict[str, dict] = {}
    with tempfile.TemporaryDirectory(prefix=f"flatpak-update-{app_id}-") as td:
        temp = Path(td)
        for arch in arches:
            source = resolved_by_arch[arch]
            payload_path = temp / f"{arch}-{source['filename']}"
            sha256, size = download_and_pin(source["url"], allowed_hosts, payload_path)
            print(f"VERIFY: {app_id} {arch} {version} {size} bytes sha256={sha256}")
            # Run the real app-specific apply_extra script in a uid-0,
            # no-capabilities, offline bwrap sandbox before accepting new pins.
            subprocess.run(
                [
                    "bash",
                    str(ROOT / "scripts/test-apply-extra.sh"),
                    str(app_dir),
                    source["filename"],
                    str(payload_path),
                ],
                check=True,
                timeout=900,
            )
            new_sources[arch] = {
                "filename": source["filename"],
                "url": source["url"],
                "sha256": sha256,
                "size": size,
            }

    pins_changed = any(
        current[arch].get("sha256") != new_sources[arch]["sha256"]
        or int(current[arch].get("size", -1)) != new_sources[arch]["size"]
        for arch in arches
    )
    if not metadata_changed and not pins_changed:
        print(f"VERIFIED: {app_id} {version}; all architecture payload hashes and sizes match")
        return False

    managed = ["      # BEGIN MANAGED EXTRA-DATA"]
    for arch in arches:
        source = new_sources[arch]
        managed.extend(
            [
                "      - type: extra-data",
                f"        filename: {source['filename']}",
                "        only-arches:",
                f"          - {arch}",
                f"        url: {source['url']}",
                f"        sha256: {source['sha256']}",
                f"        size: {source['size']}",
            ]
        )
    managed.append("      # END MANAGED EXTRA-DATA")
    block = "\n".join(managed)
    pattern = re.compile(r"(?ms)^      # BEGIN MANAGED EXTRA-DATA\n.*?^      # END MANAGED EXTRA-DATA$")
    if len(pattern.findall(manifest_text)) != 1:
        fail(f"{app_id}: manifest must contain exactly one managed extra-data block")
    manifest_text = pattern.sub(lambda _: block, manifest_text, count=1)
    manifest_path.write_text(manifest_text, encoding="utf-8")
    if metadata_changed:
        update_metainfo(metainfo_path, version, release_date)
    print(f"UPDATED: {app_id} -> {version}; metadata_changed={metadata_changed}; pins_changed={pins_changed}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-id", help="update only one app ID")
    parser.add_argument("--dry-run", action="store_true", help="resolve feeds but do not download or modify files")
    parser.add_argument("--verify-current", action="store_true", help="re-download even unchanged pinned payloads and verify their SHA-256/size")
    args = parser.parse_args()

    descriptors = sorted((ROOT / "apps").glob("*/flatpark.yml"))
    if args.app_id:
        descriptors = [p for p in descriptors if p.parent.name == args.app_id or yaml.safe_load(p.read_text()).get("id") == args.app_id]
    if not descriptors:
        fail("no matching application descriptors found")

    changed = False
    for descriptor in descriptors:
        changed = update_one(descriptor, args.dry_run, args.verify_current) or changed

    if not args.dry_run and changed:
        subprocess.run([sys.executable, str(ROOT / "scripts/validate-apps.py")], check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
