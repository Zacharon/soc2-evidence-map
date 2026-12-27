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
| A run's strength is judged per control. A `control-run` names, in `exercises`, the controls it executed, and counts as a `check-run` for every other control that cites it. Every run states why it has its type (`why_type`) | One type per file | One local gate run executed the vulnerability scans on real code, and it gated no merge. The same report is strong evidence for one control and weak for another, so the type belongs to the pair. Writing the reason down makes the judgement reviewable |
| Four evidence types: `design`, `check-run`, `control-run`, `operating`. `operating` is refused without a period and a population | Three types (`design`, `single-run`, `operating`), which is what the first version had | The cross-vendor review showed that "single-run" mixed two different things: a check that inspects a control's design (tests over config, mocked infrastructure, a fixture) and the control itself executing on its real input. Counting the first as the second inflated the controls shown as "observed once" from 3 to 17. The difference between a Type 1 and a Type 2 report is the same distinction one level up |
| Processing Integrity: input validation in `secure-app` is not mapped to PI1.2 | Map it as design evidence | Those criteria are judged against processing commitments made to customers. There are none. The gap entry says what is closest |
| CC7.2 is mapped with design-only evidence and a note | Leave it as a gap | Logs being produced is real and relevant, but it is a precondition, not monitoring. Mapping it with the note, and listing it under design-only controls, says exactly that |
| Every evidence item must carry at least one `expect` check (a JSON pointer equals a value, or a file contains a string), and a test requires each item's checks to reject every other evidence file | Existence and hash only, which is what the first version allowed for most design items | The cross-vendor review showed that an item with no expectation accepted any file at its path. Redirecting SA-CRYPTO to SECURITY.md was collected without error. The checks are still shallow on purpose and the README says so |
| Cheap re-runs are five commands that only compare. Everything else is hashed | Re-run each repository's `demo.py` | The machine had about 2 GB of free memory. Trivy, Checkov and Terraform were ruled out. What is run and what is only hashed is recorded in `controls/sources.yaml` and in `evidence/collection.json` |
| A re-run uses the evidence repository's own `.venv` when it has one | This repository's interpreter | A repository's check needs that repository's dependencies. Found the hard way, see section 4 |
| A re-run happens only on a clean checkout of the pinned commit | Run on whatever is there | Otherwise the result would describe different code from the evidence that was hashed |
| The collection date lives in one field, `collected_on`, in `evidence/collection.json` | A timestamp in the manifest and the reports | Reruns must not churn. A test recollects with another date and requires the manifest and reports to be byte-identical |
| Negative controls are whole fixture maps run through the real pipeline against throwaway git repositories | Unit tests of the validator only | The claim is about the pipeline. A case counts only if the expected problem code is reported and no other error is, and a positive control must be accepted |
| `demo.py` runs the negative controls every time | Tests only | The README states how many were rejected. That number has to come from a run |
| The sibling repositories are located by folder name under a configurable root | Absolute paths. Git submodules | No absolute path is committed. Submodules would need the repositories published first |
| The threat model repository was listed as pending, with no evidence, until it was pinned | Wait for it. Leave it out silently | The first collection did not include it. This note was later found to be stale: threat-models had commits by then, and the check that it had none was wrong (section 4, entry 18). A pending entry makes the absence visible and the later change small |
| The exact published id set is frozen in `controls/published-ids.txt` with its source, and its SHA-256 is recorded in `soc2map/model.py`. `criteria.yaml` must hold exactly that set. The paraphrases are this repository's own | A count of ids. Copy the criteria text | The cross-vendor review showed that a count let CC6.99 replace CC6.8 unnoticed. The text belongs to the AICPA. A test fails if the criteria file contains the phrasing the official criteria use |
| CI installs actionlint by URL and SHA-256 | A third-party lint action | Same approach as the sibling repositories. The checksum was read from the release's published checksum file on 2026-11-16 |
| Re-pin all five evidence repositories at once, to the final commits the orchestrating agent named, and collect with `--strict` | Move pins one at a time as each repository changed | The repositories were mid-fix during the review round. Pinning a moving target would have recorded half-finished work. With `--strict`, any expectation a sibling no longer meets is a failure, and each one was answered by reading the sibling at its new commit, never by loosening the check |
| threat-models is cited for CC3.2 and CC4.2, and not for CC3.4 | Cite it for CC3.4 as well. Cite it for CC3.2 only | CC3.2: the models identify threats per system and rate each with reasoning. CC4.2: findings are ranked, sent to the party that fixes them, and tracked to a status the validator will not accept without evidence. CC3.4 asks about changes in the environment, business and leadership that affect internal control as a whole; re-modelling one system after a code change is narrower, so it is named as the closest thing in the gap entry instead |
| The threat-models validator run is a `check-run`, not a `control-run` | Treat it as the risk assessment running | It checks that the documents are consistent and that every pointer resolves. That is a check of the analysis, not the assessment process operating on its real input |
| The cloud-baseline admin lock is mapped (CC6.1, CC6.3) with a statement that it is off by default | Leave it out because it is off | It is a real, tested design. Saying in the control statement that a default deployment has none of it keeps the mapping honest |
| GitHub's answers are cited from the copies secure-pipeline committed under `evidence/`, not fetched again | Ask the GitHub API during collection | The collector reads committed bytes at a pin. It needs no network and no token, and it gives the same answer on another day. The cost is written on each item: a saved copy would not notice a later change |
| One blocked pull request makes the merge gate (CTL-01) a `control-run` | Leave it as design until there are more. Call it `operating` | GitHub held back a real merge and then refused it, so design would say less than was seen. It happened once, on a pull request opened to test it, so `operating` would say far more |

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

Caught by the cross-vendor review (an independent review by a model from
another vendor, run by the orchestrating agent after the first build). Each
was reproduced here before it was fixed; the before and after are recorded.

11. **Evidence strength was promoted from any cited report to the whole
    control.** `render.py` took the strongest type among a control's evidence
    items, so a report that ran once anywhere made the control "one observed
    run". CTL-15 counted as observed although its report only inspects
    unpublished disclosure files, and CTL-18 although its report inspects
    mocked infrastructure. The README said 17 of 18 controls had an observed
    run. Fixed by splitting runs into `check-run` and `control-run`, judging
    them per control through `exercises`, and recording `why_type` for every
    run. Now 3 controls are observed executing once (CTL-03, CTL-04, CTL-07),
    14 have a check of the design that ran once, and 1 is design only.
    Regression: `test_a_check_of_the_design_is_not_counted_as_the_control_running`.
12. **A criterion id that does not exist could enter the valid list.** The
    registry was checked only by count. Renaming CC6.8 to CC6.99 in
    `criteria.yaml` and in the control that cites it passed validation,
    collection, all seven negative controls and the positive control
    (reproduced: `ok True`, no errors). Fixed with the frozen published id
    set and its recorded hash. Regressions: the `corrupted-registry` negative
    fixture (rejected with `criteria-registry-altered`),
    `test_renaming_one_criterion_is_rejected_although_the_count_is_unchanged`,
    `test_editing_the_frozen_list_without_the_recorded_hash_is_rejected`.
13. **CTL-04 overstated the vulnerability threshold.** It said a HIGH or
    CRITICAL finding fails the build. At the pinned commit the policy sets
    `unfixed = "report"`, so a HIGH or CRITICAL with no published fix is only
    reported. It also fails Bandit findings at MEDIUM, and allows exceptions
    and one path exclusion. Fixed by stating the threshold and its bypasses
    as they are at the pin, and by quoting the `unfixed` line in SP-POLICY's
    expectations, so a new pin with a different setting fails collection until
    the statement is updated. Regressions:
    `test_ctl04_states_the_threshold_that_the_policy_expectation_pins`,
    `test_ctl04_statement_matches_the_policy_at_the_pinned_commit`.
14. **The Privacy note and two paraphrases went too far.** This one is partly
    the orchestrating agent's error. The README sentence saying anonymizing
    test data "is not evidence against the Privacy criteria" was written by
    the orchestrator in its rewrite of that section. The sentence above it,
    saying a repository "cannot show Privacy", was the builder's. Repository
    artifacts can be design evidence for privacy controls, and the 2022
    criteria document lists anonymization among disposal methods in a point
    of focus under P4.3. The README now says Privacy is out of scope here
    because nothing processes personal information. Separately, the builder's
    paraphrase of P2.1 dropped the condition on explicit consent ("where it is
    required"), and the paraphrase of P6.1 dropped "explicit". Both were
    rewritten, still in this repository's own words, after reading the 2022
    document.
15. **Existing but irrelevant evidence was accepted.** An item with no
    expectation passed for any file at its path. Redirecting SA-CRYPTO to
    `SECURITY.md` was collected without error (reproduced). Fixed by
    requiring an expectation on every item (19 items gained one) and by a
    test that each item's expectations reject every other evidence file. The
    diagram said the collector checks that a "report says what the map
    claims", which was more than it does. It now says "listed strings and JSON
    values present". Regressions: the `irrelevant-file` negative fixture
    (rejected with `expectation-failed`),
    `test_negative_control_an_existing_but_unrelated_file_is_rejected`,
    `test_each_items_expectations_reject_every_other_evidence_file`.
16. **The recollection test compared states it should not have.** It compared
    a fresh collection with the committed one, including whether each
    evidence repository was clean and at its pin. That legitimately differs
    while the repositories are being edited, and the test failed then
    (reproduced: `sources` among the changed keys). Fixed by comparing two
    collections taken back to back under the same state. Regression: the same
    test, `test_recollecting_on_another_day_changes_only_the_collection_record`,
    now requires exactly one changed key, `collected_on`.

Found while fixing those:

17. **One expectation from the first build was too weak.** The new
    cross-file test failed at once on CB-TAG-RULE. Its only expectation was
    the word `DataClassification`, which three other evidence files also
    contain. It now requires the rule's id and its `tags.DataClassification`
    attribute.

Found during the re-pin to the final commits:

18. **Reported a stale fact.** At the end of the first build (16:52) the
    threat-models repository really had no commit; its first commits landed
    at 16:58. In the second round's report the builder repeated "still 0
    commits" without checking again. The orchestrating agent pointed it out
    at the re-pin.
19. **Two more expectations were too broad, caught by the cross-file test.**
    The new rulesets in cloud-baseline and secure-app also have no bypass
    actors and active enforcement, so SP-RULESET's expectations accepted them.
    The threat model of the app quotes its HSTS header, so SA-HEADERS's
    expectations accepted that model. SP-RULESET now also requires its
    ruleset's name, and SA-HEADERS its own header comment and CSP line.

20. **The overclaim I reported was fixed upstream, so the pins moved again.**
    secure-pipeline dfdd97b rewords its gate policy section; threat-models
    1a96b66 re-pins to it and cites the corrected sentence in F-SP-1. Both
    pins moved here, and `--collect --rerun --strict` re-hashed three files
    (the secure-pipeline README and two threat-models files). All 49 items
    match, and no control statement or expectation changed. pytest: 109
    passed plus 1 actionlint test skipped, which passes with ACTIONLINT_BIN set.

Found by a review pass over all six repositories, 2026-11-20:

21. **Five sentences said more than their evidence.** CTL-06 called each fix
    "a single reviewed change"; no review has happened, and VF-PR-DRAFT's own
    caveat said so. CTL-09 said stored data "cannot be made public"; the
    cloud-baseline README says any identity in the account with broad S3
    rights can turn the settings off while the admin lock is off, and it is
    off by default. VF-BRANCHES said each fix is "a single commit"; the
    branches have three or four commits each. TM-VALIDATION said 246 of 246
    pointers; the pinned report says 247 of 247, a count the last re-pin
    (item 20) did not update. SP-CODEOWNERS said the owner "reviews their
    own changes"; GitHub does not let an author approve their own pull
    request, so the owner bypasses the review. Each now says what the
    evidence shows. TM-VALIDATION also expects the count from the report,
    and `test_every_count_in_a_shows_line_is_checked_against_the_evidence`
    fails if a stated count is not an expectation, so the collector checks
    it at every pin.
22. **Re-pinned to the review pass's commits.** secure-app 3d15ec4 and
    cloud-baseline 5dc445d change only documentation; threat-models 545789c
    updates three secure-app data flows and a control text, lists each cited
    file once, and re-pins to those two. `--collect --rerun --strict`
    re-hashed four files (secure-app `docs/threat-model.md`, and the
    threat-models FINDINGS.md, secure-app model and validation report). All
    49 items match, the five cheap re-runs pass, and the evidence types and
    counts are unchanged.
23. **The same review found more sentences that said more than their
    evidence**, and one weakness in my own new test. Statements now say
    "is written to", "is configured to" or "is prepared" where the evidence
    is a file or a local run: CTL-01 (rulesets not applied), CTL-02 (no host
    build has run), CTL-03, CTL-04 and CTL-07 (no GitHub run), CTL-12 and
    CTL-13 (nothing served or delivered), CTL-15 (the disclosure route works
    only after publishing). CTL-08 and SP-WORKFLOW now name the
    security-events write scope on the SARIF jobs. CTL-09, CTL-11, CB-BUCKET
    and CB-TLS-RULE now tell the two bucket policies apart and state the log
    bucket's service-principal exemption. CTL-10 no longer implies the reader
    role is the only route to the data (threat-models F-CB-2). CTL-16, CTL-17,
    CTL-18, CTL-20, CTL-21, SA-STORE, SA-SWEEP, SA-CHECKS, SA-CRYPTO,
    VF-BRANCHES and TM-FINDINGS were narrowed to what their files show.
    CTL-11 now also cites SA-STORE for what the server holds. The count test
    from item 21 accepted "0 of 247" because it matched any integer
    expectation, including the `failed` and `skipped` zeros; it now requires
    the total from a `/total` pointer and the found count from a success
    field, with a negative control for that case and two others.
24. **Re-pinned again after the review's code repairs.** secure-app e21e1ff,
    secure-pipeline c5a277b, cloud-baseline 9ec2c93 and threat-models
    dc5a2c4. `--collect --rerun --strict` first refused to write anything:
    TM-VALIDATION still expected 247 pointers and the new report has 249,
    which is the expectation added in item 21 doing its job. With the count
    updated, 16 files were re-hashed (all changed in this pass), all 49
    items match, the five cheap re-runs pass, and the evidence types and
    counts are unchanged. `tests/test_cli.py` names the secure-pipeline pin
    and was moved with it.

25. **A review of the item 23 and 24 repairs found three more.** The count
    test's negative controls were fixed numbers (0 of 247 and others); after
    the re-pin to 249 they no longer exercised the bug they name, since the
    first version of the test would also have rejected them. They are now
    offsets from the pinned total, and "0 of <total>" fails with that first
    version. CTL-17 promised that a sweep cleans up after a failed delete,
    but the sweep never opens the draft store; it now says so. CTL-07 now
    names the workflow's triggers and the exception register, and CTL-10
    the KMS permission a same-account reader needs with SSE-KMS on.
    Re-pinned to secure-app 0d6c215, secure-pipeline ed9dec0,
    cloud-baseline 937795a and threat-models cc9ccd1, the commits of that
    repair round; `--collect --rerun --strict` matched all 49 items and the
    five re-runs passed.

26. **A second review of the repairs found two more.** CTL-07 said only the
    exception register lets a secrets finding through, but the committed gate
    report has one finding dropped by the policy's single excluded path, and
    CTL-04 and CTL-07 left out the workflow's manual trigger. CTL-17 said the
    sweep opens only the production store; it does so only given the
    production context Netlify supplies (threat-models F-SA-5), and the claim
    marker is meant to stop a second read, which is unverified on the hosted
    store. All four now say so.
    Re-pinned to secure-app f48cb3e, secure-pipeline 4589287, cloud-baseline
    ffd7934 and threat-models 66396b8.

27. **Follow-up round, 2026-11-22.** CTL-17 said draft data must be deleted
    by hand, which holds only when the sweep gets the production context;
    with none it sweeps the non-production store instead. It now says so.
    Re-pinned to the follow-up commits of secure-app, secure-pipeline,
    vuln-fix-log and threat-models.
    A review of that change found CTL-17 still naming only manual cleanup
    when a delete fails; a sweep or a purge also removes the ciphertext, and
    only in the draft store with the production context is manual cleanup
    the one route. It now says so, and the pins moved to the commits that
    fixed the review's findings in those repositories.

## 5. Verification

Run from the repository root with the `.venv` interpreter. "Side by side"
means the five evidence repositories are in the parent folder.

| README claim | How to check it |
|---|---|
| Every number in "The map in numbers" and "Gaps" | `python demo.py --check` regenerates both blocks from `controls/*.yaml`, `evidence/manifest.json` and a fresh negative-control run, and fails if the README differs. Raw values: `python demo.py --json` |
| The README says "five" evidence repositories and "four" evidence types | `python -m pytest -q tests/test_readme.py` |
| The real map is valid, and every criterion is mapped or listed as a gap | `python -m pytest -q tests/test_model.py` |
| The criteria registry is exactly the frozen published id set, and holds none of the official phrasing | `python -m pytest -q tests/test_model.py tests/test_hygiene.py`, and the `corrupted-registry` negative fixture |
| Each negative control is rejected for the stated reason and no other | `python -m pytest -q tests/test_negative_controls.py`, or the "Negative controls" section of `python demo.py` |
| Evidence hashes match the manifest | Side by side: `python demo.py --check --strict`. Each repository line must read "N of N items match the manifest" |
| A tampered hash, a stale report, an edited README number, a moved pin and a broken map are each rejected | `python -m pytest -q tests/test_cli.py` |
| Only 5 of the 22 controls are counted as seen running, and each run says why it has its type | `python -m pytest -q tests/test_model.py -k "check_of_the_design or every_run_says"`, and the last table of `reports/matrix.md` |
| Every evidence item's expectations tie it to its own file | `python -m pytest -q tests/test_cli.py -k "unrelated_file or reject_every_other"` (needs side by side) |
| CTL-04 states the threshold in the pinned policy | `python -m pytest -q tests/test_cli.py -k ctl04` |
| Recollecting on another day changes only the collection record | `python -m pytest -q tests/test_cli.py -k recollecting` (needs side by side) |
| The five cheap re-runs passed in the last collection | `evidence/collection.json`, written by `python demo.py --collect --rerun` |
| No date in generated reports or the manifest | `python -m pytest -q tests/test_cli.py -k no_date` |
| The workflow is pinned, read-only and passes actionlint | `python -m pytest -q tests/test_workflow.py` with `ACTIONLINT_BIN` set or actionlint on PATH. Without it the actionlint test is skipped and says so |
| No local path, private name, stray email address, sales language or compliance claim in any tracked file | `python -m pytest -q tests/test_hygiene.py` |

What was checked outside the code, on 2026-11-16:

- **Criterion ids, against the 2022 document.** Read on 2026-11-16 from
  <https://assets.ctfassets.net/rb9cdnjh59cm/5jT1narHNQNzt4JGlkd1gr/248661d08e42531329d147782a6f8854/Trust-services-criteria.pdf>,
  the source the cross-vendor reviewer used. It is the AICPA's TSP Section
  100, "2017 Trust Services Criteria for Security, Availability, Processing
  Integrity, Confidentiality, and Privacy (With Revised Points of Focus -
  2022)", 75 pages, SHA-256
  `23a099dd1dc273b7a45fda2351f376344c33fcb2911d586036c0e0d631b8ad69`. The ids
  were extracted by script: 61 criteria plus eight privacy section headings
  (P1.0 to P8.0), which are left out. That set is frozen in
  `controls/published-ids.txt`. The P2.1, P6.1 and P4.3 wording behind
  section 4, entry 14 was read there.
- **Criterion ids, earlier cross-checks.** The AICPA's own download page,
  <https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022>,
  needs an account, and none was created. Before the 2022 copy above was
  found, the ids were checked against a publicly hosted copy of the March
  2020 edition (TSP Section 100, 63 pages) and against the Secure Controls
  Framework mapping of the 2022 document (version 2026.3). Both give the same
  61 ids.
- **That the 2022 revision changed only the points of focus.** The notice to
  readers in the 2022 document says the changes to the points of focus do
  not alter the criteria. A CPA firm's article,
  <https://aafcpa.com/2023/07/21/soc-report-2022-revised-points-of-focus/>,
  says the same.
- **"Categories", and the common criteria applying to all five.** Read in the
  March 2020 copy and in the 2022 document. That "principles" is the older name is from the
  agent's memory and was not checked against a source today.
- **Vanta.** The pages and what each showed are in the README. Fetched with a
  tool that converts a page to text and answers questions about it, so the
  findings are a reading of the page text, not a screenshot. The pricing page
  was read in part. The trial form was not submitted.
- **Action commit ids.** `gh api repos/actions/checkout/git/ref/tags/v7.0.1`
  and `gh api repos/actions/setup-python/git/ref/tags/v7.1.0`.
- **actionlint checksum.** Read from
  `https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_checksums.txt`.

Re-pin, 2026-11-17. Pins moved to the final commits the orchestrating agent
named, threat-models added as a fifth source. `python demo.py --collect
--rerun --strict --date 2026-11-17` then failed on four expectations, each a
real change at the new commit:

- secure-pipeline `security/policy.toml`: `fail_on` now includes UNKNOWN and
  `unfixed = "fail"`. CTL-04's statement and SP-POLICY's expectations were
  rewritten to match, including that the Bandit confidence floor applies only
  to MEDIUM.
- secure-app `reports/security-checks.json`: 22 checks, not 20. The two new
  ones (SC-21, SC-22) were read; SC-22 is the redemption verifier, mapped as
  CTL-22.

After the edits the same command passed: every item matched at its pin, and
all five cheap re-runs passed, including threat-models'
`python demo.py --check --require-siblings`. Every sibling was still a clean
checkout afterwards.

Collected again, 2026-12-26. All five pins moved to the commits on each
repository's main branch, and secure-pipeline now holds evidence from GitHub
itself: the live ruleset, one pull request it held back, the refused merge
and the logs of a run. Six items were added for them (SP-RULESET-LIVE,
SP-MERGE-BLOCK, SP-MERGE-REFUSED, SP-RUN-SCA, SP-RUN-IMAGE, SP-RUN-SECRETS).
CTL-01 and CTL-08 went from a check of the design to seen running once. Every
statement that still said nothing had run on GitHub was corrected.
`python demo.py --collect --rerun --strict --date 2026-12-26` failed the first
time on one re-run. secure-app's `node scripts/readme-facts.mjs --check` loads
the project's functions, so it needs the packages from `npm ci`, and the fresh
clone did not have them. The map now says so. With them installed, the same
command accepted everything: 55 of 55 items match at their pins, all five
re-runs passed and 9 of 9 negative controls were rejected.

Tests after this collection, on Windows: 108 passed and 6 skipped in the
working copy. The six need the evidence repositories next to the checkout. In
a fresh clone placed beside them, five passed and one failed: the expectations
of SP-RULESET also accepted SP-RULESET-LIVE, because GitHub's copy holds the
same settings. SP-RULESET now also quotes a line that only the hand-written
file has, and all six pass.

Fresh-clone check after the re-pin, 2026-11-17, of commit `f6db6b4`. Windows:
new `.venv`, hash-checked install, `python demo.py` and `--check` exit 0 and
change no file, `python -m pytest -q` gives 103 passed and 7 skipped (six need
the evidence repositories side by side, one needs actionlint), and
`--check --strict --sources-root` against the real repositories exits 0 with
49 of 49 items matching. Linux (WSL, system PyYAML, no pytest): `demo.py`,
`--check` and the same `--strict` check exit 0 with 49 of 49 matching. Both
clones were deleted. In the working copy with `ACTIONLINT_BIN` set: 110
passed.

Fresh-clone check after the cross-vendor review fixes, 2026-11-16, of commit
`379e6b3`:

- **Windows.** Cloned into an empty temporary folder, new `.venv` with Python
  3.11, `pip install --require-hashes -r requirements.txt`. `python demo.py`
  exited 0 with every evidence repository reported as not found and 9 of 9
  negative controls rejected. `python demo.py --check` exited 0. Neither
  changed a file in the clone. `python -m pytest -q` gave 103 passed, 7
  skipped: six tests that need the evidence repositories side by side, and
  the actionlint test, because actionlint was not on PATH in the clone. From
  the same clone, `python demo.py --check --sources-root` pointed at the real
  repositories exited 0 with 35 of 35 items matching the manifest. Three of
  those repositories had new commits past their pins at the time (they were
  being fixed in the same review round), so `--strict` would fail on the
  `head-moved` warning, as designed. The pins were deliberately not moved.
- **In the working copy**, side by side with the evidence repositories and
  with `ACTIONLINT_BIN` set: 110 passed, 0 skipped.
- **Linux (WSL, Python 3.12.3, git 2.43.0).** Cloned into a temporary folder.
  There is still no `venv` module and no pip there, so the pinned
  dependencies could not be installed and pytest could not run. With the
  system PyYAML 6.0.1: `python3 demo.py` exited 0 with 9 of 9 negative
  controls rejected, `python3 demo.py --check` exited 0, and `--check`
  against the real repositories exited 0 with 35 of 35 items matching the
  manifest recorded on Windows. Both temporary clones were deleted.

The first build's fresh-clone check, of commit `b1213a6`, gave 89 passed and
4 skipped on Windows, and the same Linux result.

Not verified:

- The mappings were not reviewed by anyone with audit experience, or by the
  owner.
- The paraphrases were checked against each criterion's opening sentence in
  the March 2020 copy. The 2022 document says the criteria did not change.
  Only P2.1 and P6.1 were re-read in the 2022 document, after the review
  found them wrong. None was checked against the points of focus.
- Which runs execute a control and which only check its design (`why_type`
  in the map) is this agent's judgement, made once per evidence item. It has
  not been reviewed by anyone with audit experience.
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
- Evidence read from live systems through an API. What GitHub answered is
  cited from the copies secure-pipeline saved.
