"""Collecting and verifying against throwaway git repositories."""

from __future__ import annotations

import copy
import subprocess

from conftest import commit_all
from soc2map import evidence
from soc2map.evidence import MISSING, failed_expectations, resolve_pointer


def error_codes(problems):
    return sorted({p.code for p in problems if p.severity == "error"})


def warning_codes(problems):
    return sorted({p.code for p in problems if p.severity == "warning"})


def test_collect_then_verify_is_clean(sample):
    cmap, located, _ = sample
    manifest, problems = evidence.collect(cmap, located)
    assert problems == []
    assert sorted(manifest["evidence"]) == ["GATE-RUN", "POLICY"]
    status, problems = evidence.verify(cmap, manifest, located)
    assert problems == []
    assert status["sample"]["verified"] == 2 and status["sample"]["head_is_pinned_commit"]


def test_collection_is_deterministic(sample):
    cmap, located, _ = sample
    assert evidence.collect(cmap, located) == evidence.collect(cmap, located)


def test_a_changed_hash_in_the_manifest_is_rejected(sample):
    cmap, located, _ = sample
    manifest, _ = evidence.collect(cmap, located)
    manifest["evidence"]["GATE-RUN"]["sha256"] = "0" * 64
    _, problems = evidence.verify(cmap, manifest, located)
    assert error_codes(problems) == ["hash-mismatch"]


def test_evidence_edited_and_recommitted_under_an_old_manifest_is_rejected(sample):
    """Someone edits the report, commits, moves the pin, and keeps the old manifest."""
    cmap, located, repo = sample
    manifest, _ = evidence.collect(cmap, located)
    (repo / "reports" / "gate.json").write_text('{"verdict": "PASS", "edited": true}\n', encoding="utf-8", newline="\n")
    cmap.sources["sample"]["commit"] = commit_all(repo)
    _, problems = evidence.verify(cmap, manifest, located)
    assert error_codes(problems) == ["commit-mismatch", "hash-mismatch"]


def test_the_hash_is_of_the_committed_bytes_not_the_working_tree(sample):
    """An uncommitted edit does not change what is hashed. It is reported as a warning instead."""
    cmap, located, repo = sample
    manifest, _ = evidence.collect(cmap, located)
    (repo / "reports" / "gate.json").write_text('{"verdict": "FAIL"}\n', encoding="utf-8", newline="\n")
    status, problems = evidence.verify(cmap, manifest, located)
    assert error_codes(problems) == []
    assert warning_codes(problems) == ["evidence-changed-since-pin"]
    assert status["sample"]["evidence_changed_since_pin"] == ["reports/gate.json"]
    assert status["sample"]["verified"] == 2


def test_a_moved_head_is_a_warning_and_evidence_is_still_read_at_the_pin(sample):
    cmap, located, repo = sample
    manifest, _ = evidence.collect(cmap, located)
    (repo / "notes.txt").write_text("unrelated\n", encoding="utf-8")
    commit_all(repo)
    status, problems = evidence.verify(cmap, manifest, located)
    assert error_codes(problems) == []
    assert warning_codes(problems) == ["head-moved"]
    assert status["sample"]["verified"] == 2


def test_a_deleted_evidence_file_at_a_new_pin_is_dangling(sample):
    cmap, located, repo = sample
    manifest, _ = evidence.collect(cmap, located)
    (repo / "reports" / "gate.json").unlink()
    cmap.sources["sample"]["commit"] = commit_all(repo)
    _, problems = evidence.verify(cmap, manifest, located)
    assert "dangling-evidence" in error_codes(problems)


def test_a_directory_is_not_accepted_as_an_evidence_file(sample):
    cmap, located, _ = sample
    cmap.evidence["GATE-RUN"]["path"] = "reports"
    _, problems = evidence.collect(cmap, located)
    assert "dangling-evidence" in error_codes(problems)


def test_a_pin_that_does_not_exist_is_rejected(sample):
    cmap, located, _ = sample
    manifest, _ = evidence.collect(cmap, located)
    cmap.sources["sample"]["commit"] = "1" * 40
    _, problems = evidence.verify(cmap, manifest, located)
    assert "commit-not-found" in error_codes(problems)


def test_an_absent_repository_is_skipped_with_a_warning_on_verify(sample, tmp_path):
    cmap, located, _ = sample
    manifest, _ = evidence.collect(cmap, located)
    nowhere = evidence.locate_sources(cmap, tmp_path / "empty")
    assert nowhere == {"sample": None}
    status, problems = evidence.verify(cmap, manifest, nowhere)
    assert error_codes(problems) == []
    assert warning_codes(problems) == ["source-absent"]
    assert status["sample"] == {"present": False, "pinned_commit": cmap.sources["sample"]["commit"], "evidence_items": 2, "verified": 0}


def test_collection_refuses_to_run_without_every_repository(sample, tmp_path):
    cmap, _, _ = sample
    manifest, problems = evidence.collect(cmap, {"sample": None})
    assert error_codes(problems) == ["source-absent"]
    assert manifest["evidence"] == {}


def test_a_folder_that_is_not_a_git_repository_counts_as_absent(sample, tmp_path):
    cmap, _, _ = sample
    # A plain folder inside the throwaway repository: git would answer for it, and it still must not count.
    (tmp_path / "sample" / "nested" / "sample").mkdir(parents=True)
    assert evidence.locate_sources(cmap, tmp_path / "sample" / "nested") == {"sample": None}


def test_manifest_shape_is_checked_without_any_repository(sample):
    cmap, located, _ = sample
    manifest, _ = evidence.collect(cmap, located)
    assert evidence.check_manifest_shape(cmap, manifest) == []

    missing = copy.deepcopy(manifest)
    del missing["evidence"]["POLICY"]
    assert error_codes(evidence.check_manifest_shape(cmap, missing)) == ["manifest-missing-entry"]

    extra = copy.deepcopy(manifest)
    extra["evidence"]["OLD-ITEM"] = dict(extra["evidence"]["POLICY"])
    assert error_codes(evidence.check_manifest_shape(cmap, extra)) == ["manifest-stale-entry"]

    moved = copy.deepcopy(manifest)
    moved["evidence"]["POLICY"]["path"] = "security/other.toml"
    assert error_codes(evidence.check_manifest_shape(cmap, moved)) == ["manifest-stale-entry"]

    repinned = copy.deepcopy(cmap)
    repinned.sources["sample"]["commit"] = "2" * 40
    assert error_codes(evidence.check_manifest_shape(repinned, manifest)) == ["commit-mismatch"]

    assert error_codes(evidence.check_manifest_shape(cmap, {"schema": 99})) == ["bad-manifest"]
    assert error_codes(evidence.check_manifest_shape(cmap, [])) == ["bad-manifest"]


def test_rechecks_pass_fail_and_skip(sample):
    cmap, located, repo = sample
    cmap.sources["sample"]["rechecks"] = [
        {"id": "ok", "argv": ["python", "-c", "raise SystemExit(0)"]},
        {"id": "bad", "argv": ["python", "-c", "raise SystemExit(3)"]},
        {"id": "no-tool", "argv": ["a-program-that-is-not-installed", "--check"]},
    ]
    results, problems = evidence.run_rechecks(cmap, located)
    assert [(r["id"], r["status"]) for r in results] == [("ok", "pass"), ("bad", "fail"), ("no-tool", "skipped")]
    assert error_codes(problems) == ["recheck-failed"]

    # A repository that is not a clean checkout of the pin is not re-run: the result would describe other code.
    (repo / "scratch.txt").write_text("dirty\n", encoding="utf-8")
    results, problems = evidence.run_rechecks(cmap, located)
    assert {r["status"] for r in results} == {"skipped"} and problems == []


def test_rechecks_leave_the_repository_untouched(sample):
    cmap, located, repo = sample
    cmap.sources["sample"]["rechecks"] = [{"id": "ok", "argv": ["python", "-c", "import json"]}]
    evidence.run_rechecks(cmap, located)
    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, check=True)
    assert status.stdout == ""


def test_json_pointer_resolution():
    doc = {"verdict": "PASS", "summary": {"passed": 20, "ok": True}, "stages": [{"id": "a/b"}], "a/b": 1, "m~n": 2}
    assert resolve_pointer(doc, "") is doc
    assert resolve_pointer(doc, "/verdict") == "PASS"
    assert resolve_pointer(doc, "/summary/passed") == 20
    assert resolve_pointer(doc, "/stages/0/id") == "a/b"
    assert resolve_pointer(doc, "/a~1b") == 1
    assert resolve_pointer(doc, "/m~0n") == 2
    assert resolve_pointer(doc, "/stages/5") is MISSING
    assert resolve_pointer(doc, "/nope/deeper") is MISSING


def test_expectations_compare_type_as_well_as_value():
    data = b'{"passed": 1, "ok": true, "empty": []}'
    assert failed_expectations({"expect": [{"pointer": "/ok", "equals": True}, {"pointer": "/empty", "equals": []}]}, data) == []
    assert failed_expectations({"expect": [{"pointer": "/passed", "equals": True}]}, data) != []
    assert failed_expectations({"expect": [{"pointer": "/missing", "equals": None}]}, data) != []
    assert failed_expectations({"expect": [{"contains": "passed"}]}, data) == []
    assert failed_expectations({"expect": [{"contains": "failed"}]}, data) != []
    assert failed_expectations({"expect": [{"pointer": "/x", "equals": 1}]}, b"not json") != []
