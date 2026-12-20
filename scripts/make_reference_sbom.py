"""Emit a minimal CycloneDX 1.6 inventory from a clean installed environment.

Run with the reference environment's Python after installing the wheel.
The inventory describes Python distributions only.
"""
import argparse
from importlib.metadata import distributions
import json
from pathlib import Path
import platform
import sysconfig
import re
from urllib.parse import quote


def normalized(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def build_inventory(packages, system, machine, python):
    components = []
    seen = set()
    for name, version in packages:
        name = normalized(name)
        if name in seen:
            raise ValueError("Duplicate distribution")
        seen.add(name)
        if name == "pip":
            continue
        purl = f"pkg:pypi/{quote(name, safe='')}@{quote(version, safe='')}"
        components.append({"type": "application" if name == "tennis-shot-analysis-ai" else "library",
                           "name": name, "version": version, "purl": purl, "bom-ref": purl})
    if "tennis-shot-analysis-ai" not in seen or not components:
        raise ValueError("Project missing from reference environment")
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
            "metadata": {"properties": [
                {"name": "tennis:scope", "value": "installed Python distributions; pip excluded"},
                {"name": "tennis:platform", "value": f"{system} {machine}"},
                {"name": "tennis:python", "value": python}]},
            "components": sorted(components, key=lambda c: c["name"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packages = [(d.metadata["Name"], d.version)
                for d in distributions(path=[sysconfig.get_path("purelib")])]
    inventory = build_inventory(packages, platform.system(), platform.machine(), platform.python_version())
    args.output.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
