"""Exercise audit reporting without a network or installed audit tool."""
import json
import subprocess
import sys

from scripts import audit_dependencies as audit


def test_pins_reject_unpinned_duplicate_and_urls(tmp_path):
    path = tmp_path / "requirements.txt"
    for contents in ("numpy>=1", "A_b==1\na-b==1", "x @ https://example.org/x"):
        path.write_text(contents, encoding="utf-8")
        try:
            audit.read_pins(path)
        except ValueError:
            continue
        raise AssertionError("Invalid inventory was accepted")


def test_report_states_and_exit_codes(tmp_path, monkeypatch):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("numpy==1.2.3\n", encoding="utf-8")
    output = tmp_path / "report.json"
    monkeypatch.setattr(sys, "argv", ["audit", "--scope", "core", "--requirements",
                                      str(requirements), "--output", str(output)])

    def run_case(code, vulns, baseline=False, body=None):
        if baseline:
            sys.argv.append("--baseline")

        def run(command, **kwargs):
            if "--version" in command:
                return subprocess.CompletedProcess(command, 0, "pip-audit 2.10.1\n", "")
            data = body if body is not None else json.dumps(
                {"dependencies": [{"name": "numpy", "version": "1.2.3", "vulns": vulns}]})
            return subprocess.CompletedProcess(command, code, data, "private diagnostics")

        monkeypatch.setattr(audit.subprocess, "run", run)
        result = audit.main()
        if baseline:
            sys.argv.pop()
        return result, json.loads(output.read_text(encoding="utf-8"))

    result, report = run_case(0, [])
    assert (result, report["status"]) == (0, "clean")
    finding = [{"id": "TEST-ADVISORY", "fix_versions": ["1.2.4"]}]
    result, report = run_case(1, finding)
    assert (result, report["status"]) == (1, "findings")
    assert report["findings"][0]["id"] == "TEST-ADVISORY"
    result, report = run_case(1, finding, baseline=True)
    assert (result, report["status"]) == (0, "findings")
    result, report = run_case(1, [], baseline=True, body="")
    assert (result, report["status"]) == (2, "incomplete")
    assert "private diagnostics" not in output.read_text(encoding="utf-8")
    result, report = run_case(0, [], baseline=True, body='{"dependencies": []}')
    assert (result, report["status"]) == (2, "incomplete")
