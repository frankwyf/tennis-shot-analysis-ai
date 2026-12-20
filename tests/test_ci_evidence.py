import pytest

from scripts.check_ci_evidence import validate


def test_exact_latest_master_run_required():
    good = {"head_sha": "abc", "event": "push", "head_branch": "master",
            "status": "completed", "conclusion": "success", "run_number": 4}
    validate([good], "abc")
    for change in ({"head_sha": "other"}, {"event": "pull_request"},
                   {"head_branch": "feature"}, {"status": "queued"},
                   {"conclusion": "failure"}):
        with pytest.raises(ValueError):
            validate([{**good, **change}], "abc")
    with pytest.raises(ValueError):
        validate([good, {**good, "run_attempt": 2, "conclusion": "failure"}], "abc")
