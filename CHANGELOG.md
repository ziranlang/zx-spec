# Changelog

## [Unreleased]

- Read byte operand pairs and write short instructions directly. Write short block counts directly. Check ASCII in blocks and copy wide text directly on little-endian hosts. `FIBER_STACK` (292) reserves or inspects a linear stack.
- The four C99 conformance tools use `cc` by default and honor `CC` regardless of other compilers on PATH.
- The canonical form joins no block of a function with a `scope.exit` to its entry block, whose values outlive all others.
- The import `html.document` called with `true` gives the document only if the program shows a page.
- `LOCALE` without locale data still knows the time zones of the system and writes dates in digits.
- Leading mode `4` of `FUNCTION_WRAP` (185) gives a function its receiver and the function being constructed.
- Argument mode `1` of `FUNCTION_WRAP` (185) gives a fresh array of all arguments instead of a JavaScript arguments object.
- Global `isNaN` and `isFinite` (178, 179) now use `javascript/number-predicates`. Eight functions of JavaScript's `Object` (132, 137, 142, 146, 149, 151, 154, 155) are retired; `ziran/javascript` has them.
- Lines: an image may tell which source line its instructions came from, so that error traces name lines. Feature bit 5 marks images that have them.
- `ERROR_TEXT` (291) adds a function with which a program describes an error that nothing catches.
- Up to 4,000 calls can be active in one execution, instead of 512.
- `METHODS` (290) gives the methods that an image registered for a kind of value, and the functions that only the runner has for iterators and functions.
- `INSTANCE` makes a record an instance of a class, whose parent the Parents table names.
- The memory operations `tree-data` (18) and `tree` (19) turn a whole plain value into bytes and back. The memory operation `sha256` (21) hashes whole blocks, so a host can use the instructions of its processor. `roots` (22) finds the addresses that running functions hold, for programs that collect their own objects. `fiber`, `resume` and `yield` (23 to 25) switch fibers by number.
- `convert` mode 10 turns a float into an `i32` modulo 2³², with zero for NaN and infinities. It never throws.
- Parents: an image may name the function that makes the parent of a kind of value, such as arrays, when it is first needed. Feature bit 4 marks images that have them.
- `ARITH` (78) and `UNARY` (79) replace `BINARY` (13) and `UNARY` (14). They convert nothing: for other operands an image names a function.
- `LOCALE` (288) reads locale data; `INTL` (173) is retired.
- `MAP_GROUP_BY` (111) is retired.
- `REGEXP` (175) and `REGEXP_ESCAPE` (176) are retired.
- Add the typed operations `floor`, `ceil`, `trunc` and `sqrt` (66 to 69).
- `STATE_SET` (276) can make the object, with a parent and its state in one step.

### Specification and types

- New chapters describe execution, builtins, the host interface and canonical images. Compatibility rules are now self-contained.
- Excessive call depth throws `RangeError`. Missing arguments are undefined. An error in `finally` replaces a prior outcome.
- Out-of-bounds memory access traps. Failed growth returns zero. All 18 memory operations are documented.
- Module slots support `dyn` and four numeric types. They start at undefined or zero respectively.
- `BOXED_IS` handles big integers and symbols. Seven unused operations and three register types are reserved.
- `MAPPING`, `TEMPORAL`, `DATE` through `DATE_STRING`, Lua, Reflect and Proxy builtins are retired. `LOCAL_TIME` can return the zone.
- `TEXT_HASH` hashes text and `TABLE_CHANGES` reports writes to Map and Set.
- JavaScript now provides promise, disposal and iterator rules. `AWAITABLE_INFO`, `TASK_AWAITABLE` and `ITERATOR_OPEN` expose shared behavior.
- `METHOD_DEFINE` names value methods. `NUMERIC_ARRAY` reports array kind and length.
- `PATTERN_COMPILE` and `PATTERN_MATCH` support PCRE2 patterns, text groups, offsets and presence checks.
- `BIND` fixes a receiver and leading arguments while preserving construction.
- `BOXED_VALUE`, `KEY_DESCRIPTION` and `DIGITS` expose values, key descriptions and big integer digits.
- `AWAITABLE_*`, `JOB_ENQUEUE`, `TASK_FINISH` and `FIBER_*` support asynchronous work and stack switching.
- `STATE_SET` and `STATE_GET` keep module state private. `RESULT_TYPE` reports a closure's declared return type.
- `HANDLE_CALL` intercepts an error before functions exit. `FRAME_*`, `FUNCTION_*` and `CAPTURE` describe active code.
- Property, receiver and exotic operations support exact operands and module-defined behavior. `GC_*` controls collection.
- `ITEMS_*`, `UNITS_FIND`, `OWN_KEYS` and string primitives expose stored values and text units.
- Builtins 0–28 have symbolic IDs. Descriptors support promises, type variables, tuples, generic functions and overloads.

- Instructions, blocks and text are compact, and functions carry their length. All images need feature bits 0–2; rebuild older ones.
- Retired `GUARDED` selectors are rejected; only selector 17 remains.

- `tests/run.py` runs 63 programs with known results through any command-line runner.
- `tests/canonical.py` checks the canonical form, and `--same` compares the programs in two images.
- `make reader` fails when a chapter and a header disagree on a builtin, a memory operation or a descriptor tag.
- Comparisons with a production compiler need its path as an argument.
- The web reader has six tabs, a byte-by-byte view of real images, searchable operations and print editions on A4, A5 and booklets.
- It shows the source code of Hello World in every language beside the compiled images, and compares ZX01 with Dis, Uxn, WebAssembly, the JVM and Lua 5.4.
- A beginner guide explains a complete 128-byte library.
- The specification and its conformance suite moved out of Ziran with their Git history, into `src/`, `docs/` and `tests/`.
