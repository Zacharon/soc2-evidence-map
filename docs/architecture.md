# System architecture

The map connects criterion IDs to controls and each control to one or more
evidence files recorded at source commits. It distinguishes design, a check
of the design, one observed execution and period evidence. Files and hashes
support provenance. Mapping judgments and any assessment of control design
or operation require separate evidence and professional review. The original
brief, prior decisions and verification history are in [DIRECTION.md](../DIRECTION.md).

```mermaid
flowchart LR
    CLI[demo.py and Makefile] --> App[soc2map.cli]
    App --> Model[soc2map.model]
    App --> Evidence[soc2map.evidence]
    App --> Cases[soc2map.negative]
    App --> Render[soc2map.render]
    Cases --> Model
    Cases --> Evidence
    Evidence --> Model
    Render --> Model
    Model --> YAML[Criteria, map and source metadata]
    Evidence --> Git[Git object reads and optional local rechecks]
    App --> Store[Manifest, collection record, reports and README]
    Cases --> Fixtures[Invented Git fixtures]
```

The first-party import graph is acyclic. `cli` is the composition boundary.
The renderer depends on domain objects and produces text and JSON-ready data.
It receives captured metadata through arguments and does not read Git or files.

## Runtime and contracts

| Module | Responsibility and state | Callers and downstream contracts |
| --- | --- | --- |
| [`demo.py`](../demo.py), [`soc2map/__init__.py`](../soc2map/__init__.py) | Script entry and package marker | Human shell, automation, Make and CI invoke `demo.py`, which returns `cli.main()`'s status. The package exposes no separate service API. |
| [`soc2map/cli.py`](../soc2map/cli.py) | Resolves paths and command modes, loads the map and stored receipts, orchestrates collection or verification and compares generated text | `--check` writes no project output. Default mode rewrites stale reports on accepted input. `--collect` reads at declared pins. `--json` exposes the same run as text. Exit `0` accepted, `1` rejected, `2` cannot run. `--strict` treats warnings as failures. Tests exercise the subprocess and `main(root=...)`. |
| [`soc2map/model.py`](../soc2map/model.py) | Safe YAML load, published ID digest, scope, references, evidence expectations, exercises, gap coverage and per-control evidence strength | The CLI and negative runner load and validate. `ControlMap` owns criterion and evidence relationships. `Problem` supplies severity, code, location and message. Renderer and evidence code consume the validated map. |
| [`soc2map/evidence.py`](../soc2map/evidence.py) | Locates local source worktrees, reads pinned blobs, evaluates expectations, builds and compares schema-1 manifest records, and records current hashes and historical collection metadata | CLI and fixture runner use `collect` and `verify`. Manifest entries bind ID, source, path, commit, bytes and SHA-256. Missing sources warn in verify and fail collection. Optional `--rerun` uses configured argv on a clean checkout at the pin, with a timeout, and records pass, fail or skipped. |
| [`soc2map/negative.py`](../soc2map/negative.py) | Builds temporary Git repositories from invented files and runs each case through load, validate, collect and verify | Every CLI report run gets observed fixture results. The expected error must be the only error code. The positive case must be accepted. Test-only `make_repo` also builds the shared invented sample. |
| [`soc2map/render.py`](../soc2map/render.py) | Deterministic summary, matrix, gap report, README tables and shared collection caption | `cli.run` calls the report generators. CLI text and the README share the collection caption. The summary owns counts, Markdown owns presentation, and the CLI owns writes and stale comparison. |

## Source of truth and trust boundaries

| Surface | Owner and lifecycle |
| --- | --- |
| [`controls/criteria.yaml`](../controls/criteria.yaml) and [`controls/published-ids.txt`](../controls/published-ids.txt) | Published criterion IDs and category structure, locally paraphrased. The frozen ID set and its digest in `model.py` protect the registry from silent ID substitution. |
| [`controls/control-map.yaml`](../controls/control-map.yaml) | Curated scope, claims, evidence references, expected content and gaps. Evidence IDs are shared across controls. Run evidence is graded per control through `exercises`. Every criterion is mapped or explicitly assigned to a gap. |
| [`controls/sources.yaml`](../controls/sources.yaml) | Declared source locations, immutable commit IDs, source limitations and optional local commands. Existing pinned data was kept outside this work. |
| [`evidence/manifest.json`](../evidence/manifest.json) | Historical pin and hash record. Offline verification checks its correspondence to the map. A hash is reverified only when the pinned blob can be read now. |
| [`evidence/collection.json`](../evidence/collection.json) | Historical date, source pin and count metadata, and recorded rechecks. Its match with declared pins and counts does not bind each file or command or attest to present operation. |
| [`reports/summary.json`](../reports/summary.json), [`reports/matrix.md`](../reports/matrix.md), [`reports/gaps.md`](../reports/gaps.md), [README](../README.md) | Checked-in generated views plus hand-authored README sections. The standalone check compares bytes. README fences delimit generated content. Current source availability appears in the CLI. The generated files describe the recorded map. |

The command runs with the caller's filesystem and Git permissions. It has no
application identities, tenant boundary, access policy, database, cache,
browser UI, server, background worker or network client. Input configuration
includes the source root flag, the `EVIDENCE_SOURCES_ROOT` fallback and explicit
source overrides. Rechecks use local interpreters and are intended for trusted
configuration. Diagnostics use CLI text or structured JSON. There is no log
service or automatic runtime retry. Multiple generated files and the collection
pair are written separately. Concurrent writers and interruption do not have a
transaction or recovery protocol.

## Tests, toolchain and remaining evidence

| Tracked surface | Coverage |
| --- | --- |
| [`tests/conftest.py`](../tests/conftest.py), [`tests/test_evidence.py`](../tests/test_evidence.py), [`tests/test_negative_controls.py`](../tests/test_negative_controls.py), [`tests/fixtures/negative`](../tests/fixtures/negative) | Sample repository, source absence, hash and expectation checks, and exact fixture verdicts. Case folders own their YAML and optional synthetic manifest and evidence files. |
| [`tests/test_model.py`](../tests/test_model.py), [`tests/test_reporting.py`](../tests/test_reporting.py), [`tests/test_cli.py`](../tests/test_cli.py) | Registry, model rules, local fixtures, historical reporting labels, output parity, exit codes, drift and stale artifacts. Sibling-backed cases are excluded from scoped verification. |
| [`tests/test_readme.py`](../tests/test_readme.py), [`tests/test_hygiene.py`](../tests/test_hygiene.py), [`tests/test_workflow.py`](../tests/test_workflow.py), [`tests/fixtures/workflows`](../tests/fixtures/workflows) | README references and claims, tracked-text hygiene, workflow permissions and pin checks. External actionlint is a separate check. |
| [`Makefile`](../Makefile), [`requirements.in`](../requirements.in), [`requirements.txt`](../requirements.txt), [CI workflow](../.github/workflows/ci.yml) | Thin wrappers, Python dependency input and generated hash lock, and an offline-style workflow on Ubuntu with Python 3.11. Hosted work is outside the local evidence. |
| [`.gitattributes`](../.gitattributes), [`.gitignore`](../.gitignore), [`LICENSE`](../LICENSE), [DIRECTION](../DIRECTION.md) | LF contract, local artifacts excluded, repository license, historical rationale and known evidence boundaries. |

The existing Python CLI with PyYAML and Git is the smallest interface that
uses the pinned bytes and emits readable and machine-readable reports. A
spreadsheet drops automatic source and registry checks. A database adds
migration and lifecycle work to a single-snapshot repository. A hosted service
would add identity, secret storage and access boundaries with no local need.

The [decisions](architecture-decisions.md) trace duplicated reporting logic and
changes at its callers. The [task pool](architecture-task-pool.md) tracks held
and remaining options. The [progress record](architecture-progress.md) records
actual results and unverified surfaces.
