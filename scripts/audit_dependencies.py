"""Audit a clean environment's pinned freeze with pip-audit and summarize safely."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import subprocess
import sys


PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9.!+_-]*)$")


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins(path: Path) -> dict[str, str]:
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = PIN.fullmatch(line.strip())
        if not match or canonical(match[1]) in pins:
            raise ValueError("Expected unique exact package pins")
        pins[canonical(match[1])] = match[2]
    if not pins:
        raise ValueError("Empty package inventory")
    return pins


def summarize(data: object, pins: dict[str, str], code: int) -> list[dict]:
    if not isinstance(data, dict) or not isinstance(data.get("dependencies"), list):
        raise ValueError("Invalid audit response")
    seen = {}
    findings = []
    for dep in data["dependencies"]:
        if not isinstance(dep, dict) or not isinstance(dep.get("name"), str):
            raise ValueError("Invalid dependency")
        name = canonical(dep["name"])
        if name in seen or name not in pins or dep.get("version") != pins[name]:
            raise ValueError("Audit inventory mismatch")
        seen[name] = dep["version"]
        if "skip_reason" in dep or not isinstance(dep.get("vulns"), list):
            raise ValueError("Incomplete audit")
        for vuln in dep["vulns"]:
            if not isinstance(vuln, dict) or not isinstance(vuln.get("id"), str):
                raise ValueError("Invalid advisory")
            fixes = vuln.get("fix_versions", [])
            if not isinstance(fixes, list) or not all(isinstance(v, str) for v in fixes):
                raise ValueError("Invalid fix versions")
            findings.append({"package": name, "version": pins[name],
                             "id": vuln["id"], "fix_versions": fixes})
    if seen != pins or code not in (0, 1) or bool(findings) != (code == 1):
        raise ValueError("Incomplete or inconsistent audit")
    return sorted(findings, key=lambda x: (x["package"], x["id"]))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--requirements", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tool", default="pip-audit")
    parser.add_argument("--scope", choices=("core", "video"), required=True)
    parser.add_argument("--baseline", action="store_true",
                        help="Report known findings without blocking; incomplete audits still fail")
    args = parser.parse_args()
    report = {"schema_version": 1, "scope": args.scope, "feed": "pypi",
              "collected_at": datetime.now(timezone.utc).isoformat(),
              "python": platform.python_version(), "platform": platform.system(),
              "architecture": platform.machine(), "tool": "pip-audit",
              "tool_version": "unknown", "status": "incomplete",
              "tool_exit_code": None, "dependencies": {}, "findings": []}
    try:
        pins = read_pins(args.requirements)
        report["dependencies"] = dict(sorted(pins.items()))
        version = subprocess.run([args.tool, "--version"], capture_output=True,
                                 text=True, timeout=30, check=True)
        match = re.match(r"pip-audit ([0-9.]+)", version.stdout)
        if not match:
            raise ValueError("Unknown tool version")
        report["tool_version"] = match[1]
        result = subprocess.run(
            [args.tool, "--strict", "--no-deps", "--disable-pip", "--format", "json",
             "--desc", "off", "--aliases", "off", "--progress-spinner", "off",
             "--vulnerability-service", "pypi", "--timeout", "15",
             "-r", str(args.requirements)],
            capture_output=True, text=True, timeout=600, check=False)
        report["tool_exit_code"] = result.returncode
        findings = summarize(json.loads(result.stdout), pins, result.returncode)
        report["findings"] = findings
        report["status"] = "findings" if findings else "clean"
    except (OSError, ValueError, subprocess.SubprocessError):
        # Tool diagnostics can contain local paths or index credentials.
        report["reason"] = "Audit could not be completed or inventory did not match"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{args.scope} audit: {report['status']} ({len(report['findings'])} findings)")
    if report["status"] == "incomplete":
        return 2
    return int(report["status"] == "findings" and not args.baseline)


if __name__ == "__main__":
    sys.exit(main())
