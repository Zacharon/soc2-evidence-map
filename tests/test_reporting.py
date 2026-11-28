"""Reporting checks using an invented map and a local fixture repository."""

import json
import shutil

import pytest
import yaml

from conftest import CRITERIA, FIXTURES
from soc2map import cli, negative


@pytest.fixture(scope="module")
def fixture_verdicts():
    return negative.run_all(CRITERIA, FIXTURES)


@pytest.fixture
def reporting(sample, tmp_path, capsys, monkeypatch, fixture_verdicts):
    cmap, _, repo = sample
    root = tmp_path / "reporting"
    paths = cli.Paths(root)
    paths.map.parent.mkdir(parents=True)
    for source, dest in (
        (FIXTURES / "good" / "control-map.yaml", paths.map),
        (CRITERIA, paths.criteria),
        (CRITERIA.with_name("published-ids.txt"), paths.criteria.with_name("published-ids.txt")),
    ):
        shutil.copyfile(source, dest)
    sources = (FIXTURES / "_sources.yaml").read_text(encoding="utf-8")
    paths.sources.write_text(sources.replace("0" * 40, cmap.sources["sample"]["commit"]), encoding="utf-8")
    paths.readme.write_text(
        "# Fixture\n\n<!-- BEGIN GENERATED: summary -->\n<!-- END GENERATED: summary -->\n"
        "\n<!-- BEGIN GENERATED: gaps -->\n<!-- END GENERATED: gaps -->\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(cli.negative, "run_all", lambda *_: fixture_verdicts)
    empty = tmp_path / "empty"
    empty.mkdir()

    def call(*args, sources_root=empty):
        code = cli.main([*args, "--sources-root", str(sources_root)], root=root)
        return code, capsys.readouterr()

    code, output = call("--collect", "--date", "2031-02-03", sources_root=repo.parent)
    assert code == 0, output
    return paths, call


@pytest.mark.parametrize("content", ["{", "[]", "", "null", '{"collected_on": "2031-02-03", "rechecks": [null]}'])
def test_malformed_collection_has_a_structured_cli_error(reporting, content):
    paths, call = reporting
    paths.collection.write_text(content, encoding="utf-8")
    readme_before = paths.readme.read_bytes()

    code, output = call("--json", "--check")

    assert code == 2
    assert "evidence/collection.json" in json.loads(output.out)["error"]
    assert not output.err
    assert paths.readme.read_bytes() == readme_before
    assert paths.collection.read_text(encoding="utf-8") == content


def test_previous_collection_cannot_supply_rechecks_for_different_pins(reporting):
    paths, call = reporting
    collection = json.loads(paths.collection.read_text(encoding="utf-8"))
    collection["sources"]["sample"]["pinned_commit"] = "f" * 40
    collection["rechecks_run"] = True
    collection["rechecks"] = [{"status": "pass"}]
    paths.collection.write_text(json.dumps(collection), encoding="utf-8")

    code, output = call("--json")
    result = json.loads(output.out)

    assert code == 0
    assert result["collection_status"] == "different-source-pins-or-counts"
    assert result["collection"] == collection
    assert result["evidence_reverified"] == 0
    readme = paths.readme.read_text(encoding="utf-8")
    assert "records different source pins or evidence counts" in readme
    assert "commands passed" not in readme


def test_missing_collection_and_incomplete_provenance_have_different_statuses(reporting):
    paths, call = reporting
    paths.collection.write_text('{"collected_on": "2031-02-03"}', encoding="utf-8")
    code, output = call("--json")
    assert code == 0
    assert json.loads(output.out)["collection_status"] == "unbound-source-pins-or-counts"

    paths.collection.unlink()
    code, output = call("--json")
    assert code == 0
    result = json.loads(output.out)
    assert result["collection_status"] == "missing"
    assert result["collection"] is None


@pytest.mark.parametrize(("states", "caption"), [
    (["pass", "skipped"], "1 of 1 cheap re-run commands passed in that collection. 1 skipped."),
    (["skipped"], "No re-run commands were executed in that collection. 1 skipped."),
])
def test_skipped_rechecks_are_visible(reporting, states, caption):
    paths, call = reporting
    collection = json.loads(paths.collection.read_text(encoding="utf-8"))
    collection["rechecks_run"] = True
    collection["rechecks"] = [{"status": state} for state in states]
    paths.collection.write_text(json.dumps(collection), encoding="utf-8")

    code, output = call()

    assert code == 0
    assert caption in output.out
    assert caption in paths.readme.read_text(encoding="utf-8")
    assert call("--check")[0] == 0


def test_gap_report_retains_every_request_for_a_split_category(reporting):
    paths, call = reporting
    control_map = yaml.safe_load(paths.map.read_text(encoding="utf-8"))
    other = next(gap for gap in control_map["not_evidenced"] if gap["id"] == "GAP-OTHER")
    other["series"].remove("A1")
    for suffix, ids, request in (
        ("CAPACITY", ["A1.1"], "Invented capacity review record."),
        ("RECOVERY", ["A1.2", "A1.3"], "Invented recovery review record."),
    ):
        control_map["not_evidenced"].append({
            "id": f"GAP-{suffix}",
            "criteria": ids,
            "reach": "category-not-in-scope",
            "why": "Invented scope decision.",
            "auditor_would_ask_for": request,
        })
    paths.map.write_text(yaml.safe_dump(control_map), encoding="utf-8")

    assert call()[0] == 0
    gap_report = (paths.reports / "gaps.md").read_text(encoding="utf-8")
    row = next(line for line in gap_report.splitlines() if line.startswith("| Availability | 3 |"))
    assert "A1.1. Invented capacity review record." in row
    assert "A1.2, A1.3. Invented recovery review record." in row
    assert call("--check")[0] == 0


@pytest.mark.parametrize("malformed, expected_problem", [
    ("document", "bad-manifest"),
    ("entries", "bad-manifest"),
    ("entry", "manifest-missing-entry"),
])
def test_bad_manifest_shape_is_a_rejection_without_writes(reporting, malformed, expected_problem):
    paths, call = reporting
    manifest = json.loads(paths.manifest.read_text(encoding="utf-8"))
    if malformed == "document":
        manifest = [manifest]
    elif malformed == "entries":
        manifest["evidence"] = 42
    else:
        manifest["evidence"]["GATE-RUN"] = 42
    paths.manifest.write_text(json.dumps(manifest), encoding="utf-8")
    tracked_outputs = [paths.readme, paths.manifest, paths.collection, *paths.reports.iterdir()]
    before = {path: path.read_bytes() for path in tracked_outputs}

    code, output = call("--json")

    assert code == 1
    result = json.loads(output.out)
    assert not result["ok"] and not output.err
    assert {p["code"] for p in result["problems"] if p["severity"] == "error"} == {expected_problem}
    assert {path: path.read_bytes() for path in tracked_outputs} == before


def test_unavailable_pin_is_distinct_from_an_absent_source(reporting):
    paths, call = reporting
    source_root = paths.root.parent
    code, output = call("--json", "--check", sources_root=source_root)
    assert code == 0
    assert json.loads(output.out)["sources"]["sample"]["pin_available"] is True
    code, output = call("--json", "--check")
    assert code == 0
    assert json.loads(output.out)["sources"]["sample"]["pin_available"] is None

    manifest = json.loads(paths.manifest.read_text(encoding="utf-8"))
    absent_pin = "a" * 40
    original = manifest["sources"]["sample"]["commit"]
    paths.sources.write_text(paths.sources.read_text(encoding="utf-8").replace(original, absent_pin), encoding="utf-8")
    paths.manifest.write_text(json.dumps(manifest).replace(original, absent_pin), encoding="utf-8")

    code, output = call("--json", sources_root=source_root)
    result = json.loads(output.out)
    assert code == 1
    assert result["sources"]["sample"]["pin_available"] is False
    assert result["evidence_reverified"] == 0
    assert {p["code"] for p in result["problems"]} == {"commit-not-found"}
    code, output = call(sources_root=source_root)
    assert code == 1
    assert "PIN UNAVAILABLE, 2 items not re-verified" in output.out
    assert "HEAD has moved" not in output.out
