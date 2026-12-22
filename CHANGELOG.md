# Changelog

## [Unreleased]

- Add RESULT_TYPE (269): the result type a closure's function declares, or -1
  for any other value. The builtin table now has 270 slots.

- Add HANDLE_CALL (268): run a body function with a handler function that
  receives an exception before the failing frames unwind. The result is
  [true, value] or [false, handlerResult], and both operands must be
  functions. The builtin table now has 269 slots.

- Add neutral fiber builtins: FIBER_NEW (263), FIBER_RESUME
  (264), FIBER_YIELD (265), FIBER_STATE (266) and FIBER_CURRENT
  (267). A fiber runs a function on its own execution stack and
  trades one value with its resumer at each yield; a language packs several
  values in its own modules. FRAME_AT and FRAME_LOCAL read a suspended
  fiber's frames. The builtin table now has 268 slots.

- Retire the Reflect builtins 157 through 168 and 170 and the Proxy builtins
  171 and 172; readers reject them as unassigned. Add strict object
  operations PROPERTY_GET through IS_CONSTRUCTOR (248 through 258) for
  compatibility modules and frontend lowering: explicit receivers, keys,
  parents, new targets and dense argument lists, with no conversion. Add
  delegating objects, EXOTIC_NEW (259) and EXOTIC_STATE (260), whose
  object operations call a method table in the ZX_OPERATION order the
  header now fixes, RECEIVER_FUNCTION (261), a function that passes its
  call's receiver to a callback, and EXOTIC_REVOKE (262), which ends a
  delegating object's operations and revokes its host carrier. The builtin
  table now has 263 slots.

- Add neutral collector builtins: GC_COLLECT (245) runs a full
  collection, GC_COUNT (246) reports the collector's heap estimate in
  KiB and GC_AUTOMATIC (247) turns collection at allocation
  safepoints on or off, returning the previous setting. The builtin table
  now has 248 slots.

- Add neutral reflection builtins for running code: FRAME_AT (238) reads a
  frame's function, current line, kind and whether a host function runs on
  it; FUNCTION_INFO (239) a function's source, line range, kind, parameter
  and capture counts, name and module-entry flag; FUNCTION_LINES (240) its
  line markers; CAPTURE (241) and SET_CAPTURE (242) its captures by index;
  and FRAME_LOCAL (243) and SET_FRAME_LOCAL (244) a frame's named
  locals. Kinds separate host functions,
  compiled code without source positions and code with them, so modules
  decide which frames their language shows. The builtin table now has 245
  slots.

- Add ordered callable overload descriptor tag 12 with distinct earlier
  function or generic signature children. Preserve existing union semantics,
  ZX01 magic and revisions; reject empty, duplicate and non-callable lists.

- Remove the retired Lua table, metatable, pack and conversion builtin selectors.
  Preserve surviving wire IDs and reject the vacated slots during verification.

- Describe bound type variables, required ordered tuples and generic function
  signatures with public descriptor tags 9–11. Keep ZX01 magic and revisions.

- Add neutral item and unit builtins: ITEMS_APPEND (232), ITEMS_SPLICE
  (233), ITEMS_RANGE (234) and ITEMS_FIND (235) work on a dense array as
  stored; UNITS_FIND (236) finds a run of code units forward or back;
  OWN_KEYS (237) lists a plain record's own visible string keys, array-index
  keys ascending and then the others in insertion order. Starts and counts
  clamp like UNITS and other operands are errors.
  Add memory operations UNITS (16), which makes a string of 16-bit code
  units, and UNIT_DATA (17), which stores a string's code units, so modules
  run string algorithms in C. The builtin table now has 238 slots.

- Add neutral string storage builtins for every module: LENGTH_OF (227),
  UNIT_AT (228), UNITS (229), JOIN (230) and UNIT_STRING (231). They take
  strings, arrays or numeric views as stored, keep byte strings marked and
  convert nothing. Add memory operation BYTES (15), which makes a byte
  string of exactly the given bytes. The builtin table now has 232 slots.

- Test comparison links on a fresh page before reloading. This lets the
  browser finish loading the page icon and other assets on a direct visit.

- Preserve typed promise results in public descriptor tag 8. Validate its
  reference to an earlier descriptor with the shared C99 reader and retain
  scalar kind 11 for promises whose result is unspecified. Keep the current
  magic and revisions.

- Explore the minimal library, console Hello World and visual SDK Hello World
  with checked compiler bytes, complete decoded fields and accessible selection.
- Keep comparisons and measurement editions focused on the current format;
  remove public design proposals and improvement backlog sections.

- Refresh app and example storage tables from seven rebuilt feature-7 images,
  with exact input hashes in the production measurement record.

- Check the worked addition’s prefix, instruction and total sizes against
  the binary fragment and its complete annotated guide walk.

- Specify and validate compact block counts, byte-sized parameter types and
  canonical ASCII or UTF-16 text records. Require feature mask 7 in both
  descriptor revisions. Preserve exact text units and reject malformed,
  noncanonical or incorrectly padded records. Generate the 128-byte library
  and addition example from the shared C99 wire contract.

- Update the public byte explorer, links and diagrams for the 128-byte
  feature-7 library. Show the compact block prefix and return together, and
  mark production size tables as awaiting fresh measurements.

- Present the current ZX01 encoding and app measurements in the comparison
  and printable guide. Remove superseded layouts, shrinkage claims and
  prototype-reader timings from the public reader.

- Use compact ZX01 instructions and length-prefixed functions in both
  descriptor revisions. Require feature bit 0 and rebuild earlier images
  from source. Check the guide, binary examples and comparison against the
  shared C99 encoder.

- Compare value reuse, branches, calling conventions and validation across six
  machines. Explore per-app storage and gzip measurements. Print the data and
  design review independently of the machine comparisons. Give the data
  tables the same inset disclosure control as the reference chapters.

- Align collapsible headings, text and tables on narrow and wide screens.
  Compare the bytes for a complete integer addition and return. Explain the
  checks needed to demonstrate compatibility across runtimes.

- Split the reader into six keyboard-accessible tabs. Print a selected tab,
  a single comparison or the complete specification on A4, A5 or folded sheets.

- Compare the same addition across ZX01, Dis, Uxn, WebAssembly, the JVM and
  Lua 5.4 in the guide and printable editions. Group the library’s 34 words
  into a linked file map that works with touch and keyboard navigation.

- Trace the 132-byte library from its header to the return instruction in the
  byte explorer. Link guide diagrams to the corresponding offsets and reflow
  the field labels, diagrams and offset tables on phones and in print.

- Save the booklet cover, inside fronts and matching backs as separate PDFs
  from the print dialog. Keep the complete booklet available for duplex printing.

- Reject retired builtin slots 139–141 in both ZX01 revisions. Keep every
  other ID fixed and test both boundaries in the standalone checker.

- Explain how to read built-in C names and why numeric IDs must stay stable.

- Make optional production fixture comparisons use an explicit compiler path;
  resolve standalone source roots correctly when fixture files are linked by
  SDK consumers.

- Include the web presentation, interactive byte walkthrough, searchable
  reference and PDF/print controls in this repository. Generate A4/A5 PDFs,
  imposed A5 booklets and previews through the shared print module. Pin build
  dependencies and verify local assets and keyboard flows at phone widths.

- Flatten standalone headers, documentation and tests into src/, docs/ and
  tests/; preserve original provenance and C API identifiers. Add a readable
  generated table covering every word of the first library.

- Add an illustrated ZX01 beginner guide, complete annotated library bytes,
  generated supported-opcode/algorithm reference, glossary and local navigation.
- Publish a reproducible standalone reader input manifest and verification
  contract; audit completeness and reconcile memory/frame documentation with
  the existing C99 reader without changing wire bytes, headers or SDK APIs.

- Reject retired GUARDED selectors in both ZX01 revisions. Only selector 17 accepts the four-word frame.

- Extract the ZX01 specification and standalone conformance suite from Ziran with their Git history.
