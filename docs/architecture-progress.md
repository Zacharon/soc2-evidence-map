# Architecture progress

Branch `arch/normalize-20261127` started at
`bf1a6f1d2b1a7309d175e0a1585eb557b3951b17`, the observed canonical `main`.
The assigned checkout and canonical worktree were clean at preflight. The
repository common directory was verified before edits. Local commits use
one-command author configuration to identify the agent's changes.

- [System map](architecture.md)
- [Architecture decisions](architecture-decisions.md)
- [Optimization task pool](architecture-task-pool.md)

## Local batches

| Commit | Entry points and visible result | Falsifiable check |
| --- | --- | --- |
| `fcb7352dd9cfcfef3fd903f9acc77bd20e4ae966` | `demo.py`, `--json` and the README share historical collection reporting. Unbound or mismatched records stop supplying pass counts, skipped commands are visible and malformed metadata returns exit 2. | `python -m pytest -q tests/test_reporting.py`. The eight original regression variants failed. All nine tests passed on the first retry with missing-record coverage added. |
| `1265d59f229659d20a815a5ad28234bcc53d425e` | `demo.py` retains evidence requests from every gap group in a split category. JSON summary and README gap counts reuse the canonical expansion. | `python -m pytest -q tests/test_reporting.py -k split_category`. Failed with the old grouping, then passed. |
| `ec2bc79a438b76b95a6a338862a4ab728b50d8eb` | `demo.py --json` produces the existing structured rejections for malformed manifest containers and entries. Rejected runs preserve artifacts. | `python -m pytest -q tests/test_reporting.py -k bad_manifest_shape`. Three malformed shapes failed before the fix and passed on retry. |
| `e9c4e5e87a4b1bb45bb42c5139d197f4f0e6ff09` | The text CLI distinguishes unavailable pins and absent sources. Each JSON source row adds `pin_available`. | `python -m pytest -q tests/test_reporting.py -k unavailable_pin`. Failed on the absent status field, then passed. |
| `69e0d21ec89fbafa5749ffa515787177c51ce265` | The CLI supplies `null` for absent sources. The verifier retains the previous shape for internal callers. | The first standalone candidate suite found one exact-shape regression. The original verifier check and the new CLI availability check both passed after the correction. |

The retries used the unattended-loop tool with a ledger scoped to an ignored
worktree folder. Each loop saved its failing baseline and passed on its first
recorded implementation attempt. The tests build an invented local repository
and operate on temporary reporting roots. They invoke the same `main` handler
as `demo.py`. Existing tests also exercise the script as a subprocess.

The first full candidate suite returned 120 passed, one failed and seven
skipped. The failed check was
`tests/test_evidence.py::test_an_absent_repository_is_skipped_with_a_warning_on_verify`.
The new field had been placed in the verifier's internal absent-source record.
The correction moved that field's absent-source default to the CLI adapter.

## Standalone results

The verification tree contained the project's own files and no adjacent
source repositories. The commands used Windows Python 3.11.15, PyYAML 6.0.3,
pytest 9.2.0 and cached packaging 26.4. The lockfile pins packaging 26.3, so the
hash-locked install was untested in this run.

| Command | Base | Final |
| --- | --- | --- |
| `python -m pytest -q -rs` | 107 passed, 7 skipped | 121 passed, 7 skipped. Six sibling-backed checks and actionlint were skipped. |
| `python demo.py --check --sources-root <empty-directory> --json` | Exit 0, zero writes and zero source blobs reverified | Exit 0, zero writes and zero source blobs reverified. All five sources were absent. Nine negative fixtures were rejected and the positive fixture was accepted. |
| Same command with `--strict` | Untested at the base | Expected exit 1 for the absent sources, with zero writes. |
| `python -m pytest -q tests/test_hygiene.py tests/test_readme.py` | Covered by the baseline suite | 8 passed on the staged documentation. All 58 local links across the README and architecture records resolved. |

`git diff --exit-code` against the base confirmed that `controls/`, `evidence/`,
`reports/`, `.github/` and the dependency files are identical. The canonical
checkout remained clean at its original commit.

## Verification boundaries

- The first baseline invocation used an ineffective test discovery override.
  It ran the sibling-backed cases, including collection into temporary test
  copies. Git optional locks were disabled. This run is outside the assignment's
  fixture scope and is excluded from acceptance. The replacement baseline and
  final runs used archived standalone trees with no siblings in reach.
- The terminal and JSON adapters share one command handler, one input model
  and the same generated views. Local tests compare their labels, exercise
  missing and invalid inputs and check that rejected runs preserve files.
  The command uses filesystem permissions and defines no application account
  or tenant authority. This change adds no user data writes or external action.
- **Independent code review is pending for all batches.** No new reviewer was
  started under the dispatch limit. Local checks and the project history
  provide different evidence from review of these commits.
- Hosted CI, live cloud checks, sibling rechecks and assurance are outside
  this verification. The actionlint executable was not used. Existing pinned
  records were inspected only as first-party stored metadata during the
  accepted standalone checks.
