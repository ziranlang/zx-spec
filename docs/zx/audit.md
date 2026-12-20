# ZX01 completeness and evidence

This audit separates the complete published wire layout and reader algorithms
from runtime semantics that this standalone repository cannot execute or prove.
No complete semantic verifier, finished language-policy extraction, format freeze
or portable host implementation is claimed. ZX01 is the only format covered.

## One authority for each fact

| Subject | Authoritative input | Reader-facing coverage | Verification |
| --- | --- | --- | --- |
| Container, table and record layouts | [image.md](image.md#encoding) | Field order, counts, units, padding, sentinel and revisions | Binary framing corpus and generated 33-word layout |
| Descriptor tags and offsets | [descriptors.h](../../src/zx/descriptors.h) and image.md | All eight tags; flags, exact starts, earlier children, callable properties | Descriptor fixtures, revision 1 and 2 |
| Register types and supported opcodes | [wire.h](../../src/zx/wire.h) | Generated numeric index labels supported subset separately | Generation rejects missing opcode documentation |
| Operand semantics | [image.md](image.md#core-operations) | Core operations, terminators, memory, numeric modes and effects | Selected typed predicates; not complete general typing |
| SSA availability and CFG | [ssa.h](../../src/zx/ssa.h) | Entry, edges, parameters, terminators and dominance | Graph oracle and complete-image SSA fixtures |
| Signatures and call frames | [signatures.h](../../src/zx/signatures.h) | Accepted parameters/results, conventions and initializers | Signature and direct-call/closure fixtures |
| Host declarations | [capabilities.h](../../src/zx/capabilities.h) | Exact provider/ABI, operation names, duplicate families | Capability fixtures; no provider calls |
| Compatibility IDs and frames | [intrinsics01.h](../../src/zx/intrinsics01.h) | All IDs including VARARGS; counts, roles and selector holes | Intrinsic fixtures and exact algorithm appendix |
| Builtin IDs | [builtin_ids.h](../../src/zx/builtin_ids.h) | Full exact declarations in generated reference | Shared header boundary; no renumbering |
| Error requirements | [image.md](image.md#verification-and-errors) | Categories, offset/context and atomic rejection | CLI exit codes and cursor; helper diagnostic index |
| Real example bytes | [image.md](image.md#reference-vector) | First library and arithmetic block, step by step | Exact binary equality and C99 checker |
| Reader presentation | [guide.md](guide.md) and SVG sources | Prose equivalents, tables, glossary and navigation | Local links/anchors and SVG structure checks |

Generated reference.md embeds the exact seven header bodies and standalone
scanner, so every implemented predicate and API is available without an SDK or
external website. This is generated presentation of the same source, not another
hand-maintained declaration set. Historical upstream links in the formal text
provide provenance; they do not replace the local wire rules or reader algorithms.

## Findings reconciled in this milestone

- Removed SDK-relative links that could not resolve in the standalone checkout.
- Distinguished the formal operation space from the reader's recognized subset.
- Documented memory operations 13 and 14 and the exact variable operand count;
  the previous placeholder rule disagreed with `zx01_memory_shape`.
- Added compatibility frame 44 (VARARGS), without inventing execution semantics
  or imposing a mode range that the reader does not check.
- Stated positional signature and packed-parameter restrictions, including the
  current i64 box-proof restriction rather than hiding it behind generic prose.
- Recorded the CLI's actual cursor/exit interface separately from the formal
  diagnostic categories. The scanner is not a runtime or a full semantic verifier.

The prose reconciliation was checked against local Ziran revision
`15f532d44a5124d058fa9882b832861462820d56` (read only), including the runtime
value-kind enum, compiler public-type records and shared wire headers. The seven
headers matched the SDK's consumed files byte for byte. This milestone changes
no SDK sources, public API identifiers or wire declarations.

## Remaining implementation gaps

Acceptance by zx01-check alone does **not** establish all requirements of image.md.
The scanner frames all tables but does not enforce every semantic requirement.
In particular these remain outside its verified scope:

- General non-memory instruction arity/type agreement and all immediate ranges.
- Text/bytes/signature deduplication; module identity and export-name uniqueness
  and spelling constraints beyond the import-specific checks.
- Dependency initialization order, cycles, reachability of emitted modules,
  allowed slot types, cross-module slot permissions and callable entry binding.
- Full location ordering, source-coordinate constraints, block/instruction and
  binding-value references inside location records.
- Runtime provider availability, permissions and behavior; effect analysis,
  exceptions, suspension, allocation/collection and execution results.
- Language-specific compatibility coercions, spread markers, builtin behavior
  and frontend data layout beyond the documented neutral wire contract.

For these cases the production verifier/runtime must enforce the formal rules.
The generated exact source allows auditing the boundary; a passing fixture does
not imply a predicate exists for every possible invalid image. Source-language
semantics remain compatibility-module work, not invented neutral ZX semantics.

## Repeatable evidence

Run the [standalone contract](integration.md#reproduce-and-verify). The full
conformance command reports per-family fixture counts and graph-oracle results.
`check-reader` checks generated content, local links, anchor targets, SVG title/
description/viewBox, all nine arithmetic words and library checker output.
`build/zx-reader.json` records hashes for all website reader inputs.

The arithmetic check is an encoding and modulo-arithmetic check, not runtime
execution evidence. SVG checks establish structural accessibility, not a visual
usability study with children. SDK integration, visual rendering, CI, deployment
and device installation are separate evidence and must be reported separately.
