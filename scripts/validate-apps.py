#!/usr/bin/env python3
"""Validate FlatPark app descriptors and Flatpak manifests before any build."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[1]
APPS = ROOT / "apps"
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def main() -> None:
    descriptors = sorted(APPS.glob("*/flatpark.yml"))
    if not descriptors:
        fail("no apps/*/flatpark.yml descriptors found")

    seen_ids: set[str] = set()
    for descriptor_path in descriptors:
        app_dir = descriptor_path.parent
        descriptor = yaml.safe_load(descriptor_path.read_text(encoding="utf-8"))
        if not isinstance(descriptor, dict):
            fail(f"{descriptor_path}: descriptor must be a YAML mapping")

        app_id = descriptor.get("id")
        if not isinstance(app_id, str) or not re.fullmatch(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)+", app_id):
            fail(f"{descriptor_path}: invalid or missing Flatpak ID")
        if app_id in seen_ids:
            fail(f"duplicate application ID: {app_id}")
        seen_ids.add(app_id)

        build = descriptor.get("build") or {}
        manifest_name = build.get("manifest")
        if not isinstance(manifest_name, str) or Path(manifest_name).name != manifest_name:
            fail(f"{descriptor_path}: build.manifest must be a filename within the app directory")
        manifest_path = app_dir / manifest_name
        if not manifest_path.is_file():
            fail(f"{descriptor_path}: missing manifest {manifest_name}")
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or manifest.get("id") != app_id:
            fail(f"{manifest_path}: manifest id must match descriptor id")

        arches = build.get("arches")
        if not isinstance(arches, list) or not arches or any(a not in {"x86_64", "aarch64"} for a in arches):
            fail(f"{descriptor_path}: build.arches must be a non-empty supported architecture list")

        policy = descriptor.get("policy") or {}
        download_hosts = set(policy.get("allowed_download_hosts") or [])
        if not download_hosts:
            fail(f"{descriptor_path}: policy.allowed_download_hosts is required")
        update_hosts = set(policy.get("allowed_update_api_hosts") or [])
        if not update_hosts:
            fail(f"{descriptor_path}: policy.allowed_update_api_hosts is required")
        update = descriptor.get("update") or {}
        update_command = update.get("command")
        if not isinstance(update_command, str):
            fail(f"{descriptor_path}: update.command is required")
        command_path = Path(update_command)
        if command_path.is_absolute() or ".." in command_path.parts or len(command_path.parts) != 1:
            fail(f"{descriptor_path}: update.command must be a single local script filename")
        resolver_path = app_dir / command_path.name
        if not resolver_path.is_file():
            fail(f"{descriptor_path}: missing update resolver {resolver_path.name}")
        resolver_text = resolver_path.read_text(encoding="utf-8")
        literal_urls = re.findall(r"https?://[A-Za-z0-9.-]+", resolver_text)
        for literal_url in literal_urls:
            parsed_resolver_url = urlparse(literal_url)
            if parsed_resolver_url.scheme != "https" or parsed_resolver_url.hostname not in update_hosts | download_hosts:
                fail(f"{resolver_path}: unapproved resolver endpoint {literal_url}")

        finish_args = manifest.get("finish-args") or []
        for arg in finish_args:
            if arg in {"--filesystem=host", "--talk-name=org.freedesktop.Flatpak"} or arg.startswith("--talk-name=org.freedesktop.Flatpak="):
                fail(f"{manifest_path}: forbidden host-wide permission {arg}")
            if arg == "--filesystem=home" and not any(
                item.get("permission") == arg for item in (policy.get("dangerous_permissions") or [])
            ):
                fail(f"{descriptor_path}: {arg} must be documented as dangerous")

        sources_by_arch: dict[str, list[dict]] = {arch: [] for arch in arches}
        for module in manifest.get("modules") or []:
            for source in module.get("sources") or []:
                if source.get("type") == "file":
                    source_path = source.get("path")
                    if not isinstance(source_path, str):
                        fail(f"{manifest_path}: file source missing path")
                    resolved = (app_dir / source_path).resolve()
                    if not resolved.is_file() or ROOT not in resolved.parents:
                        fail(f"{manifest_path}: missing or out-of-repository file source: {source_path}")
                if source.get("type") != "extra-data":
                    continue
                url = source.get("url")
                parsed = urlparse(url or "")
                if parsed.scheme != "https" or parsed.hostname not in download_hosts:
                    fail(f"{manifest_path}: unapproved extra-data URL: {url}")
                if not SHA256.fullmatch(str(source.get("sha256", ""))):
                    fail(f"{manifest_path}: extra-data SHA-256 must be a fixed 64-character lowercase hex digest")
                if not isinstance(source.get("size"), int) or source["size"] <= 0:
                    fail(f"{manifest_path}: extra-data size must be a positive integer")
                only_arches = source.get("only-arches") or []
                if not only_arches or any(arch not in arches for arch in only_arches):
                    fail(f"{manifest_path}: extra-data source must declare valid only-arches")
                for arch in only_arches:
                    sources_by_arch[arch].append(source)

        for arch, sources in sources_by_arch.items():
            if not sources:
                fail(f"{manifest_path}: no pinned extra-data payload for {arch}")

        print(f"OK: {app_id} ({', '.join(arches)})")

    print(f"Validated {len(descriptors)} application descriptors.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
