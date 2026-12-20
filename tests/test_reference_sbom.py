import pytest

from scripts.make_reference_sbom import build_inventory


def test_reference_inventory_is_scoped_and_deterministic():
    packages = [("NumPy", "2.0"), ("pip", "25"), ("tennis_shot_analysis_ai", "0.4.0")]
    result = build_inventory(packages, "Linux", "x86_64", "3.12.10")
    assert result == build_inventory(reversed(packages), "Linux", "x86_64", "3.12.10")
    assert [c["name"] for c in result["components"]] == ["numpy", "tennis-shot-analysis-ai"]
    assert result["specVersion"] == "1.6"
    assert result["components"][0]["purl"] == "pkg:pypi/numpy@2.0"


def test_reference_inventory_rejects_missing_project_and_duplicates():
    with pytest.raises(ValueError, match="Project missing"):
        build_inventory([("numpy", "2")], "Linux", "x86_64", "3.12")
    with pytest.raises(ValueError, match="Duplicate"):
        build_inventory([("a_b", "1"), ("a-b", "2")], "Linux", "x86_64", "3.12")
