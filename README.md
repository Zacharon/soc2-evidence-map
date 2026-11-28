# soc2-evidence-map

A machine-checked map from SOC 2 Trust Services Criteria to concrete evidence
in five other repositories, a collector that hashes that evidence at pinned
commits, and a generated report of everything a real audit would need that a
repository cannot supply.

> **This is not an audit, a readiness assessment or assurance.** SOC 2 is a
> report in which a CPA firm gives its opinion on a service organization's
> controls. It is not a property a repository can have, so nothing here is
> "SOC 2 compliant" and nothing here could be. A mapping in this repository
> means "this evidence supports part of that criterion", never "this criterion
> is met".

> **Status: not yet run on GitHub.** This repository has not been pushed, so
> the workflow in `.github/workflows/ci.yml` has never run. It was linted
> locally with actionlint. There is no status badge because there is no run to
> report.

This repository was written by an AI agent (Claude) under the direction of the
repository owner. [DIRECTION.md](DIRECTION.md) records the brief, each
decision, what the AI got wrong, and the command behind every claim. The
fixtures under `tests/fixtures/` are synthetic. The evidence files this map
points at are the committed outputs of the five repositories below, whose own
keys, data and findings are synthetic too.

## SOC 2 in one paragraph

A service organization describes its system and asserts that its controls meet
the Trust Services Criteria. An independent CPA firm examines that and issues
a report with its opinion. The criteria come in five categories: Security,
Availability, Processing Integrity, Confidentiality and Privacy. They do not
have equal standing. The Security criteria are the "common criteria" (CC1 to
CC9), and they are part of every category, so every SOC 2 report covers them.
That is why Security is called the required category. The other four are
added only when the organization's commitments to its customers call for them.
A Type 1 report gives an opinion on whether the controls were suitably
designed at a point in time. A Type 2 report also covers whether they operated
effectively throughout a period. The criteria text belongs to the AICPA and is
not reproduced here: [`controls/criteria.yaml`](controls/criteria.yaml) holds
the ids with this repository's own paraphrases and a pointer to the
[official document](https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022).

## What is here

The usual version of this project is a table that says "encryption maps to
Confidentiality". This one starts from what an auditor asks for: a control,
the criterion it supports, and dated evidence that the control ran.

```mermaid
flowchart TD
    crit[("controls/criteria.yaml<br/>every valid criterion id,<br/>paraphrased")]
    pub[("controls/published-ids.txt<br/>frozen published id set<br/>and its hash")]
    map[("controls/control-map.yaml<br/>control -> criteria -> evidence ids<br/>+ what an auditor still needs<br/>+ criteria with no evidence")]
    pins[("controls/sources.yaml<br/>one pinned commit per repository")]

    subgraph repos["Evidence repositories (read-only, side by side)"]
        r1["secure-pipeline"]
        r2["cloud-baseline"]
        r3["vuln-fix-log"]
        r4["secure-app"]
        r5["threat-models"]
    end

    crit --> val
    pub --> val
    map --> val
    pins --> val
    val{"Validate<br/>registry differs from the published ids?<br/>unknown id? control with no evidence?<br/>item with no content expectation?<br/>criterion left unaccounted for?"}
    val -- "any problem" --> stop["Rejected, exit 1"]
    val -- "clean" --> col

    repos -- "git cat-file blob PIN:PATH" --> col
    col["Collect or verify<br/>file exists at the pin?<br/>SHA-256 matches the manifest?<br/>listed strings and JSON values present?"]
    col -- "missing file, hash mismatch,<br/>unmet expectation" --> stop
    col --> man[("evidence/manifest.json<br/>commit + SHA-256 per file")]
    col --> rec[("evidence/collection.json<br/>the collection date, cheap re-runs")]

    man --> ren["Render"]
    map --> ren
    ren --> matrix["reports/matrix.md"]
    ren --> gaps["reports/gaps.md"]
    ren --> tables["README tables below"]

    fix[("tests/fixtures/negative<br/>maps with one planted defect")] -- "each must be rejected" --> val
```

- [`controls/control-map.yaml`](controls/control-map.yaml): the map.
  Each control has a statement, the criterion ids it supports, evidence items,
  what an auditor would still need, and what would turn it into period
  evidence. It also lists every criterion that has no evidence, with the reason.
- [`controls/sources.yaml`](controls/sources.yaml): the five evidence
  repositories, the commit each is pinned at, what each one says it has not
  verified, and the cheap commands that re-check it.
- `soc2map/`, `demo.py`: the validator, the collector and the report writer.
- [`evidence/manifest.json`](evidence/manifest.json): commit id and SHA-256 of
  every evidence file, as collected.
- [`reports/matrix.md`](reports/matrix.md) and
  [`reports/gaps.md`](reports/gaps.md): generated, committed, readable without
  running anything.
- [System architecture](docs/architecture.md): modules, reporting contracts,
  and the decisions and verification records for local changes.

## The map in numbers

<!-- BEGIN GENERATED: summary -->
Generated by `python demo.py`. Do not edit by hand.

| Measure | Value |
|---|---|
| Controls in the map | 22 |
| Evidence items (distinct files) | 49 |
| Evidence items typed design | 41 |
| Evidence items typed check-run (a check of the design ran once) | 6 |
| Evidence items typed control-run (the control itself ran once) | 2 |
| Evidence items typed operating (over a period) | 0 |
| Valid criteria ids | 61 |
| Criteria with some evidence | 14 |
| Criteria with no evidence | 47 |
| Criteria in scope | 38 (Security, Availability, Confidentiality) |
| In scope with some evidence | 14 |
| In scope with no evidence | 24 |
| Controls whose best evidence is design only | 1 |
| Controls whose best evidence is a check that ran once | 18 |
| Controls observed executing once | 3 |
| Controls with operating evidence | 0 |
| Negative controls rejected | 9 of 9 |

Coverage by category:

| Category | In scope here | Criteria | With some evidence | Which |
|---|---|---|---|---|
| Security | yes | 33 | 11 | CC2.3, CC3.2, CC4.2, CC6.1, CC6.3, CC6.6, CC6.7, CC6.8, CC7.1, CC7.2, CC8.1 |
| Availability | yes | 3 | 1 | A1.2 |
| Confidentiality | yes | 2 | 2 | C1.1, C1.2 |
| Processing Integrity | no | 5 | 0 | none |
| Privacy | no | 18 | 0 | none |

Evidence by repository:

| Repository | Pinned commit | Design | Check-run | Control-run | Operating |
|---|---|---|---|---|---|
| `secure-pipeline` | `500daeaeb7` | 9 | 1 | 1 | 0 |
| `cloud-baseline` | `ffd7934061` | 11 | 0 | 1 | 0 |
| `vuln-fix-log` | `c0317b4c38` | 2 | 3 | 0 | 0 |
| `secure-app` | `b7ede54abc` | 14 | 1 | 0 | 0 |
| `threat-models` | `8faad75650` | 5 | 1 | 0 | 0 |

Evidence was last collected on 2026-11-22. 5 of 5 cheap re-run commands passed in that collection.
<!-- END GENERATED: summary -->

Evidence comes in four types, and the map says which each item is:

| Type | Meaning | What it can support |
|---|---|---|
| `design` | A file that defines the control: configuration, policy, code, a document | That the control was designed, as in a Type 1 report |
| `check-run` | A committed report from one run of a check that inspects the control's design: tests over its configuration files, a mocked or offline environment, a deliberately bad fixture | That the design holds up. Not that the control ever ran on its real input |
| `control-run` | A committed report from one observed execution of the control itself on its real input. The item names the controls it executed | That the control can work. One observation |
| `operating` | Records that the control ran throughout a period, with the population they cover | Operating effectiveness, as in a Type 2 report |

The type belongs to the pair of control and evidence, not to the file alone.
One local gate run, for example, executed the vulnerability scans on the
repository's real code, so it is a `control-run` for the scanning control. The
same report counts only as a `check-run` for the merge gate, because no merge
was ever blocked or allowed. The matrix gives the reason for every run's type.

There is no `operating` evidence here, and the collector refuses that label
unless the item states its period and population. Each control in the map has
a `to_period_evidence` line saying what would have to exist: in most cases
the retained pull request and workflow run history, once the repositories are
pushed and the gates have run for some months.

One control, as it appears in the matrix:

> **CTL-01: Merge gate.** In three of the repositories, a committed branch
> ruleset is written so that a change reaches the default branch only through
> a pull request whose required checks have passed, with no bypass. The
> rulesets are not applied, so today nothing is enforced. Supports part of
> CC8.1. Evidence: three branch
> rulesets (design, committed but not applied), the workflow (design, never
> run on GitHub), one local gate run and one local negative-control run (each
> a check-run for this control, since no merge was ever gated). An auditor
> would still need the rulesets exported from live settings, the population of
> merged changes with a sample, approval by someone other than the author, and
> the emergency change path.

## Gaps

This is the page to read: [`reports/gaps.md`](reports/gaps.md). Summary:

<!-- BEGIN GENERATED: gaps -->
Generated by `python demo.py`. Do not edit by hand.

Of the 38 criteria in scope, 24 have no evidence at all. Of all 61 criteria, 47 have none.

| Criteria with no evidence | Count | Why not | Reason |
|---|---|---|---|
| CC1.1 to CC1.5 | 5 | Needs an organization | Integrity, board oversight, structure, competence and accountability are properties of an organization and its people. There is no organization here, only repositories. |
| CC2.1, CC2.2 | 2 | Needs an organization | These are about information flowing to the people who run controls, and about telling staff their responsibilities. A repository has no staff. |
| CC3.1, CC3.3, CC3.4 | 3 | Needs an organization | Stating objectives, considering fraud and assessing business change are management activities. Threat models of three systems do not cover them. |
| CC4.1 | 1 | Needs an organization | This is management evaluating whether its controls are present and functioning, on a schedule or separately. The negative controls in these repositories test a gate, and the threat models read the controls of three systems once. Both are narrower. |
| CC5.1 to CC5.3 | 3 | Needs an organization | These ask how the organization selects controls against its risks and deploys them through policy. The repositories contain controls, not the selection process or the policies. |
| CC6.2 | 1 | Needs an organization | Registering, authorizing and removing accounts needs a population of people and accounts. No identity provider or account list exists here. |
| CC6.4, CC6.5 | 2 | Needs an organization | Physical access and disposal of physical media cannot be shown by source code. |
| CC7.3 to CC7.5 | 3 | Needs a running system | Evaluating events, responding to incidents and recovering need events and incidents, or at least a rehearsal. Nothing is deployed, so nothing has happened. |
| CC9.1 | 1 | Needs an organization | Mitigating business disruption is continuity planning and insurance, which belong to an organization. |
| CC9.2 | 1 | Needs an organization | Vendor management means assessing the companies relied on. Pinning a third-party action to a commit id controls what code runs. It does not assess the vendor. |
| A1.1, A1.3 | 2 | Needs a running system | Capacity monitoring and recovery testing need something running and something to restore. Nothing has been deployed or restored. |
| PI1.1 to PI1.5 | 5 | Category not in scope | These are judged against documented specifications of what a system processes for its customers. Input validation and passing tests exist here, but there are no customers and no processing commitments to judge them against. |
| P1.1, P2.1, P3.1, P3.2, P4.1 to P4.3, P5.1, P5.2, P6.1 to P6.7, P7.1, P8.1 | 18 | Category not in scope | Privacy criteria cover notice, consent, collection, use, access, disclosure, quality and complaints for personal information. Nothing here collects personal information, and the secret application is designed to have no accounts. Avoiding collection is a design choice, not evidence of a privacy program. |

- Controls with design-only evidence: 1. CTL-13 (Logs are produced for later monitoring).
- Controls whose best evidence is a check that ran once: 18 of 22.
- Controls observed executing once: 3 of 22. CTL-03 (Infrastructure policy gate), CTL-04 (Vulnerability scanning with a failing threshold), CTL-07 (Secrets stay out of source).
- Controls with evidence of operating over a period: 0 of 22.
- Things no repository can supply, listed in the gap report: 8.
<!-- END GENERATED: gaps -->

The gap report also carries each evidence repository's own "not verified"
statements, because they bound every row of the matrix: no workflow has run
on GitHub, the branch ruleset is not applied, nothing has been applied to a
cloud account, and the application is not deployed.

## What the collector rejects

A collector that accepts the real map has shown little. Each folder under
[`tests/fixtures/negative/`](tests/fixtures/negative/) holds a map with one
planted defect, and `python demo.py` runs every one through the real pipeline
against a throwaway git repository. A case counts only if the expected problem
is reported and no other error is.

| Fixture | Planted defect | Must be rejected with |
|---|---|---|
| `dangling-pointer` | Evidence path that does not exist at the pinned commit | `dangling-evidence` |
| `unknown-criterion` | A control cites `CC6.9`, which is not a criterion | `unknown-criterion` |
| `control-without-evidence` | A control with a claim and no evidence | `no-evidence` |
| `tampered-evidence` | A report edited after its hash was recorded | `hash-mismatch` |
| `operating-without-period` | Evidence labelled as operating, with no period or population | `operating-without-period` |
| `unaccounted-criterion` | Criteria silently left out of the map | `unaccounted-criterion` |
| `evidence-says-otherwise` | The map says the report reads CAUGHT. It reads PASS | `expectation-failed` |
| `irrelevant-file` | An evidence path that exists but points at an unrelated file | `expectation-failed` |
| `corrupted-registry` | The criteria registry holds CC6.99 in place of CC6.8. The id count is unchanged | `criteria-registry-altered` |
| `good` | None. The positive control | accepted with no error |

The observed result is in the table under "The map in numbers", and per case
in [`reports/summary.json`](reports/summary.json).

## Compliance automation platforms, and Vanta

A compliance automation platform sits between an organization's systems and
its auditor. In general terms it does four things:

1. **Integrations.** It connects to the cloud account, the identity provider,
   the code host, HR and device management through their APIs, and reads how
   they are configured and who has access.
2. **Continuous tests.** It runs checks against that data on a schedule, for
   example "every storage bucket blocks public access" or "every account has
   a second factor", and flags the ones that fail.
3. **Evidence collection.** It keeps the dated results, along with policies
   and other documents, filed against the criteria of a framework.
4. **Auditor access.** The audit firm gets a view from which to pull evidence
   and choose samples.

This repository reproduces a small part of the third item by hand, and a hint
of the second:

| A platform | This repository |
|---|---|
| Reads live systems through integrations | Reads committed files in five git repositories. Nothing live exists to read |
| Tests run continuously | Checks run when someone runs `python demo.py` |
| Evidence is dated and accumulates over a period | One collection, one date. No period |
| Covers people, devices, vendors and policies | Covers none of them |
| Auditor workspace, and an audit at the end | No auditor and no audit |
| Framework content licensed and maintained | Criterion ids with one-line paraphrases |

It is not an equivalent and is not meant to look like one. It shows the shape
of the work: a control, a criterion, a pointer to evidence, a hash, a date, and
an honest list of what is missing.

**The Vanta trial.** The advice this portfolio was built from suggests using a
Vanta free trial. What Vanta's public site showed on 2026-11-16:

- <https://www.vanta.com/> and <https://www.vanta.com/pricing>: the calls to
  action that were read are "Get a demo" and "Get personalized pricing". No
  prices are shown and no trial link was found on either page. The pricing page
  is long and only its first part was read.
- <https://www.vanta.com/trial-sign-up>: a page headed "Start your free 7-day
  Vanta trial", reached by web search, not from the pages above. It is a form.
  The page says the trial covers the SOC 2 and ISO 27001 frameworks and Access
  Reviews, that credentials arrive by email within an hour, that signing up
  means agreeing to connect a cloud provider and an identity provider, and
  that you are then sent to book a meeting with a representative.
- <https://www.vanta.com/trial-sign-up-ent>: a second page headed "Start your
  free 14 day Vanta trial", listing compliance, Trust Center and vendor risk
  management.

So a trial is advertised, behind a form, and it expects real cloud and
identity accounts to connect to. The form was not submitted, so who is
accepted, and whether a personal address is enough, is unknown. This
repository does not use Vanta. Opening an account is the owner's decision, and
there is no cloud account or identity provider here for it to read.

## Two notes on the advice this was built from

The advice says "SOC 2 is built on five core principles, known as the Trust
Services Criteria", marks Security as "the only required criterion for all
SOC 2 audits", and then maps DevSecOps practices to all five, including
Privacy (for example "Use data anonymization scripts in non-production
environments"). It gets the required-versus-optional split right. Two things
are worth adding:

- The current criteria document calls the five "categories". "Principles" is
  the older name. Security is covered by the common criteria (CC1 to CC9),
  which apply to every report.
- Privacy is out of scope in this map because nothing here processes
  personal information, not because a repository can never support it.
  Repository artifacts can be design evidence for privacy controls: a
  retention job, a disposal or anonymization script, a data inventory kept as
  code. The 2022 criteria document lists anonymization among the ways personal
  information can be disposed of, in a point of focus under P4.3. What a
  repository cannot supply is the rest of those criteria: notice to real data
  subjects, consent records, access requests and disclosures. With no personal
  information collected, an anonymization script here would have nothing to
  anonymize, so the map lists Privacy as a gap instead of stretching a mapping
  to fill the row.

## Run it

Needs Python 3.11 or newer and git.

```
python -m venv .venv
.venv/Scripts/python -m pip install --require-hashes -r requirements.txt    # Windows
.venv/bin/python -m pip install --require-hashes -r requirements.txt        # Linux, macOS

python demo.py            # validate, verify, run the negative controls, rewrite reports if they changed
python demo.py --json     # the same result as JSON
python demo.py --check    # write nothing; fail if a committed report or this README is stale
python -m pytest -q
```

On its own, this repository cannot re-hash the evidence, because the evidence
lives in five other repositories. `python demo.py` then says so, skips that
step, and still checks the map, the manifest, the reports and the negative
controls against each other. That is what CI does.

To re-verify the hashes, put the evidence repositories side by side with this
one (the default), or say where they are:

```
python demo.py --sources-root path/to/folder
python demo.py --source secure-app=path/to/secure-app
python demo.py --collect --rerun      # re-read the evidence, rewrite the manifest, run the cheap re-checks
```

`--collect` reads every evidence file from git at the commit pinned in
`controls/sources.yaml` and records its SHA-256. `--rerun` also runs the cheap
check commands listed there, inside each repository, and only when that
repository is a clean checkout of its pin. Reruns do not churn: the only field
that depends on the calendar is `collected_on` in
[`evidence/collection.json`](evidence/collection.json).

The collection footer describes the stored run. It displays recheck outcomes
when the record's source pins and evidence counts match the current map and
reports skipped commands separately. In `--json` output, `collection_status`
describes that comparison. `evidence_reverified` counts the items verified by
the current invocation. Each result's `sources` entry reports `pin_available`
as `true` or `false` for a present checkout and `null` for an absent checkout.

Exit codes: 0 accepted, 1 something was rejected, 2 the command could not run.
`--strict` turns warnings (an absent repository, a repository whose HEAD has
moved past its pin) into failures. `make demo`, `make check` and `make test`
are thin wrappers.

## Known limits

- **A hash proves a file has not changed. It does not prove the file is true.**
  The evidence files were written by the same party that wrote this map, and
  no independent person has inspected any of it.
- **The evidence is thin by nature.** Most items are design evidence. Of the
  runs, most are checks of a design, a few are one local execution of the
  control, and none covers a period. No workflow in any of the
  five repositories has run on GitHub.
- **Mappings are judgement.** Which criterion a control supports was decided
  by an AI agent reading the criteria, not by an auditor. A practitioner might
  map differently, and would test against the points of focus, which this
  repository does not use.
- **The criteria paraphrases are not the criteria.** The id set was checked
  against the 2022 criteria document and is frozen in
  [`controls/published-ids.txt`](controls/published-ids.txt) (see DIRECTION.md
  section 5). The one-line summaries are this repository's own and lose detail.
- **Expectations are shallow.** Each evidence item lists a few strings its
  file must contain, or JSON values its report must hold, such as a verdict. A
  test requires each item's expectations to reject every other evidence file,
  so they tie a file to its control. They do not show the file is correct, and
  the collector does not re-derive any report. Only the cheap commands listed
  in `controls/sources.yaml` are ever re-run. The scanners, Terraform and the
  application's test suite are not: their reports are hashed, not regenerated.
- **CI cannot see the evidence.** In CI the evidence repositories are absent,
  so hashes are re-verified only when someone runs the collector next to them.
- **Pins go stale.** If an evidence repository gets a new commit, this map
  still points at the old one until someone moves the pin and re-collects.
  The collector warns when a repository's HEAD has moved.
- **The threat models are evidence about evidence.** They were written by
  the same kind of author as the repositories they model, and a finding they
  mark resolved was read at a pinned commit, not tested. They are cited as
  design and check-run evidence only.
- **The test suite ran on Windows only.** On Linux (WSL) a fresh clone ran
  `python demo.py`, `python demo.py --check` and the hash re-verification
  against the real evidence, all with exit code 0. pytest was not run there,
  because that environment had no pip, and it used the system PyYAML instead
  of the pinned one. The workflow targets Ubuntu and is untested there until
  the first push.

## What I would do next

1. Push the six repositories, apply the branch rulesets, and let the gates run
   for a few months. Then add the first `operating` evidence: the workflow run
   history for a stated period, with its population.
2. Run the collector on a schedule and keep every dated manifest, so the
   history of collections becomes evidence in its own right.
3. Collect from the GitHub API as well as from files: the live ruleset,
   branch protection, and who has access. That is the first real integration.
4. Move the threat-model findings into an issue tracker with dates and due
   dates, so CC4.2 gets timeliness evidence.
5. Have someone with audit experience review the mappings, and record what
   they change in DIRECTION.md.
6. Write the smallest honest policy set (access, change, vulnerability,
   incident) so the governance rows have something to point at, and mark it
   as design evidence only.

## Layout

```
controls/criteria.yaml       valid criterion ids, paraphrased, with the official source
controls/control-map.yaml    controls, criteria, evidence, gaps
controls/sources.yaml        evidence repositories, pinned commits, their stated limits
soc2map/                     validator, collector, renderer, negative-control runner
demo.py                      the one command
evidence/                    manifest.json (hashes) and collection.json (date, re-runs)
reports/                     matrix.md, gaps.md, summary.json (generated, committed)
tests/                       pytest, and fixtures the collector must reject
DIRECTION.md                 brief, decisions, corrections, what the AI got wrong, verification
```

## License

MIT. See [LICENSE](LICENSE).
