import hashlib
import json

import pytest

from scripts.check_release_assets import verify


def make_assets(path):
    stem = "tennis_shot_analysis_ai-0.4.0"
    files = {
        f"{stem}-py3-none-any.whl": b"wheel",
        f"{stem}.tar.gz": b"source",
        f"{stem}-core-linux-py312.cdx.json": json.dumps(
            {"bomFormat": "CycloneDX", "specVersion": "1.6",
             "components": [{"name": "numpy"}, {"name": "tennis-shot-analysis-ai", "version": "0.4.0"}],
             "metadata": {"properties": [{"name": "tennis:platform", "value": "Linux x86_64"},
                                         {"name": "tennis:python", "value": "3.12.10"}]}}
        ).encode(),
    }
    for name, content in files.items():
        (path / name).write_bytes(content)
    (path / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()
    ), encoding="utf-8")
    return files


def test_release_assets_exact_inventory_and_integrity(tmp_path):
    files = make_assets(tmp_path)
    assert len(verify(tmp_path, "0.4.0")) == 4
    name = next(iter(files))
    (tmp_path / name).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        verify(tmp_path, "0.4.0")
    (tmp_path / name).write_bytes(files[name])
    (tmp_path / "extra.txt").write_text("unexpected")
    with pytest.raises(ValueError, match="Unexpected"):
        verify(tmp_path, "0.4.0")


def test_release_assets_reject_bad_version_and_manifest(tmp_path):
    make_assets(tmp_path)
    with pytest.raises(ValueError, match="Invalid version"):
        verify(tmp_path, "../0.4.0")
    (tmp_path / "SHA256SUMS").write_text("bad\n")
    with pytest.raises(ValueError, match="Invalid checksum"):
        verify(tmp_path, "0.4.0")
