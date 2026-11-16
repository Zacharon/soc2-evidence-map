"""Load the control map and reject anything that does not hold together.

Everything here works on the YAML files alone. It needs no git and no evidence
repository, so it runs the same in CI as on the machine that collected the
evidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

EVIDENCE_TYPES = ("design", "single-run", "operating")
REACH_VALUES = ("needs-organization", "needs-running-system", "category-not-in-scope")
_ID = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class Problem:
    """One reason the map, the manifest or the evidence is rejected."""

    code: str
    where: str
    message: str
    severity: str = "error"  # "error" fails the run, "warning" is reported

    def as_dict(self) -> dict[str, str]:
        return {"severity": self.severity, "code": self.code, "where": self.where, "message": self.message}


class MapError(Exception):
    """The files could not be read at all (missing, not YAML, wrong top-level shape)."""


@dataclass
class Criteria:
    reference: dict[str, Any]
    categories: dict[str, dict[str, str]]
    series: dict[str, dict[str, Any]]  # series id -> {category, topic, ids}
    by_id: dict[str, dict[str, str]]  # criterion id -> {paraphrase, series, category}

    def ids_in_series(self, series_id: str) -> list[str]:
        return list(self.series[series_id]["ids"])


@dataclass
class ControlMap:
    scope: dict[str, dict[str, Any]]
    evidence: dict[str, dict[str, Any]]
    controls: list[dict[str, Any]]
    not_evidenced: list[dict[str, Any]]
    out_of_reach: list[dict[str, Any]]
    sources: dict[str, dict[str, Any]]
    pending_sources: dict[str, dict[str, Any]]
    criteria: Criteria
    problems: list[Problem] = field(default_factory=list)

    @property
    def errors(self) -> list[Problem]:
        return [p for p in self.problems if p.severity == "error"]

    def mapped_criteria(self) -> dict[str, list[str]]:
        """criterion id -> ids of the controls that cite it, in file order."""
        out: dict[str, list[str]] = {}
        for control in self.controls:
            for cid in control.get("criteria") or []:
                out.setdefault(cid, []).append(control["id"])
        return out

    def gap_criteria(self) -> dict[str, str]:
        """criterion id -> id of the not_evidenced entry that accounts for it."""
        out: dict[str, str] = {}
        for gap in self.not_evidenced:
            for cid in expand_gap(gap, self.criteria):
                out.setdefault(cid, gap["id"])
        return out


def _read_yaml(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise MapError(f"cannot read {path.name}: {exc.strerror or exc}") from exc
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise MapError(f"{path.name} is not valid YAML: {exc}") from exc


def load_criteria(path: Path) -> Criteria:
    raw = _read_yaml(path)
    if not isinstance(raw, dict) or not isinstance(raw.get("series"), list):
        raise MapError(f"{path.name} must be a mapping with a `series` list")
    categories = raw.get("categories") or {}
    series: dict[str, dict[str, Any]] = {}
    by_id: dict[str, dict[str, str]] = {}
    for entry in raw["series"]:
        sid = entry["id"]
        if entry["category"] not in categories:
            raise MapError(f"{path.name}: series {sid} names unknown category {entry['category']!r}")
        if sid in series:
            raise MapError(f"{path.name}: series {sid} is listed twice")
        series[sid] = {"category": entry["category"], "topic": entry["topic"], "ids": list(entry["criteria"])}
        for cid, paraphrase in entry["criteria"].items():
            if cid in by_id:
                raise MapError(f"{path.name}: criterion {cid} is listed twice")
            if not cid.startswith(sid + "."):
                raise MapError(f"{path.name}: criterion {cid} is filed under series {sid}")
            by_id[cid] = {"paraphrase": str(paraphrase), "series": sid, "category": entry["category"]}
    return Criteria(reference=raw.get("reference") or {}, categories=categories, series=series, by_id=by_id)


def expand_gap(gap: dict[str, Any], criteria: Criteria) -> list[str]:
    """The criterion ids one not_evidenced entry covers. Unknown ids are skipped here and reported by validate."""
    out: list[str] = []
    for sid in gap.get("series") or []:
        if sid in criteria.series:
            out.extend(criteria.ids_in_series(sid))
    for cid in gap.get("criteria") or []:
        if cid in criteria.by_id:
            out.append(cid)
    return out


def safe_relative_path(value: Any) -> bool:
    """True for a forward-slash path that stays inside its repository."""
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def load_map(map_path: Path, sources_path: Path, criteria_path: Path) -> ControlMap:
    """Read the three files and validate them. Problems are collected, not raised."""
    criteria = load_criteria(criteria_path)
    raw = _read_yaml(map_path)
    raw_sources = _read_yaml(sources_path)
    if not isinstance(raw, dict):
        raise MapError(f"{map_path.name} must be a mapping")
    if not isinstance(raw_sources, dict) or not isinstance(raw_sources.get("sources"), dict):
        raise MapError(f"{sources_path.name} must be a mapping with a `sources` mapping")
    cmap = ControlMap(
        scope=raw.get("scope") or {},
        evidence=raw.get("evidence") or {},
        controls=raw.get("controls") or [],
        not_evidenced=raw.get("not_evidenced") or [],
        out_of_reach=raw.get("out_of_reach") or [],
        sources=raw_sources["sources"],
        pending_sources=raw_sources.get("pending_sources") or {},
        criteria=criteria,
    )
    cmap.problems = validate(cmap)
    return cmap


def validate(cmap: ControlMap) -> list[Problem]:
    problems: list[Problem] = []
    add = lambda code, where, message: problems.append(Problem(code, where, message))  # noqa: E731
    criteria = cmap.criteria

    # Scope: one entry per category, each either in or out with a reason.
    for category in criteria.categories:
        entry = cmap.scope.get(category)
        if not isinstance(entry, dict) or not isinstance(entry.get("in_scope"), bool) or not entry.get("statement"):
            add("scope-incomplete", f"scope.{category}", "each category needs `in_scope` (true or false) and a `statement`")
    for category in cmap.scope:
        if category not in criteria.categories:
            add("unknown-category", f"scope.{category}", "not one of the five trust services categories")

    # Sources.
    for name, source in cmap.sources.items():
        where = f"sources.{name}"
        if not isinstance(source, dict):
            add("bad-source", where, "must be a mapping")
            continue
        if not safe_relative_path(source.get("dir")):
            add("bad-source", where, "`dir` must be a relative folder name")
        if not _COMMIT.match(str(source.get("commit") or "")):
            add("bad-source", where, "`commit` must be a full 40-character commit id")
        if not source.get("limits"):
            add("bad-source", where, "`limits` must list what that repository says it has not verified")
        for check in source.get("rechecks") or []:
            argv = check.get("argv") if isinstance(check, dict) else None
            if not (isinstance(argv, list) and argv and all(isinstance(a, str) for a in argv) and check.get("id")):
                add("bad-source", where, "each recheck needs an `id` and an `argv` list of strings")

    # Evidence registry.
    for eid, item in cmap.evidence.items():
        where = f"evidence.{eid}"
        if not _ID.match(str(eid)):
            add("bad-id", where, "evidence ids are upper-case words joined by hyphens")
        if not isinstance(item, dict):
            add("bad-evidence", where, "must be a mapping")
            continue
        if item.get("repo") not in cmap.sources:
            add("unknown-source", where, f"repo {item.get('repo')!r} is not listed in sources.yaml")
        if not safe_relative_path(item.get("path")):
            add("bad-path", where, f"path {item.get('path')!r} must be relative, use forward slashes and stay inside the repository")
        etype = item.get("type")
        if etype not in EVIDENCE_TYPES:
            add("bad-evidence-type", where, f"type {etype!r} must be one of: {', '.join(EVIDENCE_TYPES)}")
        if etype == "operating":
            period = item.get("period")
            wanted = ("start", "end", "population")
            if not isinstance(period, dict) or any(not period.get(k) for k in wanted):
                add(
                    "operating-without-period",
                    where,
                    "evidence typed `operating` must state `period.start`, `period.end` and `period.population`; "
                    "without them it is a single run",
                )
        for key in ("shows", "regenerate"):
            if not item.get(key):
                add("bad-evidence", where, f"`{key}` is required")
        for n, expectation in enumerate(item.get("expect") or []):
            ok = isinstance(expectation, dict) and (
                set(expectation) == {"contains"} or set(expectation) == {"pointer", "equals"}
            )
            if not ok:
                add("bad-expectation", f"{where}.expect[{n}]", "use {contains: TEXT} or {pointer: /json/pointer, equals: VALUE}")

    # Controls.
    seen_controls: set[str] = set()
    used_evidence: set[str] = set()
    for n, control in enumerate(cmap.controls):
        cid = control.get("id") if isinstance(control, dict) else None
        where = f"controls.{cid or n}"
        if not isinstance(control, dict) or not cid:
            add("bad-control", where, "each control is a mapping with an `id`")
            continue
        if cid in seen_controls:
            add("duplicate-id", where, "control id is used twice")
        seen_controls.add(cid)
        for key in ("title", "statement", "to_period_evidence"):
            if not control.get(key):
                add("bad-control", where, f"`{key}` is required")
        cited = control.get("criteria") or []
        if not cited:
            add("no-criteria", where, "a control must support at least one criterion")
        for criterion in cited:
            if criterion not in criteria.by_id:
                add("unknown-criterion", where, f"{criterion!r} is not a Trust Services Criteria id in criteria.yaml")
        if len(set(cited)) != len(cited):
            add("duplicate-id", where, "a criterion is cited twice")
        evidence_ids = control.get("evidence") or []
        if not evidence_ids:
            add("no-evidence", where, "a control with no evidence item is a claim, not a control")
        for eid in evidence_ids:
            if eid not in cmap.evidence:
                add("unknown-evidence", where, f"{eid!r} is not in the evidence registry")
            used_evidence.add(eid)
        needs = control.get("auditor_still_needs")
        if not (isinstance(needs, list) and needs and all(isinstance(x, str) and x.strip() for x in needs)):
            add("missing-auditor-gap", where, "`auditor_still_needs` must list what a real audit would ask for beyond this evidence")
    for eid in cmap.evidence:
        if eid not in used_evidence:
            add("unused-evidence", f"evidence.{eid}", "no control cites this evidence item")

    for n, entry in enumerate(cmap.out_of_reach):
        if not (isinstance(entry, dict) and entry.get("what") and entry.get("why")):
            add("bad-out-of-reach", f"out_of_reach[{n}]", "each entry needs `what` and `why`")

    # Gaps, and the rule that every criterion is accounted for exactly once.
    seen_gaps: set[str] = set()
    gap_of: dict[str, str] = {}
    for n, gap in enumerate(cmap.not_evidenced):
        gid = gap.get("id") if isinstance(gap, dict) else None
        where = f"not_evidenced.{gid or n}"
        if not isinstance(gap, dict) or not gid:
            add("bad-gap", where, "each entry is a mapping with an `id`")
            continue
        if gid in seen_gaps:
            add("duplicate-id", where, "gap id is used twice")
        seen_gaps.add(gid)
        if gap.get("reach") not in REACH_VALUES:
            add("bad-gap", where, f"`reach` must be one of: {', '.join(REACH_VALUES)}")
        for key in ("why", "auditor_would_ask_for"):
            if not gap.get(key):
                add("bad-gap", where, f"`{key}` is required")
        for sid in gap.get("series") or []:
            if sid not in criteria.series:
                add("unknown-criterion", where, f"{sid!r} is not a criteria series in criteria.yaml")
        for criterion in gap.get("criteria") or []:
            if criterion not in criteria.by_id:
                add("unknown-criterion", where, f"{criterion!r} is not a Trust Services Criteria id in criteria.yaml")
        covered = expand_gap(gap, criteria)
        if not covered:
            add("bad-gap", where, "names no criteria")
        for criterion in covered:
            if criterion in gap_of:
                add("criterion-listed-twice", where, f"{criterion} is already listed under {gap_of[criterion]}")
            gap_of[criterion] = gid
            category = criteria.by_id[criterion]["category"]
            in_scope = bool((cmap.scope.get(category) or {}).get("in_scope"))
            if gap.get("reach") == "category-not-in-scope" and in_scope:
                add("bad-gap", where, f"{criterion} is in an in-scope category, so `category-not-in-scope` does not explain it")
            if gap.get("reach") != "category-not-in-scope" and not in_scope:
                add("bad-gap", where, f"{criterion} is in a category marked out of scope; use reach `category-not-in-scope`")

    mapped = cmap.mapped_criteria()
    for criterion in criteria.by_id:
        if criterion in mapped and criterion in gap_of:
            add(
                "criterion-mapped-and-gap",
                f"not_evidenced.{gap_of[criterion]}",
                f"{criterion} is cited by {', '.join(mapped[criterion])} and also listed as not evidenced",
            )
        if criterion not in mapped and criterion not in gap_of:
            add(
                "unaccounted-criterion",
                "control-map",
                f"{criterion} is neither supported by a control nor listed under not_evidenced with a reason",
            )
    for criterion, controls in mapped.items():
        if criterion in criteria.by_id:
            category = criteria.by_id[criterion]["category"]
            if not (cmap.scope.get(category) or {}).get("in_scope"):
                add("out-of-scope-mapping", f"controls.{controls[0]}", f"{criterion} belongs to a category marked out of scope")
    return problems
