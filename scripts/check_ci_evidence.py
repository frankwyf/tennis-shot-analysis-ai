"""Require successful push checks for the exact release commit."""
import argparse
import json
import os
import subprocess


def validate(runs: list, sha: str) -> None:
    matching = [r for r in runs if r.get("head_sha") == sha and r.get("event") == "push"
                and r.get("head_branch") == "master"]
    # A later failed or pending rerun must not be hidden by an older success.
    if not matching:
        raise ValueError("No matching master push run")
    latest = max(matching, key=lambda r: (r["run_number"], r.get("run_attempt", 1)))
    if latest.get("status") != "completed" or latest.get("conclusion") != "success":
        raise ValueError("Latest matching run is not successful")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--sha", required=True)
    args = parser.parse_args()
    for workflow in ("ci.yml", "security.yml"):
        endpoint = f"repos/{args.repo}/actions/workflows/{workflow}/runs?head_sha={args.sha}&event=push&per_page=100"
        response = subprocess.run(["gh", "api", endpoint], check=True, capture_output=True, text=True)
        validate(json.loads(response.stdout)["workflow_runs"], args.sha)
        print(f"Verified {workflow} for {args.sha}")


if __name__ == "__main__":
    main()
