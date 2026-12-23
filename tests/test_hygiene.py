"""Nothing committed may carry a local path, a private name, a compliance claim or sales language."""

from __future__ import annotations

import re
import subprocess

import pytest

from conftest import ROOT

# Built from pieces so this file does not contain the strings it bans.
FORBIDDEN = [
    "C:" + "\\",
    "Us" + "ers",
    "za" + "cha",
    "AE" + "OS",
    "va" + "ult",
    "Obsi" + "dian",
    "_to" + "ols",
]
HYPE = ["production" + "-ready", "enterprise" + "-grade", "bla" + "zing", "rob" + "ust", "seam" + "less"]
EM_DASH = chr(0x2014)
ALLOWED_EMAIL = re.compile(r"^(\d+\+)?[\w-]+@users\.noreply\.github\.com$|^noreply@anthropic\.com$")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# A sentence may use the word only to deny it.
DENIALS = ("not ", "no ", "cannot", "never", "nothing")


def tracked_files():
    done = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=False)
    if done.returncode != 0 or not done.stdout.strip():
        pytest.skip("not a git checkout with tracked files")
    return [ROOT / line for line in done.stdout.splitlines() if (ROOT / line).is_file()]


def text_of(path):
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def test_no_local_paths_private_names_or_stray_email_addresses():
    hits = []
    for path in tracked_files():
        text = text_of(path)
        if text is None:
            continue
        name = path.relative_to(ROOT).as_posix()
        hits += [f"{name}: contains {word!r}" for word in FORBIDDEN if word in text]
        hits += [f"{name}: email {m}" for m in EMAIL.findall(text) if not ALLOWED_EMAIL.match(m)]
    assert hits == []


def test_no_sales_language_and_no_em_dashes():
    hits = []
    for path in tracked_files():
        text = text_of(path)
        if text is None:
            continue
        name = path.relative_to(ROOT).as_posix()
        hits += [f"{name}: {word}" for word in HYPE if word in text.lower()]
        if EM_DASH in text:
            hits.append(f"{name}: em dash")
    assert hits == []


def test_the_word_compliant_is_only_ever_used_to_deny_it():
    hits = []
    for path in tracked_files():
        text = text_of(path)
        if text is None:
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|\n\s*\n", text):
            lowered = " ".join(sentence.lower().split())
            if "compliant" in lowered and not any(word in lowered for word in DENIALS):
                hits.append(f"{path.relative_to(ROOT).as_posix()}: {lowered[:120]}")
    assert hits == []


def test_readme_carries_the_required_statements():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    head = readme[:1500].lower()
    assert "not an audit" in head and "cpa firm" in head
    assert "status: ci runs on github" in readme.lower()
    assert "ai agent" in readme.lower()
    assert "synthetic" in readme.lower()
    assert "```mermaid" in readme
    assert "badge" not in readme.lower() or "no status badge" in readme.lower()


def test_the_criteria_file_points_at_the_official_source_and_copies_no_criteria_wording():
    text = (ROOT / "controls" / "criteria.yaml").read_text(encoding="utf-8")
    assert "aicpa-cima.com" in text
    # The official criteria are written as "The entity ..." and as COSO principles. The paraphrases are not.
    assert "The entity" not in text and "COSO Principle" not in text
