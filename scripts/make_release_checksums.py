"""Write a deterministic checksum manifest for the expected release payload."""
import argparse
import hashlib
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--directory", type=Path, required=True)
args = parser.parse_args()
files = sorted(p for p in args.directory.iterdir() if p.name != "SHA256SUMS")
if len(files) != 3 or any(p.is_symlink() or not p.is_file() for p in files):
    raise SystemExit("Expected three regular release payload files")
(args.directory / "SHA256SUMS").write_text(
    "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files),
    encoding="utf-8",
)
