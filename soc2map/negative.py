"""Negative controls: maps and evidence the collector must reject.

A collector that accepts the real map has shown little. Each folder under
`tests/fixtures/negative/` holds a control map with one deliberate defect and
names, in `case.yaml`, the problem code the collector must report for it. A
case counts as rejected only if that code is reported and no other error is,
so a fixture cannot pass by failing for the wrong reason. The `good` case has
no defect and must produce no error at all, which shows the fixtures are
otherwise valid.

Each case runs the real pipeline (load, validate, collect or read a manifest,
verify) against a throwaway git repository built from the fixture's files.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import yaml

from . import evidence
from .model import PUBLISHED_IDS_FILE, MapError, load_map, validate

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "negative"
PIN_PLACEHOLDER = "@PINNED-COMMIT@"
_GIT_IDENTITY = ["-c", "user.name=fixture", "-c", "user.email=fixture", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]


class FixtureError(Exception):
    """The negative controls could not be run at all."""


def make_repo(tree: Path, dest: Path) -> str:
    """Copy `tree` to `dest`, commit it, and return the commit id."""
    shutil.copytree(tree, dest)
    steps = (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "fixture"])
    for step in steps:
        done = subprocess.run(["git", "-C", str(dest), *_GIT_IDENTITY, *step], capture_output=True, check=False)
        if done.returncode != 0:
            raise FixtureError(f"git {step[0]} failed in a fixture repository: {done.stderr.decode(errors='replace').strip()}")
    commit = evidence.head_commit(dest)
    if commit is None:
        raise FixtureError("fixture repository has no commit")
    return commit


def case_dirs(fixtures: Path = FIXTURES) -> list[Path]:
    return sorted(p for p in fixtures.iterdir() if p.is_dir() and not p.name.startswith("_"))


def run_case(case: Path, criteria_path: Path, fixtures: Path = FIXTURES) -> dict[str, Any]:
    """Run one fixture through the pipeline and report which problem codes came out."""
    spec = yaml.safe_load((case / "case.yaml").read_text(encoding="utf-8"))
    expected = spec.get("rejects")  # None for the good case
    tree = case / "repo" if (case / "repo").is_dir() else fixtures / "_repo"
    sources_path = case / "sources.yaml" if (case / "sources.yaml").is_file() else fixtures / "_sources.yaml"
    # A case may bring its own criteria registry. It is always checked against
    # the repository's frozen published list, never against one of its own.
    published_path = criteria_path.parent / PUBLISHED_IDS_FILE
    case_criteria = case / "criteria.yaml" if (case / "criteria.yaml").is_file() else criteria_path
    with tempfile.TemporaryDirectory(prefix="evidence-fixture-", ignore_cleanup_errors=True) as tmp:
        commit = make_repo(tree, Path(tmp) / "sample")
        try:
            cmap = load_map(case / "control-map.yaml", sources_path, case_criteria, published_path)
        except MapError as exc:
            raise FixtureError(f"{case.name}: {exc}") from exc
        for source in cmap.sources.values():
            source["commit"] = commit
        cmap.problems = validate(cmap)
        problems = list(cmap.problems)
        if not cmap.errors:
            located = evidence.locate_sources(cmap, Path(tmp))
            recorded = case / "manifest.json"
            collect_problems: list = []
            if recorded.is_file():
                manifest = json.loads(recorded.read_text(encoding="utf-8").replace(PIN_PLACEHOLDER, commit))
            else:
                manifest, collect_problems = evidence.collect(cmap, located)
                problems += collect_problems
            # As in the command line: a collection with errors writes no manifest,
            # so there is nothing to verify against.
            if not any(p.severity == "error" for p in collect_problems):
                _, verify_problems = evidence.verify(cmap, manifest, located)
                problems += verify_problems
    codes = sorted({p.code for p in problems if p.severity == "error"})
    if expected is None:
        ok = not codes
    else:
        ok = codes == [expected]
    return {
        "case": case.name,
        "claim": " ".join(str(spec.get("claim") or "").split()),
        "must_be_rejected_with": expected,
        "reported": codes,
        "result": ("accepted" if ok else "NOT ACCEPTED") if expected is None else ("rejected" if ok else "MISSED"),
        "ok": ok,
    }


def run_all(criteria_path: Path, fixtures: Path = FIXTURES) -> dict[str, Any]:
    if not fixtures.is_dir():
        raise FixtureError(f"fixture folder {fixtures.name} is missing")
    if shutil.which("git") is None:
        raise FixtureError("git is not on PATH; the negative controls build throwaway git repositories")
    cases = [run_case(case, criteria_path, fixtures) for case in case_dirs(fixtures)]
    negative = [c for c in cases if c["must_be_rejected_with"] is not None]
    positive = [c for c in cases if c["must_be_rejected_with"] is None]
    return {
        "total": len(negative),
        "rejected": sum(1 for c in negative if c["ok"]),
        "positive_control_accepted": bool(positive) and all(c["ok"] for c in positive),
        "ok": bool(negative) and bool(positive) and all(c["ok"] for c in cases),
        "cases": cases,
    }
