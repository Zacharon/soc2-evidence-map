"""Counts that the README and DIRECTION.md state in words, outside the generated blocks."""

from __future__ import annotations

import re

from conftest import CRITERIA, ROOT
from soc2map.model import EVIDENCE_TYPES, load_map


def one_line(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def test_counts_written_as_words_match_the_files():
    cmap = load_map(ROOT / "controls" / "control-map.yaml", ROOT / "controls" / "sources.yaml", CRITERIA)
    readme, direction = one_line(ROOT / "README.md"), one_line(ROOT / "DIRECTION.md")
    assert len(cmap.sources) == 4 and "four other repositories" in readme
    assert len(EVIDENCE_TYPES) == 3 and "Evidence comes in three types" in readme
    assert len(cmap.criteria.categories) == 5 and "five categories" in readme
    rechecks = [check for source in cmap.sources.values() for check in source.get("rechecks") or []]
    assert len(rechecks) == 4 and "four commands that only compare" in direction
    series = [sid for sid, info in cmap.criteria.series.items() if info["category"] == "security"]
    assert series == [f"CC{n}" for n in range(1, 10)] and "(CC1 to CC9)" in readme


def test_every_fixture_is_in_the_readme_table():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    fixtures = sorted(
        p.name for p in (ROOT / "tests" / "fixtures" / "negative").iterdir() if p.is_dir() and not p.name.startswith("_")
    )
    assert fixtures
    for name in fixtures:
        assert f"| `{name}` |" in readme, name


def test_every_local_link_in_the_readme_and_direction_resolves():
    for name in ("README.md", "DIRECTION.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)\)", text):
            if "://" not in target:
                assert (ROOT / target).exists(), f"{name}: {target}"
