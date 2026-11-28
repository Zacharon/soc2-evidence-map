# Architecture decisions

[DIRECTION.md](../DIRECTION.md) owns the original build and review decisions.
This record covers the reporting changes and the choices considered here.
Local checks exercise the existing CLI and its generated views. Review for
these changes is pending.

## Historical collection metadata

`cli.run` loaded `evidence/collection.json` directly and passed it to
`render.readme_block`. The footer described historical rechecks without
checking their source pins or evidence counts. It omitted skipped commands.
Invalid JSON could raise an exception, and some invalid values looked like a
missing receipt. The fixture tests established each failure before the change.

- Keeping the original decoder and adding copy to the README would leave
  malformed inputs and silent omission at the same entry point.
- Deleting the footer would remove the misleading attribution at the cost
  of losing useful history. The raw receipt still needs input handling.
- A new manifest-bound receipt or command digest would require a format and
  migration decision and newly collected data.
- The selected boundary validates the record at the CLI, compares available
  pin/count pairs in `evidence.collection_status`, and shares one historical
  caption between terminal text and the generated README. The summary
  already holds the fixture verdicts, so the renderer no longer takes the
  same result through a second argument.

The existing receipt stays intact in `--json`. `collection_status` is
additive and uses `matching-source-pins-and-counts`,
`different-source-pins-or-counts`, `unbound-source-pins-or-counts` or `missing`
on completed report runs. Invalid storage yields the CLI's existing cannot-run
exit. Matching pin/count pairs establish the scope of that comparison.
`evidence_reverified` still reports the current invocation independently.

## Evidence requests for an excluded category

`gaps_markdown` chose the first gap entry intersecting each excluded category.
`validate` allows one category to be distributed across multiple disjoint
entries. The supported structure could hide evidence requests in the report.

- Keeping the first entry loses data for a permitted map.
- Deleting the request column would remove the basis for the evidence gap.
- Enforcing exactly one entry per category would reject a valid map and
  prevent per-criterion requests. Flattening to separate rows would change
  the existing category counts and table layout.
- The selected boundary groups the category's criteria by their validated
  gap ID. A multi-entry row names the criteria associated with each request.
  Single-entry rows keep their committed format. The renderer reuses
  `expand_gap` for per-entry expansion and uses the domain's gap lookup when
  reporting by criterion. This removes repeated reconstruction of the whole
  gap index from the README and gap summary paths.

The change reaches the gap report through `cli.run`; the README gap table
and JSON summary still count the same underlying criteria. Scope and the
reason codes remain owned by the model.

## Manifest diagnostics on malformed data

`evidence.verify` already handles non-object manifest containers and entries.
The report path independently dereferenced the same values, which could raise
before the CLI printed the rejection.

- Guarding each renderer independently duplicates the interpretation of a
  reportable entry container.
- Deleting all report previews after any verification error would also remove
  the existing `--check` stale-output diagnostics for damaged entries.
- Changing the manifest schema would exceed this diagnostic fix.
- The selected boundary shares `evidence.manifest_entries` between verification
  and CLI report assembly. The renderer receives the normalized container and
  substitutes a placeholder for non-object entries. The verifier retains its
  original rejection codes. An error still prevents generated file writes.

## Source availability in verification output

`evidence.verify` already knows which present repositories contain their pins.
The terminal view inferred a moved HEAD from a Boolean and showed a match
count even for a checkout where the pin could not be read.

- Removing source rows makes an offline run harder to interpret.
- Rebuilding availability from problem codes in `human()` couples the
  presentation to diagnostic strings and duplicates the verifier's state.
- Replacing all source status fields would break JSON consumers.
- The selected boundary records `pin_available` at verification for present
  checkouts. The CLI adds `null` for absent sources while retaining the
  verifier's existing internal record shape. The terminal view displays an
  unavailable pin directly. A known HEAD that differs from the pin leaves
  commit ancestry unspecified.

The verifier and terminal view keep their existing source warnings and error
codes. `collection_record` selects its own fields, so the added runtime
status does not change the stored receipt.

## Decisions requiring a separate scope

New collection provenance formats, migration of historical evidence, and
transactional collection would change storage contracts. The task pool
records these holds. Each requires explicit selection before implementation.
