"""Validate the exact release asset set, checksums and scoped reference SBOM."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def verify(directory: Path, version: str) -> list[Path]:
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[a-zA-Z0-9.]+)?", version):
        raise ValueError("Invalid version")
    stem = f"tennis_shot_analysis_ai-{version}"
    names = {f"{stem}-py3-none-any.whl", f"{stem}.tar.gz",
             f"{stem}-core-linux-py312.cdx.json"}
    if {p.name for p in directory.iterdir()} != names | {"SHA256SUMS"}:
        raise ValueError("Unexpected or missing release assets")
    for name in names | {"SHA256SUMS"}:
        p = directory / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size == 0:
            raise ValueError("Invalid release asset")
    entries = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.+-]+)", line)
        if not match or match[2] in entries:
            raise ValueError("Invalid checksum entry")
        entries[match[2]] = match[1]
    if set(entries) != names:
        raise ValueError("Checksum inventory mismatch")
    for name, digest in entries.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Checksum mismatch")
    bom = json.loads((directory / f"{stem}-core-linux-py312.cdx.json").read_text())
    if bom.get("bomFormat") != "CycloneDX" or bom.get("specVersion") != "1.6":
        raise ValueError("Invalid reference SBOM")
    components = bom.get("components")
    if not isinstance(components, list) or len(components) < 2:
        raise ValueError("Incomplete reference SBOM")
    project = [c for c in components if isinstance(c, dict)
               and c.get("name") == "tennis-shot-analysis-ai"]
    if len(project) != 1 or project[0].get("version") != version:
        raise ValueError("SBOM project version mismatch")
    properties = {p["name"]: p["value"] for p in bom.get("metadata", {}).get("properties", [])}
    if not properties.get("tennis:platform", "").startswith("Linux "):
        raise ValueError("Unexpected SBOM platform")
    if not properties.get("tennis:python", "").startswith("3.12."):
        raise ValueError("Unexpected SBOM Python version")
    return [directory / name for name in sorted(names | {"SHA256SUMS"})]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        assets = verify(args.directory, args.version)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Release validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Validated {len(assets)} release assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
