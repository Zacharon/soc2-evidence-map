"""The CI workflow: pinned actions, a read-only token, and actionlint. Each check has a fixture it must fail on."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from conftest import ROOT

WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
BAD = ROOT / "tests" / "fixtures" / "workflows"
_USES = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)(.*)$")
_PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def pin_problems(path: Path) -> list[str]:
    """Every way this workflow breaks the pinning and permission rules."""
    problems = []
    text = path.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        match = _USES.match(line)
        if not match:
            continue
        target, rest = match.groups()
        if target.startswith("./"):
            continue
        if not _PINNED.match(target):
            problems.append(f"line {number}: {target} is not pinned to a full commit id")
        elif not re.search(r"#\s*v\d", rest):
            problems.append(f"line {number}: {target} has no version comment")
    document = yaml.safe_load(text)
    if document.get("permissions") != {"contents": "read"}:
        problems.append("top-level permissions must be exactly `contents: read`")
    triggers = document.get(True, document.get("on")) or {}
    if "pull_request_target" in triggers:
        problems.append("pull_request_target is not allowed")
    for name, job in (document.get("jobs") or {}).items():
        if "permissions" in job:
            problems.append(f"job {name} widens permissions")
        for step in job.get("steps") or []:
            if "${{" in str(step.get("run") or ""):
                problems.append(f"job {name}: an expression is interpolated into a run script")
    return problems


def actionlint() -> str | None:
    return os.environ.get("ACTIONLINT_BIN") or shutil.which("actionlint")


def test_there_is_a_workflow():
    assert [p.name for p in WORKFLOWS] == ["ci.yml"]


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_is_pinned_and_read_only(workflow):
    assert pin_problems(workflow) == []


def test_negative_control_the_pin_check_rejects_a_loose_workflow():
    problems = "\n".join(pin_problems(BAD / "unpinned.yml"))
    for expected in ("not pinned", "no version comment", "permissions", "pull_request_target", "widens", "interpolated"):
        assert expected in problems


def test_workflow_runs_the_tests_and_the_offline_check():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "python -m pytest" in text and "python demo.py --check" in text
    assert "--require-hashes" in text and "sha256sum --check" in text


@pytest.mark.skipif(actionlint() is None, reason="actionlint not found; set ACTIONLINT_BIN or put it on PATH")
def test_actionlint_accepts_the_workflow_and_rejects_the_invalid_fixture():
    good = subprocess.run([actionlint(), *map(str, WORKFLOWS)], capture_output=True, text=True, check=False)
    assert good.returncode == 0, good.stdout + good.stderr
    bad = subprocess.run([actionlint(), str(BAD / "invalid.yml")], capture_output=True, text=True, check=False)
    assert bad.returncode != 0, "actionlint accepted a workflow with an undefined context"
