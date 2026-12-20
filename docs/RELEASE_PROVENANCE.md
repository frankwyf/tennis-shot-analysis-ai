# Release provenance and reference SBOM

## Candidate validation

The release workflow supports manual dispatch for a candidate build. It builds
and tests the selected ref, generates a Python core reference inventory, signs
the wheel, source archive and SBOM, and verifies their attestations. Manual
runs never create a GitHub Release. The build and publication run in one job to avoid Actions artifact storage
and preserve the exact built bytes. This grants the job release write access;
review workflow changes carefully. GitHub signing and verification require
hosted Actions, OIDC and attestation permissions and remain unverified until a
candidate run succeeds.

The SBOM describes the clean Linux / Python 3.12 wheel installation used in
that build. It includes installed Python distributions and excludes pip.
It does not describe optional video dependencies, native libraries bundled in
wheels, the operating system, or every possible user resolution. It is an
inventory, not a dependency lock or an assertion of vulnerability absence.

## Release gate

A version tag must match pyproject.toml and point to the current master commit.
The latest push runs for CI and Security baseline on that exact commit must
have succeeded. Check the security reports for findings as part of review.
The workflow verifies the exact asset inventory and checksums, then verifies
GitHub provenance against the repository, release workflow, source ref and
commit. The checksum manifest covers the wheel, source archive and SBOM.

Publication creates a draft, downloads its assets, compares them with the
validated local files and publishes only after verification. A failed upload
or comparison may leave a draft. Inspect it and resolve the failure manually
before retrying. Existing releases are never overwritten automatically.

## Maintainer settings

Review the repository settings with an administrator before changing them.

- Require the stable CI and security checks on master, including the
  dependency reports review process. Limit bypasses and force pushes.
- Protect version tags against unauthorized creation, deletion and updates.
  Confirm the release actor can create the intended tags.
- Enable private vulnerability reporting and confirm a maintainer receives
  reports. Review repository Actions permissions and fork contribution rules.
- Review immutable releases after a successful candidate and draft workflow
  rehearsal. The workflow uploads and checks all assets before publication.
  Enabling the setting requires a separate administrator decision.
- Keep recovery access documented for a single-maintainer repository. Avoid
  requiring an unavailable second reviewer.

No repository settings are changed by this workflow. An actual tag, signing
run and release require explicit maintainer authorization.

## Verification

After a candidate run, verify the workflow and all three signed assets. For a
published release, download the four assets into an empty directory and run
`python scripts/check_release_assets.py --directory <directory> --version <version>`.
Then verify each signed asset using `gh attestation verify` with the expected
repository, signer workflow, tag ref and source commit. See the release workflow
for the exact flags. Review the SBOM scope before using it for compliance.

## Local verification status

On macOS ARM64 / Python 3.12.9, the local tests cover checksum and asset
inventory rejection, reference inventory generation, and exact-commit CI
evidence selection. The offline workflow audit and local package build pass.
The existing environment was used for the local inventory exercise, which
includes development packages. The release workflow creates a separate clean
wheel installation for its Linux reference. A fresh local dependency download
was stopped because the connection was slow. The hosted clean installation,
GitHub signing, verification and draft publication still require a candidate
run and an authorized release rehearsal.
