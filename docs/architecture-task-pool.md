# Optimization task pool

| Opportunity | State | Falsifiable check or concrete hold |
| --- | --- | --- |
| Historical collection status and skipped rechecks | Implemented locally. Review pending. | An invented collection with a different pin suppresses old recheck counts. Absent, incomplete and corrupt records have distinct outcomes. A skipped command is visible in terminal and README. |
| Preserve excluded-category requests across gap groups | Implemented locally. Review pending. | An invented category split across multiple gap entries prints each request with its criterion IDs. Current committed outputs compare byte for byte. |
| Reject malformed manifest containers and entries through the CLI | Implemented locally. Review pending. | Invented JSON values get structured rejection without a traceback or rewrite. Map-to-manifest and hash semantics are preserved. |
| Clarify source availability labels for a present repository with a missing pin | Implemented locally. Review pending. | An invented Git repository shows distinct states for an absent checkout, a present checkout missing the pin and a reachable pin. Warning and strict-mode semantics are preserved. |
| Add an explicit no-source mode to the CLI or test harness | On hold for interface choice | The CLI already accepts an empty source root. The test helper discovers siblings independently. Choose whether to make sibling-backed tests opt-in or introduce an explicit verification mode with an enforced source boundary. The standalone test checkout provides isolation now. |
| Return structured errors for unreadable report inputs | On hold for diagnostic contract | Invalid UTF-8 outside the collection reader can bypass the current read error contract. Decide which inputs should be rejected versus treated as unavailable. Test each path with invented bytes and verify that no report is written. |
| Validate the digest and byte-count fields before an offline report accepts manifest shape | On hold for evidence contract change | Current shape checks focus on record identity. Tightening schema-1 acceptance needs fixtures for previous receipts and a decision about invalid existing inputs. The receipt and pinned data stay outside this work. |
| Bind a collection to a manifest and exact recheck plan | On hold for format decision | Pin/count equality allows same-size substitutions and says nothing about command-plan identity. A future digest would need canonical inputs, backward compatibility for legacy receipts and a reporting migration. |
| Publish collection and generated artifacts transactionally | On hold for write-path scope | Fault injection between file writes should leave a retryable state or an unchanged previous snapshot. This would change collection persistence, concurrency and recovery semantics. |
| Run sibling collection, cheap reruns, hosted CI or live integrations | Outside this assignment | Source collection, any re-pinning, release and external access require a separate authorization. Audit judgment needs an independent qualified reviewer and organizational evidence. |

Deleting the CLI, the fixture runner, or the generated read models would
remove the public workflow or its evidence. The current improvements remove
duplicated reporting work at shared boundaries and preserve those entry points.
