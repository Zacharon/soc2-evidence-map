"""Shared helpers. Tests build throwaway git repositories; none of them needs the real evidence repositories."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from soc2map import evidence, negative  # noqa: E402
from soc2map.model import load_map, validate  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "negative"
CRITERIA = ROOT / "controls" / "criteria.yaml"
SOURCE_NAMES = ("secure-pipeline", "cloud-baseline", "vuln-fix-log", "secure-app", "threat-models")


def commit_all(repo: Path, message: str = "change") -> str:
    for step in (["add", "-A"], ["commit", "-q", "-m", message]):
        subprocess.run(["git", "-C", str(repo), *negative._GIT_IDENTITY, *step], check=True, capture_output=True)
    return evidence.head_commit(repo)


@pytest.fixture
def sample(tmp_path):
    """The `good` fixture map, loaded against a fresh throwaway repository. Returns (cmap, located, repo_dir)."""
    repo = tmp_path / "sample"
    commit = negative.make_repo(FIXTURES / "_repo", repo)
    cmap = load_map(FIXTURES / "good" / "control-map.yaml", FIXTURES / "_sources.yaml", CRITERIA)
    cmap.sources["sample"]["commit"] = commit
    cmap.problems = validate(cmap)
    assert not cmap.problems
    return cmap, evidence.locate_sources(cmap, tmp_path), repo


@pytest.fixture
def repo_copy(tmp_path):
    """A copy of this repository's own files, so a test can damage them and run demo.py against the copy."""
    dest = tmp_path / "copy"
    ignore = shutil.ignore_patterns(".venv", ".git", "__pycache__", ".pytest_cache")
    shutil.copytree(ROOT, dest, ignore=ignore)
    return dest


def run_demo(root: Path, *args: str, sources_root: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run demo.py in `root`. Unless told otherwise it searches an empty folder, so every evidence repository is absent."""
    empty = root.parent / "no-sources-here"
    empty.mkdir(exist_ok=True)
    command = [sys.executable, "demo.py", *args, "--sources-root", str(sources_root or empty)]
    return subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)


def real_sources_root() -> Path | None:
    """The folder holding the real evidence repositories, if all of them are there."""
    parent = ROOT.parent
    return parent if all(evidence.is_git_repo(parent / name) for name in SOURCE_NAMES) else None
