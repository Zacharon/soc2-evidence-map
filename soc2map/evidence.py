"""Read evidence from the pinned commits, hash it, and compare it with the manifest.

Evidence is always read from git at the pinned commit (`git cat-file blob
COMMIT:PATH`), never from the working tree. That makes the hash the same on
every platform whatever the line-ending settings are, and it means an
uncommitted edit cannot change what is recorded.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .model import ControlMap, Problem

MANIFEST_SCHEMA = 1
RECHECK_TIMEOUT_SECONDS = 300


# ---- git -------------------------------------------------------------------


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False)


def is_git_repo(path: Path) -> bool:
    """True only for the top folder of a repository, not for a plain folder that sits inside one."""
    return (path / ".git").exists() and git(path, "rev-parse", "--git-dir").returncode == 0


def head_commit(repo: Path) -> str | None:
    done = git(repo, "rev-parse", "--verify", "HEAD")
    return done.stdout.decode().strip() if done.returncode == 0 else None


def commit_exists(repo: Path, commit: str) -> bool:
    return git(repo, "cat-file", "-e", f"{commit}^{{commit}}").returncode == 0


def read_blob(repo: Path, commit: str, path: str) -> bytes | None:
    """The file's bytes as committed, or None if it is not a file at that commit."""
    done = git(repo, "cat-file", "blob", f"{commit}:{path}")
    return done.stdout if done.returncode == 0 else None


def worktree_clean(repo: Path) -> bool:
    done = git(repo, "status", "--porcelain")
    return done.returncode == 0 and not done.stdout.strip()


def changed_since(repo: Path, commit: str, paths: list[str]) -> list[str]:
    """Paths whose working-tree content differs from the pinned commit."""
    if not paths:
        return []
    done = git(repo, "diff", "--name-only", commit, "--", *paths)
    if done.returncode != 0:
        return []
    return sorted(line for line in done.stdout.decode().splitlines() if line)


# ---- where the repositories are ---------------------------------------------


def locate_sources(cmap: ControlMap, root: Path, overrides: dict[str, Path] | None = None) -> dict[str, Path | None]:
    """Source name -> its folder, or None when it is not there (or is not a git repository)."""
    located: dict[str, Path | None] = {}
    for name, source in cmap.sources.items():
        candidate = (overrides or {}).get(name) or root / str(source.get("dir") or name)
        located[name] = candidate if is_git_repo(candidate) else None
    return located


# ---- expectations ------------------------------------------------------------


class _Missing:
    def __repr__(self) -> str:
        return "<missing>"


MISSING = _Missing()


def resolve_pointer(document: Any, pointer: str) -> Any:
    """RFC 6901 JSON pointer. Returns MISSING when the path does not exist."""
    if pointer == "":
        return document
    current = document
    for raw in pointer.lstrip("/").split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and token in current:
            current = current[token]
        elif isinstance(current, list) and token.isdigit() and int(token) < len(current):
            current = current[int(token)]
        else:
            return MISSING
    return current


def failed_expectations(item: dict[str, Any], data: bytes) -> list[str]:
    """One message per expectation the file does not meet."""
    failures: list[str] = []
    text = data.decode("utf-8", errors="replace")
    document: Any = MISSING
    for expectation in item.get("expect") or []:
        if "contains" in expectation:
            if str(expectation["contains"]) not in text:
                failures.append(f"does not contain {expectation['contains']!r}")
            continue
        if document is MISSING:
            try:
                document = json.loads(text)
            except ValueError:
                failures.append("is not JSON, so a pointer expectation cannot be checked")
                break
        found = resolve_pointer(document, str(expectation["pointer"]))
        wanted = expectation["equals"]
        if found is MISSING or found != wanted or type(found) is not type(wanted):
            failures.append(f"{expectation['pointer']} is {found!r}, expected {wanted!r}")
    return failures


# ---- collect -----------------------------------------------------------------


def _pinned(cmap: ControlMap, repo_name: str) -> str:
    return str(cmap.sources[repo_name]["commit"])


def _read_evidence(
    cmap: ControlMap, located: dict[str, Path | None], eid: str, problems: list[Problem]
) -> bytes | None:
    """Bytes of one evidence file at its pinned commit. Adds a problem and returns None if it is not there."""
    item = cmap.evidence[eid]
    repo_dir = located[item["repo"]]
    assert repo_dir is not None
    commit = _pinned(cmap, item["repo"])
    data = read_blob(repo_dir, commit, item["path"])
    if data is None:
        problems.append(
            Problem(
                "dangling-evidence",
                f"evidence.{eid}",
                f"{item['repo']}:{item['path']} is not a file at pinned commit {commit[:10]}",
            )
        )
        return None
    for failure in failed_expectations(item, data):
        problems.append(Problem("expectation-failed", f"evidence.{eid}", f"{item['repo']}:{item['path']} {failure}"))
    return data


def _usable_sources(cmap: ControlMap, located: dict[str, Path | None], problems: list[Problem]) -> set[str]:
    """Present sources whose pinned commit exists. A present source with an unknown pin is an error."""
    usable: set[str] = set()
    for name, repo_dir in located.items():
        if repo_dir is None:
            continue
        commit = _pinned(cmap, name)
        if commit_exists(repo_dir, commit):
            usable.add(name)
        else:
            problems.append(
                Problem("commit-not-found", f"sources.{name}", f"pinned commit {commit[:10]} does not exist in that repository")
            )
    return usable


def collect(cmap: ControlMap, located: dict[str, Path | None]) -> tuple[dict[str, Any], list[Problem]]:
    """Build a manifest from the pinned commits. Every source must be present."""
    problems: list[Problem] = []
    for name, repo_dir in located.items():
        if repo_dir is None:
            problems.append(
                Problem("source-absent", f"sources.{name}", "collection needs every evidence repository; this one was not found")
            )
    usable = _usable_sources(cmap, located, problems)
    entries: dict[str, Any] = {}
    for eid in sorted(cmap.evidence):
        item = cmap.evidence[eid]
        if item.get("repo") not in usable:
            continue
        data = _read_evidence(cmap, located, eid, problems)
        if data is None:
            continue
        entries[eid] = {
            "repo": item["repo"],
            "path": item["path"],
            "commit": _pinned(cmap, item["repo"]),
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
        }
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "note": "Generated by `python demo.py --collect`. Hashes are of the file bytes as committed at each pinned commit.",
        "sources": {name: {"commit": _pinned(cmap, name)} for name in sorted(cmap.sources)},
        "evidence": entries,
    }
    return manifest, problems


# ---- verify ------------------------------------------------------------------


def check_manifest_shape(cmap: ControlMap, manifest: Any) -> list[Problem]:
    """Does the manifest describe this map? Needs no evidence repository."""
    problems: list[Problem] = []
    if not isinstance(manifest, dict) or manifest.get("schema") != MANIFEST_SCHEMA:
        return [Problem("bad-manifest", "manifest", f"expected a manifest with schema {MANIFEST_SCHEMA}")]
    entries = manifest.get("evidence")
    if not isinstance(entries, dict):
        return [Problem("bad-manifest", "manifest", "`evidence` must be a mapping")]
    for eid, item in cmap.evidence.items():
        entry = entries.get(eid)
        where = f"evidence.{eid}"
        if not isinstance(entry, dict):
            problems.append(Problem("manifest-missing-entry", where, "the map lists this item and the manifest does not; re-collect"))
            continue
        if entry.get("repo") != item.get("repo") or entry.get("path") != item.get("path"):
            problems.append(
                Problem("manifest-stale-entry", where, "the manifest recorded a different repository or path; re-collect")
            )
        pinned = (cmap.sources.get(item.get("repo")) or {}).get("commit")
        if entry.get("commit") != pinned:
            problems.append(
                Problem(
                    "commit-mismatch",
                    where,
                    f"manifest was recorded at {str(entry.get('commit'))[:10]}, sources.yaml pins {str(pinned)[:10]}; re-collect",
                )
            )
    for eid in entries:
        if eid not in cmap.evidence:
            problems.append(
                Problem("manifest-stale-entry", f"evidence.{eid}", "the manifest lists an item the map no longer has; re-collect")
            )
    return problems


def manifest_entries(manifest: Any) -> dict[str, Any]:
    """Return the entries available for reporting or comparison, even after a shape error."""
    entries = manifest.get("evidence") if isinstance(manifest, dict) else None
    return entries if isinstance(entries, dict) else {}


def verify(
    cmap: ControlMap, manifest: Any, located: dict[str, Path | None]
) -> tuple[dict[str, dict[str, Any]], list[Problem]]:
    """Re-hash every evidence file that can be reached and compare with the manifest.

    Returns per-source status and the problems found. An absent source is a
    warning, not an error: its evidence is reported as not re-verified.
    """
    problems = check_manifest_shape(cmap, manifest)
    entries = manifest_entries(manifest)
    usable = _usable_sources(cmap, located, problems)
    status: dict[str, dict[str, Any]] = {}
    for name in sorted(cmap.sources):
        repo_dir = located.get(name)
        items = sorted(eid for eid, item in cmap.evidence.items() if item.get("repo") == name)
        info: dict[str, Any] = {
            "present": repo_dir is not None,
            "pinned_commit": _pinned(cmap, name),
            "pin_available": name in usable if repo_dir is not None else None,
            "evidence_items": len(items),
            "verified": 0,
        }
        status[name] = info
        if repo_dir is None:
            problems.append(
                Problem(
                    "source-absent",
                    f"sources.{name}",
                    f"repository not found, so its {len(items)} evidence items were not re-verified against the manifest",
                    severity="warning",
                )
            )
            continue
        info["head"] = head_commit(repo_dir)
        info["head_is_pinned_commit"] = info["head"] == info["pinned_commit"]
        info["worktree_clean"] = worktree_clean(repo_dir)
        if name not in usable:
            continue
        for eid in items:
            data = _read_evidence(cmap, located, eid, problems)
            entry = entries.get(eid)
            if data is None or not isinstance(entry, dict):
                continue
            actual = hashlib.sha256(data).hexdigest()
            if actual != entry.get("sha256"):
                problems.append(
                    Problem(
                        "hash-mismatch",
                        f"evidence.{eid}",
                        f"{name}:{cmap.evidence[eid]['path']} hashes to {actual[:12]}, the manifest recorded "
                        f"{str(entry.get('sha256'))[:12]}",
                    )
                )
            else:
                info["verified"] += 1
        paths = [cmap.evidence[eid]["path"] for eid in items]
        changed = changed_since(repo_dir, info["pinned_commit"], paths)
        info["evidence_changed_since_pin"] = changed
        if not info["head_is_pinned_commit"]:
            head = info["head"]
            state = f"repository is at {head[:10]}" if head else "repository HEAD could not be resolved"
            problems.append(
                Problem(
                    "head-moved",
                    f"sources.{name}",
                    f"{state}, the pin is {info['pinned_commit'][:10]}. Verification uses the pinned commit.",
                    severity="warning",
                )
            )
        if changed:
            problems.append(
                Problem(
                    "evidence-changed-since-pin",
                    f"sources.{name}",
                    f"{len(changed)} evidence file(s) differ from the pinned commit: {', '.join(changed)}; "
                    "move the pin and re-collect to accept them",
                    severity="warning",
                )
            )
    return status, problems


# ---- cheap re-runs -----------------------------------------------------------


def _interpreter(program: str, repo_dir: Path) -> str | None:
    """Resolve the first word of a recheck. `python` prefers that repository's own virtual environment."""
    if program == "python":
        for candidate in (repo_dir / ".venv" / "Scripts" / "python.exe", repo_dir / ".venv" / "bin" / "python"):
            if candidate.is_file():
                return str(candidate)
        return sys.executable
    return shutil.which(program)


def run_rechecks(cmap: ControlMap, located: dict[str, Path | None]) -> tuple[list[dict[str, str]], list[Problem]]:
    """Run each source's cheap check commands. A failing command is an error; one that cannot run is skipped."""
    results: list[dict[str, str]] = []
    problems: list[Problem] = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for name in sorted(cmap.sources):
        repo_dir = located.get(name)
        for check in cmap.sources[name].get("rechecks") or []:
            result = {"id": check["id"], "repo": name, "command": " ".join(check["argv"]), "status": "skipped", "detail": ""}
            results.append(result)
            if repo_dir is None:
                result["detail"] = "repository not found"
                continue
            if head_commit(repo_dir) != _pinned(cmap, name) or not worktree_clean(repo_dir):
                result["detail"] = "working tree is not a clean checkout of the pinned commit"
                continue
            program = _interpreter(check["argv"][0], repo_dir)
            if program is None:
                result["detail"] = f"{check['argv'][0]} was not found on PATH"
                continue
            try:
                done = subprocess.run(
                    [program, *check["argv"][1:]],
                    cwd=repo_dir,
                    env=env,
                    capture_output=True,
                    check=False,
                    timeout=RECHECK_TIMEOUT_SECONDS,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                result.update(status="fail", detail=f"could not complete: {type(exc).__name__}")
            else:
                result.update(status="pass" if done.returncode == 0 else "fail", detail=f"exit code {done.returncode}")
            if result["status"] == "fail":
                problems.append(Problem("recheck-failed", f"sources.{name}", f"`{result['command']}`: {result['detail']}"))
    return results, problems


def collection_record(
    date: str,
    status: dict[str, dict[str, Any]],
    rechecks: list[dict[str, str]] | None,
    cmap: ControlMap,
) -> dict[str, Any]:
    """What happened at collection time. `collected_on` is the only field that depends on the calendar."""
    return {
        "collected_on": date,
        "note": "Written by `python demo.py --collect`. Only `collected_on` changes when nothing else has.",
        "sources": {
            name: {
                "pinned_commit": info["pinned_commit"],
                "head_is_pinned_commit": bool(info.get("head_is_pinned_commit")),
                "worktree_clean": bool(info.get("worktree_clean")),
                "evidence_items": info["evidence_items"],
                "hashed_only": " ".join(str(cmap.sources[name].get("hashed_only") or "").split()),
            }
            for name, info in sorted(status.items())
        },
        "rechecks_run": rechecks is not None,
        "rechecks": [
            {key: result[key] for key in ("id", "repo", "command", "status", "detail")} for result in (rechecks or [])
        ],
    }


def collection_status(collection: dict[str, Any] | None, status: dict[str, dict[str, Any]]) -> str:
    """Compare historical source metadata with this map's planned pins and counts."""
    if collection is None:
        return "missing"
    recorded = collection.get("sources")
    if not isinstance(recorded, dict) or any(
        not isinstance(info, dict)
        or not isinstance(info.get("pinned_commit"), str)
        or type(info.get("evidence_items")) is not int
        for info in recorded.values()
    ):
        return "unbound-source-pins-or-counts"
    identity_fields = ("pinned_commit", "evidence_items")
    if recorded.keys() != status.keys() or any(
        recorded[name][field] != info[field] for name, info in status.items() for field in identity_fields
    ):
        return "different-source-pins-or-counts"
    return "matching-source-pins-and-counts"
