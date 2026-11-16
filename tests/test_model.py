"""The real map is valid, and the validator rejects each way a map can be wrong."""

from __future__ import annotations

import copy

import pytest

from conftest import CRITERIA, ROOT
from soc2map.model import load_criteria, load_map, safe_relative_path, validate


@pytest.fixture(scope="module")
def real():
    return load_map(ROOT / "controls" / "control-map.yaml", ROOT / "controls" / "sources.yaml", CRITERIA)


def codes(cmap):
    return sorted({p.code for p in validate(cmap) if p.severity == "error"})


def test_real_map_has_no_problems(real):
    assert real.problems == []


def test_criteria_list_matches_the_published_structure():
    criteria = load_criteria(CRITERIA)
    per_series = {sid: len(info["ids"]) for sid, info in criteria.series.items()}
    assert per_series == {
        "CC1": 5, "CC2": 3, "CC3": 4, "CC4": 2, "CC5": 3, "CC6": 8, "CC7": 5, "CC8": 1, "CC9": 2,
        "A1": 3, "C1": 2, "PI1": 5,
        "P1": 1, "P2": 1, "P3": 2, "P4": 3, "P5": 2, "P6": 7, "P7": 1, "P8": 1,
    }  # fmt: skip
    assert sum(1 for i in criteria.by_id.values() if i["category"] == "security") == 33
    assert len(criteria.by_id) == 61
    assert set(criteria.categories) == {"security", "availability", "confidentiality", "processing_integrity", "privacy"}


def test_every_criterion_is_mapped_or_listed_as_a_gap_and_never_both(real):
    mapped, gaps = set(real.mapped_criteria()), set(real.gap_criteria())
    assert mapped | gaps == set(real.criteria.by_id)
    assert not mapped & gaps


def test_no_evidence_is_claimed_to_operate_over_a_period(real):
    assert [e for e, item in real.evidence.items() if item["type"] == "operating"] == []


def test_every_control_says_what_an_auditor_would_still_need(real):
    for control in real.controls:
        assert len(control["auditor_still_needs"]) >= 2, control["id"]
        assert control["to_period_evidence"]


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda m: m.controls[0]["criteria"].append("CC6.9"), "unknown-criterion"),
        (lambda m: m.controls[0]["criteria"].append("P1.0"), "unknown-criterion"),
        (lambda m: m.controls[0].update(evidence=[]), "no-evidence"),
        (lambda m: m.controls[0].update(auditor_still_needs=[]), "missing-auditor-gap"),
        (lambda m: m.controls[0]["evidence"].append("NOT-AN-ITEM"), "unknown-evidence"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(type="operating"), "operating-without-period"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(type="continuous"), "bad-evidence-type"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(path="../secure-app/README.md"), "bad-path"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(path="/etc/passwd"), "bad-path"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(repo="somewhere-else"), "unknown-source"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(expect=[{"matches": ".*"}]), "bad-expectation"),
        (lambda m: m.sources["secure-app"].update(commit="main"), "bad-source"),
        (lambda m: m.sources["secure-app"].update(limits=[]), "bad-source"),
        (lambda m: m.not_evidenced.pop(0), "unaccounted-criterion"),
        (lambda m: m.not_evidenced[0].update(reach="later"), "bad-gap"),
        (lambda m: m.not_evidenced[1]["criteria"].append("CC8.1"), "criterion-mapped-and-gap"),
        (lambda m: m.not_evidenced[1]["criteria"].append("CC1.1"), "criterion-listed-twice"),
        (lambda m: m.scope["privacy"].update(in_scope=True), "bad-gap"),
        (lambda m: m.scope.pop("privacy"), "scope-incomplete"),
    ],
)
def test_validator_rejects_a_broken_map(real, mutate, expected):
    broken = copy.deepcopy(real)
    mutate(broken)
    assert expected in codes(broken)


def test_operating_evidence_is_accepted_only_with_a_period_and_population(real):
    cmap = copy.deepcopy(real)
    cmap.evidence["SP-GATE-RUN"].update(
        type="operating", period={"start": "2027-01-01", "end": "2027-06-30", "population": "every workflow run on main"}
    )
    assert "operating-without-period" not in codes(cmap)


def test_an_evidence_item_no_control_uses_is_rejected(real):
    cmap = copy.deepcopy(real)
    cmap.evidence["SP-ORPHAN"] = dict(cmap.evidence["SP-POLICY"])
    assert "unused-evidence" in codes(cmap)


@pytest.mark.parametrize("path", ["reports/gate.json", ".github/workflows/ci.yml"])
def test_safe_paths_are_accepted(path):
    assert safe_relative_path(path)


@pytest.mark.parametrize("path", ["", "../x", "a/../../x", "/abs", "C:/x", "a\\b", None, 3])
def test_unsafe_paths_are_refused(path):
    assert not safe_relative_path(path)
