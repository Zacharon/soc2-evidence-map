"""demo.py end to end: on the committed tree, on damaged copies, and against the real evidence when it is there."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conftest import CRITERIA, FIXTURES, ROOT, SOURCE_NAMES, real_sources_root, run_demo
from soc2map import cli, evidence, negative
from soc2map.model import load_map


@pytest.fixture(scope="session")
def negative_result():
    """The real negative-control run, done once. The in-process tests below reuse it; the subprocess tests do not."""
    return negative.run_all(CRITERIA, FIXTURES)


@pytest.fixture
def in_copy(repo_copy, tmp_path, negative_result, monkeypatch, capsys):
    """Run the command line in-process against a copy of this repository, with no evidence repository in reach."""
    monkeypatch.setattr(cli.negative, "run_all", lambda *_: negative_result)
    monkeypatch.delenv("EVIDENCE_SOURCES_ROOT", raising=False)
    empty = tmp_path / "no-sources-here"
    empty.mkdir()

    def call(*args: str, sources_root: Path | None = None):
        code = cli.main(["--json", *args, "--sources-root", str(sources_root or empty)], root=repo_copy)
        return code, json.loads(capsys.readouterr().out)

    call.root = repo_copy
    return call


def codes(result, severity="error"):
    return sorted({p["code"] for p in result.get("problems", []) if p["severity"] == severity})


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not found in {path.name}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


# ---- the committed tree, as CI sees it (subprocess, nothing stubbed) -----------


def test_committed_tree_passes_the_offline_check_with_no_evidence_repository():
    done = run_demo(ROOT, "--check", "--json")
    assert done.returncode == 0, done.stdout + done.stderr
    result = json.loads(done.stdout)
    assert result["ok"] and codes(result) == []
    assert result["sources_absent"] == sorted(SOURCE_NAMES)
    assert result["evidence_reverified"] == 0
    assert codes(result, "warning") == ["source-absent"]
    assert result["files_written"] == []
    controls = result["summary"]["negative_controls"]
    assert controls["ok"] and controls["rejected"] == controls["total"] >= 4


def test_text_output_says_plainly_that_hashes_were_not_reverified():
    done = run_demo(ROOT, "--check")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "NOT FOUND" in done.stdout and "not re-verified" in done.stdout
    assert "not an audit" in done.stdout
    assert "Result: OK" in done.stdout


def test_usage_errors_exit_2():
    assert run_demo(ROOT, "--collect", "--check").returncode == 2
    assert run_demo(ROOT, "--check", "--source", "no-equals-sign").returncode == 2
    unknown = run_demo(ROOT, "--check", "--source", "not-a-source=somewhere")
    assert unknown.returncode == 2 and "not in sources.yaml" in unknown.stderr


# ---- damaged copies (in-process) ----------------------------------------------------


def test_a_clean_copy_is_accepted_and_strict_mode_fails_on_absent_repositories(in_copy):
    code, result = in_copy("--check")
    assert code == 0 and result["ok"]
    code, result = in_copy("--check", "--strict")
    assert code == 1 and not result["ok"] and codes(result) == []


def test_negative_control_a_stale_report_is_detected_and_then_regenerated(in_copy):
    edit(in_copy.root / "reports" / "gaps.md", "have none", "have plenty")
    code, result = in_copy("--check")
    assert code == 1 and codes(result) == ["stale-output"]
    assert [p["where"] for p in result["problems"] if p["code"] == "stale-output"] == ["reports/gaps.md"]
    code, result = in_copy()
    assert code == 0 and result["files_written"] == ["reports/gaps.md"]
    assert in_copy("--check")[0] == 0


def test_negative_control_an_edited_readme_number_is_detected(in_copy):
    edit(in_copy.root / "README.md", "| Controls with operating evidence | 0 |", "| Controls with operating evidence | 18 |")
    code, result = in_copy("--check")
    assert code == 1
    assert [p["where"] for p in result["problems"] if p["code"] == "stale-output"] == ["README.md"]


def test_negative_control_a_manifest_that_does_not_match_the_map_is_rejected_offline(in_copy):
    manifest_path = in_copy.root / "evidence" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    del manifest["evidence"]["SP-GATE-RUN"]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    code, result = in_copy("--check")
    assert code == 1 and "manifest-missing-entry" in codes(result)


def test_negative_control_moving_a_pin_without_recollecting_is_rejected_offline(in_copy):
    sources = in_copy.root / "controls" / "sources.yaml"
    first_pin = re.search(r"commit: [0-9a-f]{40}", sources.read_text(encoding="utf-8")).group(0)
    edit(sources, first_pin, "commit: " + "a" * 40)
    code, result = in_copy("--check")
    assert code == 1 and "commit-mismatch" in codes(result)


def test_negative_control_a_broken_map_stops_the_run_before_anything_is_written(in_copy):
    edit(in_copy.root / "controls" / "control-map.yaml", "criteria: [CC8.1]", "criteria: [CC8.2]")
    before = (in_copy.root / "reports" / "matrix.md").read_bytes()
    code, result = in_copy()
    assert code == 1 and codes(result) == ["unknown-criterion"]
    assert (in_copy.root / "reports" / "matrix.md").read_bytes() == before


def test_collect_without_the_repositories_writes_nothing(in_copy):
    before = (in_copy.root / "evidence" / "manifest.json").read_bytes()
    code, result = in_copy("--collect")
    assert code == 1 and codes(result) == ["source-absent"]
    assert "Nothing was written" in result["note"]
    assert (in_copy.root / "evidence" / "manifest.json").read_bytes() == before


def test_a_file_that_is_not_yaml_is_a_cannot_run_error(in_copy):
    (in_copy.root / "controls" / "control-map.yaml").write_text("controls: [unclosed\n", encoding="utf-8")
    code, result = in_copy("--check")
    assert code == 2 and "not valid YAML" in result["error"]


def test_generated_reports_carry_no_date_and_no_machine_detail():
    for name in ("matrix.md", "gaps.md", "summary.json"):
        text = (ROOT / "reports" / name).read_text(encoding="utf-8")
        assert not re.search(r"\b20\d\d-\d\d-\d\d\b", text), f"{name} contains a date"
    manifest = (ROOT / "evidence" / "manifest.json").read_text(encoding="utf-8")
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", manifest)
    collection = json.loads((ROOT / "evidence" / "collection.json").read_text(encoding="utf-8"))
    dated = [key for key, value in collection.items() if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", value)]
    assert dated == ["collected_on"]


# ---- against the real evidence repositories, when they are side by side ---------------

needs_real_sources = pytest.mark.skipif(
    real_sources_root() is None,
    reason="the evidence repositories are not next to this one (expected in CI and in a lone clone)",
)


@needs_real_sources
def test_real_evidence_matches_the_committed_manifest(in_copy):
    code, result = in_copy("--check", sources_root=real_sources_root())
    assert codes(result) == [], result["problems"]
    assert code == 0
    assert result["sources_absent"] == []
    assert result["evidence_reverified"] == result["summary"]["evidence_items"]["total"]


@needs_real_sources
def test_negative_control_a_tampered_hash_in_the_real_manifest_is_rejected(in_copy):
    manifest_path = in_copy.root / "evidence" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["evidence"]["CB-RESULTS"]["sha256"] = "f" * 64
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    code, result = in_copy("--check", sources_root=real_sources_root())
    # The matrix prints the recorded hash, so it is reported as stale too. That is correct, not a second defect.
    assert code == 1 and "hash-mismatch" in codes(result)
    assert set(codes(result)) <= {"hash-mismatch", "stale-output"}
    assert [p["where"] for p in result["problems"] if p["code"] == "hash-mismatch"] == ["evidence.CB-RESULTS"]


@needs_real_sources
def test_recollecting_on_another_day_changes_only_the_collection_record(in_copy):
    """Two collections taken back to back, so the evidence repositories are in the same state for both.

    Finding 6 of the cross-vendor review: the first version compared a fresh collection with the committed one.
    Whether a repository is clean or has moved past its pin legitimately differs between those, so the test
    failed while the evidence repositories were being edited. Only the date may differ between these two.
    """
    root = in_copy.root
    committed_manifest = (root / "evidence" / "manifest.json").read_bytes()

    def collect(date):
        code, result = in_copy("--collect", "--date", date, sources_root=real_sources_root())
        assert code == 0, result["problems"]
        return (
            (root / "evidence" / "manifest.json").read_bytes(),
            json.loads((root / "evidence" / "collection.json").read_text(encoding="utf-8")),
            {p.name: p.read_bytes() for p in (root / "reports").iterdir()},
        )

    manifest_a, collection_a, reports_a = collect("2031-02-03")
    manifest_b, collection_b, reports_b = collect("2031-02-04")
    # Evidence is read at the pins, so the manifest matches the committed one whatever the working trees hold.
    assert manifest_a == manifest_b == committed_manifest
    assert reports_a == reports_b
    changed = sorted(k for k in collection_b if collection_b[k] != collection_a.get(k))
    assert changed == ["collected_on"]
    assert (collection_a["collected_on"], collection_b["collected_on"]) == ("2031-02-03", "2031-02-04")


@needs_real_sources
def test_negative_control_an_existing_but_unrelated_file_is_rejected(in_copy):
    """Finding 5 of the cross-vendor review: SA-CRYPTO redirected to SECURITY.md used to be collected without error."""
    edit(in_copy.root / "controls" / "control-map.yaml", "    path: public/js/crypto.js\n", "    path: SECURITY.md\n")
    before = (in_copy.root / "evidence" / "manifest.json").read_bytes()
    code, result = in_copy("--collect", "--date", "2031-02-03", sources_root=real_sources_root())
    assert code == 1 and codes(result) == ["expectation-failed"]
    assert {p["where"] for p in result["problems"] if p["severity"] == "error"} == {"evidence.SA-CRYPTO"}
    assert (in_copy.root / "evidence" / "manifest.json").read_bytes() == before


@needs_real_sources
def test_each_items_expectations_reject_every_other_evidence_file():
    """An expectation must tie the file to its control. Pointed at any other evidence file, it has to fail."""
    cmap = load_map(ROOT / "controls" / "control-map.yaml", ROOT / "controls" / "sources.yaml", CRITERIA)
    blobs = {}
    for eid, item in cmap.evidence.items():
        source = cmap.sources[item["repo"]]
        blobs[eid] = evidence.read_blob(real_sources_root() / source["dir"], source["commit"], item["path"])
        assert blobs[eid] is not None, eid
    for eid, item in cmap.evidence.items():
        assert evidence.failed_expectations(item, blobs[eid]) == [], eid
        accepted = [other for other, data in blobs.items() if other != eid and not evidence.failed_expectations(item, data)]
        assert accepted == [], f"{eid}'s expectations also accept {accepted}"


def _ctl04_and_policy_expectation():
    cmap = load_map(ROOT / "controls" / "control-map.yaml", ROOT / "controls" / "sources.yaml", CRITERIA)
    statement = " ".join(next(c for c in cmap.controls if c["id"] == "CTL-04")["statement"].split())
    quoted = [e["contains"] for e in cmap.evidence["SP-POLICY"]["expect"] if "contains" in e and e["contains"].startswith("unfixed")]
    return cmap, statement, quoted


def test_ctl04_states_the_threshold_that_the_policy_expectation_pins():
    """Finding 3 of the cross-vendor review: CTL-04 must state the threshold the pinned policy has.

    At the first pin the policy only reported unfixed findings. At the current pin it fails them, and UNKNOWN too.
    """
    _, statement, quoted = _ctl04_and_policy_expectation()
    assert quoted == ['unfixed = "fail"'], "SP-POLICY must quote the policy's unfixed setting"
    assert "CRITICAL, HIGH or UNKNOWN finding fails the build" in statement
    assert "whether or not a fix is published" in statement
    assert "only reported" not in statement
    assert "exception register" in statement and "fixtures/insecure" in statement


@needs_real_sources
def test_ctl04_statement_matches_the_policy_at_the_pinned_commit():
    import tomllib

    cmap, statement, _ = _ctl04_and_policy_expectation()
    source = cmap.sources["secure-pipeline"]
    policy = tomllib.loads(
        evidence.read_blob(real_sources_root() / source["dir"], source["commit"], "security/policy.toml").decode("utf-8")
    )
    named = " or ".join([", ".join(policy["gate"]["fail_on"][:-1]), policy["gate"]["fail_on"][-1]])
    assert f"{named} finding fails the build" in statement
    if policy["gate"]["unfixed"] == "report":
        assert "no published fix is only reported" in statement
    else:
        assert "whether or not a fix is published" in statement and "only reported" not in statement
    assert policy["stages"]["sast"]["min_confidence"] == "MEDIUM" and "only at MEDIUM confidence or higher" in statement
    assert f"at least {policy['exceptions']['min_reason_chars']} characters" in statement
    assert policy["stages"]["sast"]["also_fail_on"] == ["MEDIUM"] and "MEDIUM" in statement
    assert f"at most {policy['exceptions']['max_days']} days" in statement
    assert [x["path"] for x in policy["scan"]["path_exclusions"]] == ["fixtures/insecure"]
