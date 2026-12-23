# Changelog

## [Unreleased]

- The canonical form joins no block of a function with a `scope.exit` to its entry block, whose values outlive all others.
- The import `html.document` called with `true` gives the document only if the program shows a page.
- `LOCALE` without locale data still knows the time zones of the system and writes dates in digits.
- Leading mode `4` of `FUNCTION_WRAP` (185) gives a function its receiver and the function being constructed.
- Argument mode `1` of `FUNCTION_WRAP` (185) gives a fresh array of all arguments instead of a JavaScript arguments object.
- Eight functions of JavaScript's `Object` (132, 137, 142, 146, 149, 151, 154, 155) are retired; `ziran/javascript` has them.
- Lines: an image may tell which source line its instructions came from, so that error traces name lines. Feature bit 5 marks images that have them.
- `ERROR_TEXT` (291) adds a function with which a program describes an error that nothing catches.
- Up to 4,000 calls can be active in one execution, instead of 512.
- `METHODS` (290) gives the methods that an image registered for a kind of value, and the functions that only the runner has for iterators and functions.
- `INSTANCE` makes a record an instance of a class, whose parent the Parents table names.
- The memory operations `tree-data` (18) and `tree` (19) turn a whole plain value into bytes and back.
- `convert` mode 10 turns a float into an `i32` modulo 2³², with zero for NaN and infinities. It never throws.
- Parents: an image may name the function that makes the parent of a kind of value, such as arrays, when it is first needed. Feature bit 4 marks images that have them.
- `ARITH` (78) and `UNARY` (79) replace `BINARY` (13) and `UNARY` (14). They convert nothing: for other operands an image names a function.
- `LOCALE` (288) reads locale data; `INTL` (173) is retired.
- `MAP_GROUP_BY` (111) is retired.
- `REGEXP` (175) and `REGEXP_ESCAPE` (176) are retired.
- Add the typed operations `floor`, `ceil`, `trunc` and `sqrt` (66 to 69).
- `STATE_SET` (276) can make the object, with a parent and its state in one step.
### The specification

- A call beyond the depth limit throws a `RangeError`.
- A parameter without an argument is undefined.
- `BOXED_IS` also answers for big integers and symbols; any other kind is an error.
- New chapters define how a program runs, every builtin function, the host interface and the canonical form of an image.
- An access outside linear memory traps: the program ends and no handler runs. Allocation returns zero when memory cannot grow.
- An error from a `finally` function replaces the outcome before it.
- A numeric module slot starts at zero and a `dyn` slot at undefined. Slots may be `dyn`, `i32`, `i64`, `f32` or `f64`.
- Seven operations and three register types that no reader ever accepted are now reserved numbers.
- The memory table lists all 18 operations, including `bytes`, `units` and `unit-data`.
- The compatibility operations are defined here instead of by links to old source code.

### Builtins and types

- `MAPPING` (197) is retired. `TEXT_HASH` (278) hashes text and `TABLE_CHANGES` (279) tells when a Map or Set was written.
- `TEMPORAL` (190) is retired.
- `DATE`, `DATE_PARSE`, `DATE_UTC` and `DATE_STRING` (94–97) are retired. `LOCAL_TIME` (25) can give one part, such as the zone.
- Twelve functions with JavaScript's promise and disposal rules are retired; `ziran/javascript` has them now. 62 and 63 are called `AWAITABLE_INFO` and `TASK_AWAITABLE`.
- `Iterator.from` and the question whether a value is one of the runner's iterators are retired from the runner too; `ITERATOR_OPEN` (134) opens any iterable.
- `METHOD_DEFINE` (287) names the methods of numbers, texts, arrays, numeric arrays, maps, sets and weak tables and their core operations; the runner knows no such names itself. `NUMERIC_ARRAY` operations 6 to 8 tell the kind and length of a numeric array.
- `PATTERN_COMPILE` and `PATTERN_MATCH` (284–285) compile and run PCRE2 patterns for every language.
- `PATTERN_MATCH` can give the texts of the groups, all matches at once as offsets or texts, or only whether there is a match.
- `BIND` (283) makes a function with a fixed receiver and leading arguments, which can also be constructed.
- `BOXED_VALUE`, `KEY_DESCRIPTION` and `DIGITS` (280–282) read the plain value inside an object, a unique key's description and a big integer's digits for every language.
- `AWAITABLE_*`, `JOB_ENQUEUE` and `TASK_FINISH` (270–275) give every language results that arrive later, without the rules of one language.
- Builtins 0–28 have names in `builtin_ids.h`. Their numbers did not change.
- `STATE_SET` and `STATE_GET` (276–277) keep a module's own state in an object, out of reach of property operations.
- `RESULT_TYPE` (269) gives the result type that a closure declares.
- `HANDLE_CALL` (268) runs a handler before the failing functions end.
- `FIBER_*` (263–267) run a function on its own stack and pass one value at each switch.
- `PROPERTY_*`, `CONSTRUCT` and others (248–258) work on objects with exact operands and no conversion.
- `EXOTIC_*` and `RECEIVER_FUNCTION` (259–262) make objects and functions whose behavior a module supplies.
- `GC_*` (245–247) collect, measure and pause the collector.
- `FRAME_*`, `FUNCTION_*` and `CAPTURE` (238–244) describe running code.
- `ITEMS_*`, `UNITS_FIND` and `OWN_KEYS` (232–237) work on arrays, strings and records as stored.
- `LENGTH_OF`, `UNIT_AT`, `UNITS`, `JOIN` and `UNIT_STRING` (227–231) read and build strings.
- The Lua, Reflect and Proxy builtins and slots 139–141 are retired. No other number changed.
- Type descriptors gained typed promises, type variables, tuples, generic functions and ordered overloads (tags 8–12).

### The format

- Instructions, blocks and text are compact, and functions carry their length. All images need feature bits 0–2; rebuild older ones.
- Retired `GUARDED` selectors are rejected; only selector 17 remains.

### Tools and tests

- `tests/run.py` runs 54 programs with known results through any command-line runner.
- `tests/canonical.py` checks the canonical form, and `--same` compares the programs in two images.
- `make reader` fails when a chapter and a header disagree on a builtin, a memory operation or a descriptor tag.
- Comparisons with a production compiler need its path as an argument.

### The reader

- The web reader has six tabs, a byte-by-byte view of real images, searchable operations and print editions on A4, A5 and booklets.
- It shows the source code of Hello World in every language beside the compiled images, and compares ZX01 with Dis, Uxn, WebAssembly, the JVM and Lua 5.4.
- A beginner guide explains a complete 128-byte library.

### Repository

- The specification and its conformance suite moved out of Ziran with their Git history, into `src/`, `docs/` and `tests/`.
