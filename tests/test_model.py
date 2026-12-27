"""The real map is valid, and the validator rejects each way a map can be wrong."""

from __future__ import annotations

import copy

import pytest

from conftest import CRITERIA, ROOT
from soc2map.model import (
    PUBLISHED_IDS_FILE,
    PUBLISHED_IDS_SHA256,
    load_criteria,
    load_map,
    load_published_ids,
    published_ids_digest,
    safe_relative_path,
    validate,
)


@pytest.fixture(scope="module")
def real():
    return load_map(ROOT / "controls" / "control-map.yaml", ROOT / "controls" / "sources.yaml", CRITERIA)


def codes(cmap):
    return sorted({p.code for p in validate(cmap) if p.severity == "error"})


def test_real_map_has_no_problems(real):
    assert real.problems == []


def test_criteria_registry_is_exactly_the_frozen_published_id_set():
    """Finding 2 of the cross-vendor review: a count of 61 let CC6.99 replace CC6.8. The set itself is checked now."""
    criteria = load_criteria(CRITERIA)
    published, problems = load_published_ids(ROOT / "controls" / PUBLISHED_IDS_FILE)
    assert problems == []
    assert set(criteria.by_id) == published
    assert published_ids_digest(sorted(published)) == PUBLISHED_IDS_SHA256


def test_renaming_one_criterion_is_rejected_although_the_count_is_unchanged(real):
    cmap = copy.deepcopy(real)
    info = cmap.criteria.by_id.pop("CC6.8")
    cmap.criteria.by_id["CC6.99"] = info
    control = next(c for c in cmap.controls if "CC6.8" in c["criteria"])
    control["criteria"] = ["CC6.99" if c == "CC6.8" else c for c in control["criteria"]]
    assert len(cmap.criteria.by_id) == 61
    assert codes(cmap) == ["criteria-registry-altered"]


def test_editing_the_frozen_list_without_the_recorded_hash_is_rejected(tmp_path):
    text = (ROOT / "controls" / PUBLISHED_IDS_FILE).read_text(encoding="utf-8")
    altered = tmp_path / PUBLISHED_IDS_FILE
    altered.write_text(text.replace("\nCC6.8\n", "\nCC6.99\n"), encoding="utf-8")
    ids, problems = load_published_ids(altered)
    assert "CC6.99" in ids and [p.code for p in problems] == ["published-ids-altered"]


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


def test_a_check_of_the_design_is_not_counted_as_the_control_running(real):
    """Finding 1 of the cross-vendor review. CTL-15's run only inspects unpublished disclosure files, and CTL-18's
    only inspects mocked infrastructure. Neither may be reported as the control observed executing."""
    controls = {c["id"]: c for c in real.controls}
    assert real.control_strength(controls["CTL-15"]) == "check-run"
    assert real.control_strength(controls["CTL-18"]) == "check-run"
    # CB-RESULTS executed the policy gate (CTL-03) on real code, and is only a check for the bucket controls.
    assert real.effective_type("CTL-03", "CB-RESULTS") == "control-run"
    assert real.effective_type("CTL-18", "CB-RESULTS") == "check-run"
    # SP-GATE-RUN executed the scans (CTL-04, CTL-07), and is only a check for the merge gate, which that run never touched.
    assert real.effective_type("CTL-04", "SP-GATE-RUN") == "control-run"
    assert real.effective_type("CTL-01", "SP-GATE-RUN") == "check-run"
    # GitHub holding back and then refusing a merge is the merge gate (CTL-01) running. The saved copy of its settings is design.
    assert real.effective_type("CTL-01", "SP-MERGE-BLOCK") == "control-run"
    assert real.effective_type("CTL-01", "SP-MERGE-REFUSED") == "control-run"
    assert real.effective_type("CTL-01", "SP-RULESET-LIVE") == "design"
    executed = sorted(c["id"] for c in real.controls if real.control_strength(c) == "control-run")
    assert executed == ["CTL-01", "CTL-03", "CTL-04", "CTL-07", "CTL-08"]


def test_every_run_says_what_it_executed(real):
    for eid, item in real.evidence.items():
        if item["type"] != "design":
            assert item["why_type"].strip(), eid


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
        (lambda m: m.evidence["SA-CRYPTO"].pop("expect"), "missing-expectation"),
        (lambda m: m.evidence["SA-CRYPTO"].update(expect=[]), "missing-expectation"),
        (lambda m: m.evidence["SP-GATE-RUN"].pop("exercises"), "bad-exercises"),
        (lambda m: m.evidence["SP-GATE-RUN"].update(exercises=["CTL-15"]), "bad-exercises"),
        (lambda m: m.evidence["SA-CHECKS"].update(exercises=["CTL-15"]), "bad-exercises"),
        (lambda m: m.evidence["SA-CHECKS"].pop("why_type"), "missing-why-type"),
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


# A count such as "247 of 247 evidence pointers resolved" in an evidence item's
# `shows` line must be read from the file, not typed: the total must be the
# item's expectation on a `/total` pointer, and the found number its expectation
# on a pointer that counts successes. Before the 2026-11-20 review TM-VALIDATION
# said 246 of 246 while the pinned report said 247. A first version of this test
# accepted any integer expectation, so "0 of 247" passed on the `failed` and
# `skipped` zeros; the negative control below is that case.
SUCCESS_FIELDS = ("resolved", "passed", "matched", "rejected", "ready", "caught")
COUNT = r"\b(\d+) of (\d+)\b"


def unbacked_counts(evidence):
    import re

    problems = []
    for item_id, item in evidence.items():
        numeric = [
            e
            for e in item.get("expect") or []
            if "pointer" in e and isinstance(e.get("equals"), int) and not isinstance(e.get("equals"), bool)
        ]
        totals = {e["equals"] for e in numeric if e["pointer"].rsplit("/", 1)[-1] == "total"}
        found_counts = {e["equals"] for e in numeric if e["pointer"].rsplit("/", 1)[-1] in SUCCESS_FIELDS}
        for found, total in re.findall(COUNT, str(item.get("shows", ""))):
            if int(total) not in totals or int(found) not in found_counts:
                problems.append(f"{item_id}: '{found} of {total}' is not read from a total and a success count")
    return problems


def test_every_count_in_a_shows_line_is_checked_against_the_evidence(real):
    assert unbacked_counts(real.evidence) == []


@pytest.mark.parametrize("found, total", [(0, 0), (-1, -1), (0, 1)], ids=["zero-found", "both-one-less", "total-one-more"])
def test_negative_control_a_count_the_file_does_not_hold_is_caught(real, found, total):
    """Offsets from the pinned total, so the cases stay meaningful after a re-pin (repair review, 2026-11-22).

    "0 of <total>" is the case the first version of the count test let through,
    taking the 0 from the `failed` and `skipped` expectations.
    """
    item = copy.deepcopy(real.evidence["TM-VALIDATION"])
    pinned = next(e["equals"] for e in item["expect"] if e.get("pointer") == "/evidence/total")
    shown_found = found if found == 0 and total == 0 else pinned + found
    item["shows"] = f"One run of the validator. Verdict pass, {shown_found} of {pinned + total} evidence pointers resolved."
    assert unbacked_counts({"TM-VALIDATION": item})
