# ZX01 completeness and evidence

This audit separates what this repository checks by itself from what only a
runner can show. The wire layout, the reader algorithms and the canonical form
are checked here. The behavior of a program is specified here and checked by
running the [shared programs](#what-a-compatible-runtime-must-demonstrate) in
each runner. No complete semantic verifier, finished language-policy extraction, format freeze
or portable host implementation is claimed. ZX01 is the only format covered.

## One authority for each fact

| Subject | Authoritative input | Reader-facing coverage | Verification |
| --- | --- | --- | --- |
| Container, table and record layouts | [image.md](image.md#encoding) | Field order, counts, units, padding, sentinel and revisions | Binary framing corpus and generated 32-word layout |
| Descriptor tags and offsets | [descriptors.h](../src/descriptors.h) and image.md | All 19 tags; flags, exact starts, earlier children, callable properties | Descriptor fixtures, revision 1 and 2 |
| Register types and supported opcodes | [wire.h](../src/wire.h) | Generated numeric index labels supported subset separately | Generation rejects missing opcode documentation |
| Operand semantics | [image.md](image.md#core-operations) | Core operations, terminators, 20 memory operations, numeric modes and effects | Selected typed predicates; not complete general typing |
| Running a program | [execution.md](execution.md) | Order, values, errors, traps, tasks, fibers and limits | Programs with known results, run in each runner |
| Builtin functions | [builtins.md](builtins.md) | Every ID in use, its operands and result; every retired ID | Generation compares IDs, names and counts with the header; selected programs |
| Host boundary | [host.md](host.md) | Entries, imports, binding and what a host may lack | Capability fixtures for declarations; behavior is up to each host's tests |
| Canonical form | [encoding.md](encoding.md) | One way to write each table and function body | `tests/canonical.py` |
| SSA availability and CFG | [ssa.h](../src/ssa.h) | Entry, edges, parameters, terminators and dominance | Graph oracle and complete-image SSA fixtures |
| Signatures and call frames | [signatures.h](../src/signatures.h) | Accepted parameters/results, conventions and initializers | Signature and direct-call/closure fixtures |
| Host declarations | [capabilities.h](../src/capabilities.h) | Exact provider/ABI, operation names, duplicate families | Capability fixtures; no provider calls |
| Compatibility IDs and frames | [intrinsics01.h](../src/intrinsics01.h) | All IDs including VARARGS; counts, roles and selector holes | Intrinsic fixtures and exact algorithm appendix |
| Builtin IDs | [builtin_ids.h](../src/builtin_ids.h) | Full exact declarations in generated reference | Shared header boundary; no renumbering |
| Rejecting an image | [image.md](image.md#verification-and-errors) | One reported problem, its place, and atomic rejection | CLI exit codes and cursor; helper diagnostic index |
| Real example bytes | [image.md](image.md#reference-vector) | First library and arithmetic block, step by step | Exact binary equality and C99 checker |
| Reader presentation | [guide.md](guide.md) and SVG sources | Prose equivalents, tables, glossary and navigation | Local links/anchors and SVG structure checks |

Generated reference.md embeds the exact seven header bodies and standalone
scanner, so every implemented predicate and API is available without an SDK or
external website. This is generated presentation of the same source, not another
hand-maintained declaration set.

## Remaining implementation gaps

Acceptance by zx01-check alone does **not** establish all requirements of image.md.
The scanner frames all tables but does not enforce every semantic requirement.
In particular these remain outside its verified scope:

- General non-memory instruction arity/type agreement and all immediate ranges.
- Module identity and export-name uniqueness and spelling constraints beyond the
  import-specific checks. Repeated text, byte and signature records, unused parts
  and table order are the subject of `tests/canonical.py`, not of the scanner.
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

## What a compatible runtime must demonstrate

An independent implementation needs one answer to three different questions.

| Question | Evidence to compare |
| --- | --- |
| Can I read this file? | Both readers agree on field boundaries, revision, supported operations, types and the exact end of the image. Report structural and semantic results separately. |
| Can I run it here? | Resolve each applicable interface, operation, ABI and signature against this host before initialization. A declaration alone grants no permission. |
| Will it behave the same? | Run the same saved bytes through each execution path. Compare values, initialization order, callbacks, exceptions, suspension and externally visible effects. |

The third question has a test. `tests/run_programs.py` builds small programs with
known results: numbers, memory, traps, errors, calls, builtins, promises and
fibers. `tests/run.py` runs all of them through any runner that can start an image
from the command line:

```sh
python3 tests/run.py --runner 'ziran-run {}'
```

Each program prints its results and names the part that failed. A runner that
lacks a feature skips the program by name and gives the reason, so a gap stays
visible.

These points need more than a shared program:

- Finish all checks before the first guest effect. A runtime may prepare a
  function on its first use, but the reader has accepted it before that.
- Reuse an earlier check only for the same bytes and the same rules. Resolve host
  bindings again on each launch.
- Compare the same typed operation from two source languages. A plain `i32`
  addition has one result in ZX01. Converting strings or calling a user-defined
  operator belongs to the language's own module.
- Look at the linked executable as well as the source when checking that no
  language policy is left in the runtime.

## Known differences between runners

The specification describes one behavior. Ziran's runners differ from it, or from
each other, in these points.

| Point | Where | What happens |
| --- | --- | --- |
| Error raised by an operation | C engine | The value is a string for most errors. The browser runner gives an object with `name` and `message` |
| `HANDLE_CALL`, `FIBER_…`, `FRAME_…`, `FUNCTION_INFO`, `FUNCTION_LINES`, `CAPTURE`, `GC_COUNT`, `GC_AUTOMATIC` | Browser runner without the C engine | An error says that the runner lacks them |
| Byte strings, `INVOKE_VALUES`, `VALUE_ID`, `IS_CLOSURE`, `PARAMETER_TYPE`, `USERDATA_STATE`, `IS_ACCESSOR` | Browser runner without the C engine | An error says `invalid builtin` |
| Access outside memory in compiled code | 32-bit hosts | Unchecked, as [Traps](execution.md#traps) allows |
| Active calls | C engine for the browser | 512 at most, because the stack of a page ends before 1,000 |
| Active calls | Browser runner without the C engine | As many as the stack of the page allows. The error is a `RangeError` with the browser's own message |
| Active calls | C engine built with Asyncify for the browser | JavaScript's own stack ends before 512 calls. The page reports it as its own error |
| Exit status after a stack switch | C engine built with Asyncify under Node.js | An uncaught error or a trap is reported, but Emscripten ends the process with status 0 |
| Access outside memory, and an error from `finally` | Ziran 0.11.0 and older | The access is unchecked, and the C engine drops the error |

Language policy is still in the runtime. It has to move to language modules
before the [neutrality rule](image.md#scope-and-compatibility) holds. The SDK's
`check:runtime-policy` keeps the list of what is left and fails when it grows.

## Repeatable evidence

Run the [standalone contract](integration.md#reproduce-and-verify). The full
conformance command reports per-family fixture counts and graph-oracle results.
`check-reader` checks generated content, local links, anchor targets, SVG title/
description/viewBox, the arithmetic block and library checker output.
`build/zx-reader.json` records hashes for all website reader inputs.

The arithmetic check is an encoding and modulo-arithmetic check, not runtime
execution evidence. `make check` verifies that every shared program is a valid
image; only a runner can show that its results are right. SVG checks establish structural accessibility, not a visual
usability study with children. SDK integration, visual rendering, CI, deployment
and device installation are separate evidence and must be reported separately.
