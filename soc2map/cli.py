"""Command line: validate the map, verify or collect evidence, write or check the reports."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from . import evidence, negative, render
from .model import MapError, Problem, load_map

ROOT = Path(__file__).resolve().parent.parent


class Paths:
    """Where everything lives, relative to one repository root. Tests point this at a copy."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.map = root / "controls" / "control-map.yaml"
        self.sources = root / "controls" / "sources.yaml"
        self.criteria = root / "controls" / "criteria.yaml"
        self.manifest = root / "evidence" / "manifest.json"
        self.collection = root / "evidence" / "collection.json"
        self.reports = root / "reports"
        self.readme = root / "README.md"
        self.fixtures = root / "tests" / "fixtures" / "negative"


EXIT_OK, EXIT_REJECTED, EXIT_CANNOT_RUN = 0, 1, 2
_BLOCK = "<!-- BEGIN GENERATED: {name} -->\n{body}<!-- END GENERATED: {name} -->"


class CannotRun(Exception):
    """The command could not do its job at all (bad arguments, unreadable files)."""


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _read(path: Path) -> str | None:
    try:
        # newline="" keeps the bytes as they are, so a CRLF checkout shows as stale instead of hiding.
        with path.open(encoding="utf-8", newline="") as handle:
            return handle.read()
    except OSError:
        return None


def _read_collection(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as exc:
        raise CannotRun("evidence/collection.json could not be read as UTF-8") from exc
    try:
        collection = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CannotRun(f"evidence/collection.json is not valid JSON at line {exc.lineno}, column {exc.colno}") from exc
    if not isinstance(collection, dict):
        raise CannotRun("evidence/collection.json must contain an object")
    date = collection.get("collected_on")
    if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise CannotRun("evidence/collection.json needs a collected_on date in YYYY-MM-DD format")
    rechecks_run = collection.get("rechecks_run", False)
    rechecks = collection.get("rechecks", [])
    if (
        not isinstance(rechecks_run, bool)
        or not isinstance(rechecks, list)
        or (rechecks and not rechecks_run)
        or any(not isinstance(check, dict) or check.get("status") not in ("pass", "fail", "skipped") for check in rechecks)
    ):
        raise CannotRun("evidence/collection.json has invalid recheck metadata")
    return collection


def replace_block(text: str, name: str, body: str) -> str:
    pattern = re.compile(re.escape(f"<!-- BEGIN GENERATED: {name} -->") + r".*?" + re.escape(f"<!-- END GENERATED: {name} -->"), re.S)
    if not pattern.search(text):
        raise CannotRun(f"README.md has no generated block named {name!r}")
    return pattern.sub(lambda _: _BLOCK.format(name=name, body=body), text)


def _sources_root(args: argparse.Namespace, paths: Paths) -> Path:
    chosen = args.sources_root or os.environ.get("EVIDENCE_SOURCES_ROOT")
    return Path(chosen).resolve() if chosen else paths.root.parent


def _overrides(args: argparse.Namespace) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for pair in args.source or []:
        name, sep, value = pair.partition("=")
        if not sep or not name or not value:
            raise CannotRun(f"--source expects NAME=PATH, got {pair!r}")
        out[name] = Path(value).resolve()
    return out


def run(args: argparse.Namespace, paths: Paths) -> tuple[dict[str, Any], int]:
    try:
        cmap = load_map(paths.map, paths.sources, paths.criteria)
    except MapError as exc:
        raise CannotRun(str(exc)) from exc
    result: dict[str, Any] = {"mode": "collect" if args.collect else ("check" if args.check else "verify")}
    problems: list[Problem] = list(cmap.problems)
    if cmap.errors:
        result["problems"] = [p.as_dict() for p in problems]
        result["ok"] = False
        return result, EXIT_REJECTED

    overrides = _overrides(args)
    unknown = sorted(set(overrides) - set(cmap.sources))
    if unknown:
        raise CannotRun(f"--source names a repository that is not in sources.yaml: {', '.join(unknown)}")
    located = evidence.locate_sources(cmap, _sources_root(args, paths), overrides)

    rechecks: list[dict[str, str]] | None = None
    if args.collect:
        manifest, collect_problems = evidence.collect(cmap, located)
        problems += collect_problems
        if any(p.severity == "error" for p in collect_problems):
            result["problems"] = [p.as_dict() for p in problems]
            result["ok"] = False
            result["note"] = "Nothing was written. Fix the problems above and collect again."
            return result, EXIT_REJECTED
        status, verify_problems = evidence.verify(cmap, manifest, located)
        problems += verify_problems
        if args.rerun:
            rechecks, recheck_problems = evidence.run_rechecks(cmap, located)
            problems += recheck_problems
        date = args.date or datetime.date.today().isoformat()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise CannotRun(f"--date expects YYYY-MM-DD, got {date!r}")
        collection = evidence.collection_record(date, status, rechecks, cmap)
        if not any(p.severity == "error" for p in problems):
            _write(paths.manifest, _dump(manifest))
            _write(paths.collection, _dump(collection))
    else:
        text = _read(paths.manifest)
        if text is None:
            raise CannotRun("evidence/manifest.json is missing; run `python demo.py --collect` next to the evidence repositories")
        try:
            manifest = json.loads(text)
        except ValueError as exc:
            raise CannotRun(f"evidence/manifest.json is not valid JSON: {exc}") from exc
        collection = _read_collection(paths.collection)
        status, verify_problems = evidence.verify(cmap, manifest, located)
        problems += verify_problems
        if args.rerun:
            rechecks, recheck_problems = evidence.run_rechecks(cmap, located)
            problems += recheck_problems

    try:
        controls = negative.run_all(paths.criteria, paths.fixtures)
    except negative.FixtureError as exc:
        raise CannotRun(str(exc)) from exc
    if not controls["ok"]:
        for case in controls["cases"]:
            if not case["ok"]:
                problems.append(
                    Problem(
                        "negative-control-failed",
                        f"tests/fixtures/negative/{case['case']}",
                        f"expected {case['must_be_rejected_with'] or 'no error'}, the collector reported {case['reported'] or 'no error'}",
                    )
                )

    entries = evidence.manifest_entries(manifest)
    summary = render.summarize(cmap, entries)
    summary["negative_controls"] = controls
    collection_status = evidence.collection_status(collection, status)
    outputs = {
        paths.reports / "summary.json": _dump(summary),
        paths.reports / "matrix.md": render.matrix_markdown(cmap, entries, summary),
        paths.reports / "gaps.md": render.gaps_markdown(cmap, summary),
    }
    readme_text = _read(paths.readme)
    if readme_text is not None:
        caption = render.collection_caption(collection, collection_status)
        updated = replace_block(readme_text, "summary", render.readme_block(summary, caption))
        outputs[paths.readme] = replace_block(updated, "gaps", render.readme_gaps_block(cmap, summary))
    stale = sorted(path.relative_to(paths.root).as_posix() for path, text in outputs.items() if _read(path) != text)
    errors_so_far = any(p.severity == "error" for p in problems)
    if args.check:
        for name in stale:
            problems.append(Problem("stale-output", name, "does not match what the map and the manifest generate; run `python demo.py`"))
    elif not errors_so_far:
        for path, text in outputs.items():
            if _read(path) != text:
                _write(path, text)

    errors = [p for p in problems if p.severity == "error"]
    warnings = [p for p in problems if p.severity == "warning"]
    absent = sorted(name for name, path in located.items() if path is None)
    result.update(
        {
            "ok": not errors and not (args.strict and warnings),
            "summary": summary,
            "sources": {name: {"pin_available": None, **info} for name, info in status.items()},
            "sources_absent": absent,
            "evidence_reverified": sum(info["verified"] for info in status.values()),
            "rechecks": rechecks,
            "collection": collection,
            "collection_status": collection_status,
            "files_written": [] if (args.check or errors_so_far) else stale,
            "problems": [p.as_dict() for p in problems],
        }
    )
    return result, EXIT_OK if result["ok"] else EXIT_REJECTED


def human(result: dict[str, Any]) -> str:
    lines: list[str] = []
    summary = result.get("summary")
    if summary:
        items, crit, scope = summary["evidence_items"], summary["criteria"], summary["in_scope"]
        lines += [
            "SOC 2 evidence map (not an audit; a mapping means 'supports part of', never 'satisfies')",
            "",
            f"Controls: {summary['controls']}    Evidence items: {items['total']} "
            f"(design {items['design']}, check-run {items['check-run']}, control-run {items['control-run']}, operating {items['operating']})",
            f"Criteria with some evidence: {crit['supported']} of {crit['valid_ids']}    "
            f"In scope: {scope['supported']} of {scope['criteria']} ({', '.join(scope['categories'])})",
            "",
            "Evidence repositories:",
        ]
        for name, info in result["sources"].items():
            if not info["present"]:
                state = f"NOT FOUND, {info['evidence_items']} items not re-verified"
            elif not info["pin_available"]:
                state = f"PIN UNAVAILABLE, {info['evidence_items']} items not re-verified"
            else:
                state = f"{info['verified']} of {info['evidence_items']} items match the manifest"
                if not info["head"]:
                    state += ", HEAD unavailable"
                elif not info["head_is_pinned_commit"]:
                    state += ", HEAD differs from the pin"
            lines.append(f"  {name:<16} pin {info['pinned_commit'][:10]}  {state}")
        if result["sources_absent"]:
            lines += [
                "",
                "Some evidence repositories were not found, so their hashes were not re-verified.",
                "The map, the manifest and the reports were still checked against each other.",
                "Point at the repositories with --sources-root DIR or --source NAME=PATH.",
            ]
        if result.get("rechecks") is not None:
            lines += ["", "Cheap re-runs:"]
            for check in result["rechecks"]:
                lines.append(f"  {check['status'].upper():<8}{check['repo']}: {check['command']}  ({check['detail']})")
        caption = render.collection_caption(result["collection"], result["collection_status"])
        if caption:
            lines += ["", "Collection record (historical):", caption]
        controls = summary["negative_controls"]
        lines += ["", f"Negative controls: {controls['rejected']} of {controls['total']} rejected"]
        for case in controls["cases"]:
            wanted = case["must_be_rejected_with"] or "(positive control: no error)"
            lines.append(f"  {case['result']:<13}{case['case']:<26}{wanted}")
        if result["files_written"]:
            lines += ["", "Rewrote: " + ", ".join(result["files_written"])]
    for severity, title in (("warning", "Warnings"), ("error", "Rejected")):
        chosen = [p for p in result.get("problems", []) if p["severity"] == severity]
        if chosen:
            lines += ["", f"{title}:"]
            lines += [f"  [{p['code']}] {p['where']}: {p['message']}" for p in chosen]
    if result.get("note"):
        lines += ["", result["note"]]
    lines += ["", "Result: " + ("OK" if result.get("ok") else "FAILED")]
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python demo.py",
        description="Validate the control map, verify the evidence against the manifest, run the negative controls, "
        "and write the matrix and the gap report.",
    )
    parser.add_argument("--json", action="store_true", help="print the result as JSON instead of text")
    parser.add_argument("--check", action="store_true", help="write nothing; fail if a committed report or the README is out of date")
    parser.add_argument("--collect", action="store_true", help="re-read every evidence file and rewrite the manifest and the collection record")
    parser.add_argument("--rerun", action="store_true", help="also run each repository's cheap check commands")
    parser.add_argument("--strict", action="store_true", help="treat warnings (absent repository, moved HEAD) as failures")
    parser.add_argument("--sources-root", metavar="DIR", help="folder that holds the evidence repositories (default: the parent folder)")
    parser.add_argument("--source", action="append", metavar="NAME=PATH", help="location of one evidence repository; may be repeated")
    parser.add_argument("--date", metavar="YYYY-MM-DD", help="collection date to record with --collect (default: today)")
    return parser


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    args = build_parser().parse_args(argv)
    if args.collect and args.check:
        print("error: --collect and --check cannot be used together", file=sys.stderr)
        return EXIT_CANNOT_RUN
    try:
        result, code = run(args, Paths(root))
    except CannotRun as exc:
        if args.json:
            print(_dump({"ok": False, "error": str(exc)}), end="")
        else:
            print(f"error: {exc}", file=sys.stderr)
        return EXIT_CANNOT_RUN
    print(_dump(result) if args.json else human(result), end="")
    return code
