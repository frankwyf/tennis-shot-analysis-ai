# Security baseline

The `Security baseline` workflow runs on pull requests, master pushes and manual
dispatch. It has read-only repository permissions. The existing CI and release
workflows remain independent.

## Coverage and outcomes

- The offline zizmor 1.33.1 check parses all workflows strictly with the regular
  persona. It checks configuration patterns and pinned actions. Online checks
  and runtime behavior are outside its scope.
- Separate clean Python 3.12 environments resolve core on Linux and the
  `video` extra on macOS ARM64. The platform assertion prevents silently
  substituting an Intel environment. Each job checks dependency consistency,
  removes the project itself and freezes third-party packages. The auditor is
  installed separately. These are current resolutions, not a lockfile or a
  guarantee for every supported platform.
- pip-audit 2.10.1 queries the PyPI advisory service for the exact pinned
  inventory. The wrapper checks that every pin appears in the response.
  Native libraries, bundled codecs, model weights and unknown vulnerabilities
  are not comprehensively covered by Python package advisories.
- A clean result exits 0 with `clean`. Known advisories produce `findings`.
  In baseline mode the wrapper exits 0 for findings, while strict mode exits 1.
  Missing, inconsistent or failed service responses produce `incomplete` and
  exit 2 in either mode. Setup, installation and workflow failures also fail
  their jobs. A green baseline job alone does not mean there were no findings.
- Reports contain package names, versions, advisory IDs, fix versions, platform
  and tool metadata. The sanitized report is printed in the workflow log.
  The source environment, raw diagnostics and input files are not uploaded.

## Triage and rollout

Review both reports in the workflow logs after the first hosted run. The maintainer owns triage.
For each finding record the affected scope, advisory ID, installed and fixed
versions, applicability, remediation owner and an explicit review date in a
private tracker when details are sensitive. Verify a proposed dependency change
with the existing platform tests. Do not suppress advisories globally.

This initial baseline does not block on known advisories. After a complete
hosted baseline and maintainer review, enable a gate for newly introduced
high/critical findings using a severity-capable source and a reviewed,
time-limited exception list. PyPI's response used here does not supply a
reliable severity gate. An unavailable feed remains incomplete. Release
readiness requires current evidence or a documented maintainer exception.

## Local checks

On an approved external SSD, use an existing isolated environment and redirect
pip caches, temporary files and other development storage as described in
[macOS development](MACOS.md). Run `python -m pytest` and, with the pinned
auditor available, `zizmor --offline --strict-collection .github/workflows`.
The wrapper accepts a file of unique exact pins, a scope and an output path.
Use `--baseline` only for the initial advisory collection.

## Initial local evidence

On 2026-12-20, macOS ARM64 / Python 3.12.9 with zizmor 1.33.1 and
pip-audit 2.10.1, the strict offline workflow scan returned 0 with no findings.
An additional auditor-persona scan returned 0 after documenting the release
permission and moving a matrix expression into an environment variable.
The local core inventory contained 12 runtime distributions and the PyPI
advisory query returned 0 findings. This environment was reused and is not
the clean hosted reference environment. The hosted Linux core and macOS
ARM64 video reports remain pending until the workflow runs successfully.

The local test suite passed 69 tests with 1 optional video test skipped,
and the headless synthetic CLI and pip check both exited 0. No model
inference was performed. A restricted-network attempt returned an incomplete
audit, followed by a successful query with network access.
