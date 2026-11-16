"""Each committed fixture with a planted defect must be rejected, for the stated reason and no other."""

from __future__ import annotations

import hashlib
import json
import shutil

import pytest
import yaml

from conftest import CRITERIA, FIXTURES
from soc2map import negative

CASES = negative.case_dirs(FIXTURES)
REQUIRED = {
    "dangling-pointer": "dangling-evidence",
    "unknown-criterion": "unknown-criterion",
    "control-without-evidence": "no-evidence",
    "tampered-evidence": "hash-mismatch",
    # Added after the cross-vendor review (findings 2 and 5).
    "corrupted-registry": "criteria-registry-altered",
    "irrelevant-file": "expectation-failed",
}


def test_the_four_required_negative_controls_are_present():
    declared = {c.name: yaml.safe_load((c / "case.yaml").read_text(encoding="utf-8"))["rejects"] for c in CASES}
    for name, code in REQUIRED.items():
        assert declared.get(name) == code


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_fixture_gets_exactly_the_expected_verdict(case):
    result = negative.run_case(case, CRITERIA, FIXTURES)
    if result["must_be_rejected_with"] is None:
        assert result["reported"] == [], "the positive control must be accepted with no error"
    else:
        assert result["reported"] == [result["must_be_rejected_with"]]
    assert result["ok"]


def test_run_all_counts_every_negative_case_and_needs_the_positive_control():
    result = negative.run_all(CRITERIA, FIXTURES)
    assert result["ok"] and result["positive_control_accepted"]
    assert result["total"] == len(CASES) - 1 == result["rejected"]


def test_tampered_fixture_is_what_it_says_it_is():
    """The manifest holds the hash of the original report, and the report in the repository tree differs from it."""
    case = FIXTURES / "tampered-evidence"
    manifest = json.loads((case / "manifest.json").read_text(encoding="utf-8"))
    recorded = (case / "recorded" / "reports" / "gate.json").read_bytes()
    current = (case / "repo" / "reports" / "gate.json").read_bytes()
    assert b"\r" not in recorded + current, "fixture files must be checked out with LF endings"
    assert manifest["evidence"]["GATE-RUN"]["sha256"] == hashlib.sha256(recorded).hexdigest()
    assert hashlib.sha256(current).hexdigest() != manifest["evidence"]["GATE-RUN"]["sha256"]


def test_the_runner_itself_can_fail(tmp_path):
    """If a map with no defect is labelled as defective, the runner must report a miss instead of counting it as rejected."""
    fixtures = tmp_path / "negative"
    shutil.copytree(FIXTURES, fixtures)
    (fixtures / "good" / "case.yaml").write_text("claim: mislabelled\nrejects: no-evidence\n", encoding="utf-8")
    result = negative.run_all(CRITERIA, fixtures)
    assert not result["ok"]
    assert next(c for c in result["cases"] if c["case"] == "good")["result"] == "MISSED"
