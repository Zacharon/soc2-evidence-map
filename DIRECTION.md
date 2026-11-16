# DIRECTION

How this repository was directed, what was decided, what went wrong, and how
to check each claim. The code and text were written by an AI agent (Claude)
in one autonomous run on 2026-11-16, under the owner's direction.

## 1. Goal brief

The owner pasted a piece of career advice and asked for each project in it to
be built. This repository is the fourth. Its definition in the build brief,
verbatim:

> 4. SOC 2 mapping (from the later part of the paste)
>    - Map the DevSecOps practices in projects 1 to 3 to the SOC 2 Trust Services Criteria, and automate evidence collection.
>    - The paste suggests a Vanta trial. That needs an account only the owner can open, so this project does the open-source equivalent and says so.

Instructions that shaped it, from the same brief and the build instruction:
do not present anything as compliance; reference criteria by id with own
paraphrases and do not reproduce the AICPA's text; mark each evidence item as
design, a single observed run, or operating over a period; generate a gap
report; ship a negative control for every check; check Vanta's public site
and report what it shows; treat the sibling repositories as read-only.

One departure from the wording above: the brief says "open-source
equivalent". The README does not use that word, because what is here is not
equivalent to a compliance platform. It says which small part is reproduced.

## 2. Decisions

| Decision | Alternatives considered | Why |
|---|---|---|
| The map is YAML in three files: criteria, control map, sources | One file. A spreadsheet. JSON | YAML takes comments and long text, which the "what an auditor would still need" fields are. Three files keep the criteria list, the judgement and the pins apart, so a pin change is a one-line diff |
| Evidence is a registry of items, and controls cite item ids | Evidence nested under each control | Several controls rest on the same report. A registry hashes each file once and counts it once |
| Evidence is read from git at a pinned commit (`git cat-file blob PIN:PATH`), not from the working tree | Hash the working-tree file | The committed bytes are the same on Windows and Linux whatever the line-ending settings are, and an uncommitted edit cannot change what is recorded. |
| An uncommitted edit or a moved HEAD is a warning. A hash mismatch at the pin is an error | Fail on any drift | The pin still names exactly what was collected, so drift does not make the record wrong. It makes it old. `--strict` turns warnings into failures |
| Every valid criterion must be either mapped or listed under `not_evidenced` with a reason | List only what is mapped | The common failure of this kind of project is silence about what is missing. The validator makes silence an error (`unaccounted-criterion`) |
| Scope: Security, Availability and Confidentiality in. Processing Integrity and Privacy out | All five in. Security only | Availability is in to show its gap honestly: one criterion has design evidence, two have none. Processing Integrity and Privacy have nothing real behind them, and stretching a mapping to fill a row would be the opposite of the point |
| Three evidence types, and `operating` is refused without a period and a population | Free-text type. No type | The difference between a Type 1 and a Type 2 report is exactly this distinction. Making the strongest label hard to use keeps it honest |
| Processing Integrity: input validation in `secure-app` is not mapped to PI1.2 | Map it as design evidence | Those criteria are judged against processing commitments made to customers. There are none. The gap entry says what is closest |
| CC7.2 is mapped with design-only evidence and a note | Leave it as a gap | Logs being produced is real and relevant, but it is a precondition, not monitoring. Mapping it with the note, and listing it under design-only controls, says exactly that |
| `expect` checks on evidence (a JSON pointer equals a value, or a file contains a string) | Existence and hash only | A pointer to a report that says FAIL would otherwise count as evidence of a pass. The checks are shallow on purpose and the README says so |
| Cheap re-runs are four commands that only compare. Everything else is hashed | Re-run each repository's `demo.py` | The machine had about 2 GB of free memory. Trivy, Checkov and Terraform were ruled out. What is run and what is only hashed is recorded in `controls/sources.yaml` and in `evidence/collection.json` |
| A re-run uses the evidence repository's own `.venv` when it has one | This repository's interpreter | A repository's check needs that repository's dependencies. Found the hard way, see section 4 |
| A re-run happens only on a clean checkout of the pinned commit | Run on whatever is there | Otherwise the result would describe different code from the evidence that was hashed |
| The collection date lives in one field, `collected_on`, in `evidence/collection.json` | A timestamp in the manifest and the reports | Reruns must not churn. A test recollects with another date and requires the manifest and reports to be byte-identical |
| Negative controls are whole fixture maps run through the real pipeline against throwaway git repositories | Unit tests of the validator only | The claim is about the pipeline. A case counts only if the expected problem code is reported and no other error is, and a positive control must be accepted |
| `demo.py` runs the negative controls every time | Tests only | The README states how many were rejected. That number has to come from a run |
| The sibling repositories are located by folder name under a configurable root | Absolute paths. Git submodules | No absolute path is committed. Submodules would need the repositories published first |
| The threat model repository is listed as pending, with no evidence | Wait for it. Leave it out silently | It held no commit when evidence was collected. A pending entry makes the absence visible and the later change small |
| Criteria ids are checked against published copies of the document, and the paraphrases are this repository's own | Copy the criteria text | The text belongs to the AICPA. A test fails if the criteria file contains the phrasing the official criteria use |
| CI installs actionlint by URL and SHA-256 | A third-party lint action | Same approach as the sibling repositories. The checksum was read from the release's published checksum file on 2026-11-16 |

Dependencies and tools:

| Tool | Version | Why it is here |
|---|---|---|
| Python | 3.11 in the local `.venv`; CI uses 3.11 | The brief requires 3.11 or newer |
| PyYAML | 6.0.3 | Reads the map. `safe_load` only |
| pytest | 9.2.0 | Tests. Development only |
| uv | 0.12.15 | Created the `.venv` and compiled `requirements.txt` with hashes. Not needed to run anything |
| git | 2.x on PATH | The collector reads evidence with `git cat-file`, and the negative controls build throwaway repositories |
| actionlint | 1.7.12 | Lints the workflow. Found on PATH or through `ACTIONLINT_BIN` |
| `actions/checkout` | v7.0.1, `3d3c42e5aac5ba805825da76410c181273ba90b1` | Looked up with `gh api repos/actions/checkout/git/ref/tags/v7.0.1` |
| `actions/setup-python` | v7.1.0, `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | Looked up with `gh api repos/actions/setup-python/git/ref/tags/v7.1.0` |

`requirements.txt` is generated from `requirements.in` with
`uv pip compile requirements.in --generate-hashes --universal --python-version 3.11 -o requirements.txt`.

## 3. Corrections

> **Status: no owner review of this code yet.** This repository was built by an AI agent from the brief above in one autonomous run. Entries below are real or absent. The owner adds entries as they review.

## 4. What the AI got wrong

Real failures from this run, in the order they happened.

1. **Fetched the wrong document as the criteria source.** A search result
   hosted on a government site looked like a copy of the Trust Services
   Criteria. It was a five-page appendix comparing SOC report types and held
   no criterion ids. The id check ran against it and found nothing. A real
   copy was then found elsewhere (section 5).
2. **Assumed a sibling's check was standard-library only.**
   `secure-pipeline/scripts/readme_tables.py --check` was run with this
   repository's interpreter and failed with `ModuleNotFoundError: No module
   named 'jsonschema'`. The collector now runs a repository's Python re-checks
   with that repository's own `.venv` when it exists.
3. **Wrote invalid YAML.** One paraphrase in `controls/criteria.yaml`
   contained a colon followed by a space. The first run of the negative
   controls died with a parser traceback instead of a result. The sentence was
   reworded.
4. **The fixture runner reported two problems for one defect.** The
   dangling-pointer case came back as `dangling-evidence` plus
   `manifest-missing-entry`, because the runner went on to verify against the
   manifest of a collection that had already failed. The "expected code and no
   other" rule caught it on its first run. The runner now stops after a failed
   collection, as the command line does.
5. **Repository detection was too generous.** `is_git_repo` asked git whether
   a folder was inside a repository. Git answers yes for any plain folder
   below one, so a non-repository folder with the right name would have been
   treated as an evidence repository. Found while writing the test for it. It
   now also requires a `.git` entry in the folder itself.
6. **Shell commands that were meant to write test files failed, twice.**
   The first did not parse, so three files were not written and an edit
   bundled with it did not happen. The second wrote `tests/test_readme.py`
   with its escapes mangled, and pytest stopped at a syntax error. The files
   were written again one at a time.
7. **Hand-typed a number into the README.** The first draft put the count of
   criterion ids into the diagram and a table by hand. Both were removed. The
   count now appears only inside the generated block.
8. **A test expected too little.** The test that tampers with a hash in the
   real manifest required exactly one problem, `hash-mismatch`. The run also
   reported `stale-output`, correctly, because the matrix prints the recorded
   hash. The test was wrong, not the collector, and now allows both.
9. **Assumed a virtual environment could be made under WSL.** The first
   Linux fresh-clone attempt stopped at `python3 -m venv`, which that
   distribution does not ship. The second attempt ran what could run without
   one and recorded what could not (section 5).
10. **The orchestrating agent misquoted the advice.** The builder was told
   the advice gives the five categories "equal standing". The advice says
   Security is "the only required criterion for all SOC 2 audits", so the
   first README section corrected a claim the advice never made. The
   orchestrator checked the section against the pasted text after the build
   and rewrote it to quote the advice directly.

## 5. Verification

Run from the repository root with the `.venv` interpreter. "Side by side"
means the four evidence repositories are in the parent folder.

| README claim | How to check it |
|---|---|
| Every number in "The map in numbers" and "Gaps" | `python demo.py --check` regenerates both blocks from `controls/*.yaml`, `evidence/manifest.json` and a fresh negative-control run, and fails if the README differs. Raw values: `python demo.py --json` |
| The README says "four" evidence repositories and "three" evidence types | `python -m pytest -q tests/test_readme.py` |
| The real map is valid, and every criterion is mapped or listed as a gap | `python -m pytest -q tests/test_model.py` |
| The criteria list has 61 ids in the published structure, and none of the official phrasing | `python -m pytest -q tests/test_model.py tests/test_hygiene.py` |
| Each negative control is rejected for the stated reason and no other | `python -m pytest -q tests/test_negative_controls.py`, or the "Negative controls" section of `python demo.py` |
| Evidence hashes match the manifest | Side by side: `python demo.py --check --strict`. Each repository line must read "N of N items match the manifest" |
| A tampered hash, a stale report, an edited README number, a moved pin and a broken map are each rejected | `python -m pytest -q tests/test_cli.py` |
| Recollecting on another day changes only the collection record | `python -m pytest -q tests/test_cli.py -k recollecting` (needs side by side) |
| The four cheap re-runs passed in the last collection | `evidence/collection.json`, written by `python demo.py --collect --rerun` |
| No date in generated reports or the manifest | `python -m pytest -q tests/test_cli.py -k no_date` |
| The workflow is pinned, read-only and passes actionlint | `python -m pytest -q tests/test_workflow.py` with `ACTIONLINT_BIN` set or actionlint on PATH. Without it the actionlint test is skipped and says so |
| No local path, private name, stray email address, sales language or compliance claim in any tracked file | `python -m pytest -q tests/test_hygiene.py` |

What was checked outside the code, on 2026-11-16:

- **Criterion ids.** The official download page,
  <https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022>,
  was opened. It names the document and says an account is needed to download
  it. No account was created, so **the 2022 document itself was not read**.
  The ids were checked two other ways. First, against the text of a publicly
  hosted copy of the same document's earlier edition (TSP Section 100, 2017
  Trust Services Criteria, "Includes March 2020 updates", 63 pages, from
  `arpio.io/wp-content/uploads/2020/08/trust-services-criteria.pdf`), from
  which the ids were extracted by script and each criterion's opening words
  were read to check the paraphrases. Second, against the Secure Controls
  Framework mapping of the 2022 document
  (`content.securecontrolsframework.com/strm/scf-strm-general-aicpa-tsc-2017.pdf`,
  version 2026.3). Both give the same 61 criterion ids plus eight privacy
  section headings (P1.0 to P8.0), which are headings and are left out.
- **That the 2022 revision changed only the points of focus.** Read in a CPA
  firm's article, <https://aafcpa.com/2023/07/21/soc-report-2022-revised-points-of-focus/>,
  which says the categories and criteria from 2017 did not change. Not read
  in an AICPA document.
- **"Categories", and the common criteria applying to all five.** Read in the
  March 2020 copy above. That "principles" is the older name is from the
  agent's memory and was not checked against a source today.
- **Vanta.** The pages and what each showed are in the README. Fetched with a
  tool that converts a page to text and answers questions about it, so the
  findings are a reading of the page text, not a screenshot. The pricing page
  was read in part. The trial form was not submitted.
- **Action commit ids.** `gh api repos/actions/checkout/git/ref/tags/v7.0.1`
  and `gh api repos/actions/setup-python/git/ref/tags/v7.1.0`.
- **actionlint checksum.** Read from
  `https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_checksums.txt`.

Fresh-clone check, 2026-11-16, of commit `b1213a6`:

- **Windows.** Cloned into an empty temporary folder, new `.venv` with Python
  3.11, `pip install --require-hashes -r requirements.txt`. `python demo.py`
  exited 0 with every evidence repository reported as not found and the
  negative controls all rejected. `python demo.py --check` exited 0 and left
  the clone unchanged. `python -m pytest -q` gave 89 passed, 4 skipped: three
  tests that need the evidence repositories side by side, and the actionlint
  test, because actionlint was not on PATH in the clone. From the same clone,
  `python demo.py --check --strict --sources-root` pointed at the real
  repositories exited 0 with every item matching the manifest.
- **In the working copy**, side by side with the evidence repositories and
  with `ACTIONLINT_BIN` set: 93 passed, 0 skipped.
- **Linux (WSL, Python 3.12.3, git 2.43.0).** Cloned into a temporary folder.
  `python3 -m venv` failed there (no ensurepip) and pip was absent, so the
  pinned dependencies could not be installed and pytest could not run. With
  the system PyYAML 6.0.1: `python3 demo.py` exited 0, `python3 demo.py
  --check` exited 0, and `--check --strict` against the real repositories
  exited 0 with every item matching the manifest that was recorded on
  Windows. The temporary clones were deleted.

Not verified:

- pytest on Linux. See the fresh-clone check above.

- The workflow has never run. Nothing has been pushed. The Linux install
  step for actionlint has never executed.
- The mappings were not reviewed by anyone with audit experience, or by the
  owner.
- The paraphrases were checked against each criterion's opening sentence in
  the March 2020 copy, not against the 2022 document, and not against the
  points of focus.
- The collector reads what the evidence repositories committed. It did not
  re-run their scanners, Terraform or test suites, so it cannot say their
  reports are still reproducible. See `hashed_only` in `controls/sources.yaml`.
- The original pasted advice was not available to the agent that built this.
  The orchestrating agent, which had it, rewrote the README's "notes on the
  advice" section to quote it (section 4, entry 10).

## 6. Out of scope

- Any Vanta account, trial or other vendor sign-up.
- Pushing, publishing, applying the branch ruleset, deploying, or opening a
  cloud account. Those are the owner's decisions.
- Editing the evidence repositories. They are read-only here. Places where
  their READMEs could be read as claiming more than their evidence were
  reported to the owner instead.
- Policies, procedures, risk registers and other organization documents.
  Writing them here would produce design evidence with nothing behind it.
- Points of focus. The map works at the level of criterion ids.
- Other frameworks (ISO 27001, NIST CSF, CIS).
- Evidence from live systems through an API. There are no live systems.
