# ZX portable image and instruction set

These rules define how to read and run a `.zx` file. Start with the
[illustrated guide](guide.md), look up an [opcode](reference.md#opcode-index)
or check [what the reader verifies](audit.md).

This chapter defines the file and its instructions. Four more complete it:

- [How a program runs](execution.md): order, errors, traps, tasks and limits.
- [Builtin functions](builtins.md): what each of them does.
- [Host interface](host.md): starting an image, imports and what a host provides.
- [Canonical images](encoding.md): the one way a writer should write a program.

## Scope and compatibility

This page and the four chapters above are the authoritative prose contract.
Generated indexes and examples derive from them and the shared C99 headers.

ZX has one evolving specification; no format releases have been published.
Current SDK commands and runtime readers accept only the ZX01 container defined
here, including its shared typed graph and instruction encoding. Rebuild older
applications from source; changing their magic or revision cannot convert them.

The [current reader reference](reference.md#opcode-index) marks the supported
subset of the operation space below. Recognition is not complete semantic
verification. A reader rejects unsupported instructions and required features
before execution. Target-specific native code and profiling state remain outside
the portable image. This specification covers ZX01 only: revision 1 omits public
descriptors; revision 2 includes them. Both use the same magic.

The runtime must contain zero source-language policy. Frontends lower syntax;
explicit compatibility modules own language conversions, object models,
indexing, exceptions and standard APIs. This includes JavaScript/TypeScript,
Lua, Python, Java, C and other frontends, across interpreter, headers,
instruction metadata, native/AOT helpers, backend dispatch, build inputs and
web execution. Shared numeric algorithms belong in the value-free C99 math
core; adapters own coercion and API coverage. Typed arithmetic, storage and
explicit calls are neutral mechanisms.

This requirement is **not yet satisfied**. The compatibility operations
documented below record existing observable behavior and outstanding extraction
debt; they do not freeze language policy into the neutral standard. See the
[standalone completeness audit](audit.md).
Conformance requires semantic review and saved-image/behavioral validation,
including the actual linked runtime. A baseline or a clean name search is
insufficient. No format or conformance freeze is claimed here.

<!-- zx-figure: pipeline -->

## Encoding

**Words and indexes.** Each word is an unsigned 32-bit integer, stored
little-endian. A `u64` stores the low word first. Indexes start at zero in
each table. Only fields marked `?` may use `0xffffffff` to mean `none`.

**Records and bytes.** A `vec(X)` starts with a count word followed by that
many consecutive X records. A `blob` starts with a byte count followed by
exactly those bytes. Add zero bytes only until the next four-byte boundary.
A block also ends with zero padding to a four-byte boundary. Instructions
within it are consecutive byte records. No other padding, optional tails,
host structs, pointer values or implicit alignment are allowed.

**Size limits.** The total size fits one word. Use checked arithmetic before
every allocation, offset calculation and multiplication. Before reserving
space, reject any count that cannot fit in the remaining bytes.

| Byte offset | Header field          | Value                                     |
| ----------- | --------------------- | ----------------------------------------- |
| 0           | Magic                 | ASCII `ZX01`, bytes `5a 58 30 31`         |
| 4           | Revision              | `1` without descriptors, `2` with them    |
| 8           | Total bytes           | Entire image including header and padding |
| 12          | Required feature bits | `7` for compact instructions, blocks and text, plus `16` when the image has parents and `32` when it has lines |

Both revisions require bits 0–2. Bit 4 says that the Parents table follows
Locations, and bit 5 that Lines come last; without its bit a table is absent, not empty. Reject every other bit.
A zero feature word belongs to a superseded encoding. Reject it and rebuild the
image from source.

The following records occur in this order. Each row except Entry
is a vector of the indicated record. Field names without a nested record are
one word. Forward table references are allowed and checked after decoding.

| Table      | Record fields in order                                                                                                                               |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Text       | A tagged count word `(units << 1) \| wide`, followed by the units and zero padding to a four-byte boundary. `wide = 0` stores one byte per ASCII unit (0–127). `wide = 1` stores exact UTF-16LE units and must contain at least one unit above 127. Empty text uses `wide = 0`. The unit count is at most 2³¹ − 1. No normalization, surrogate repair or terminator is implied. |
| Bytes      | `blob` for raw byte strings and resource payloads                                                                                                    |
| Signatures | `vec(type) parameters, type result, convention`                                                                                                      |
| Descriptors | Revision 2 only. A vector of public type records, with references measured in words from the first record. |
| Imports    | `text interface, text operation, text abiVersion, signature`                                                                                         |
| Modules    | `text identity, function initializer, vec(module) dependencies, vec(type) globals, vec(export) exports`                                              |
| Functions  | `byteLength, module owner, text name, signature, captureCount, vec(block) body`                                                                                  |
| Resources  | `text mime, bytes payload`                                                                                                                           |
| Entry      | `module root, global? program, global? view` with global indices relative to root                                                                    |
| Locations  | `function, block, instruction, text file, line, column, vec(binding) names`                                                                          |
| Parents    | Only with feature bit 4. `kind, function initializer, base kind or 0, vec(text name) names`, at least one, sorted by kind                                   |
| Lines      | Only with feature bit 5. `blob` with a [list of source lines](#source-lines) for each function, in the order of the functions                             |

<!-- zx-figure: layout -->

- A parent record names the function that makes the parent of one [kind of value](execution.md#parents). A kind has at most one record, and unknown kinds are rejected. The initializer is capture-free, convention 0, `(dyn) → dyn`. The base is a kind with a lower number that has a record of its own, or 0 for none. The names, which may be none, are in increasing order of their text index without repeats.
- An export is `text name, global slot, descriptor?`. Revision 1 requires `none` in the third word. Revision 2 stores a descriptor word offset or `none` for an untyped export. Editor declarations derive from those descriptors.
- An object descriptor has tag `2`, a text name or `none`, and a vector of fields. Each field contains a text name, the word offset of an earlier descriptor, and flags. Bit 0 marks an optional field and bit 1 marks a read-only field. Readers reject every other bit.

Public descriptor tags occupy the low 16 bits; the high 16 bits must be zero.
Offsets count words from the first descriptor tag, excluding the table count.
Every child reference must name the start of a completed earlier record, never
an interior word, itself, a later record or `none`. Export references may name
any record start in the completed table, or `none`.

| Tag | Words after tag |
| --- | --- |
| 0 scalar | kind, in the existing public value-kind range 0 through 19 |
| 1 array | child descriptor offset |
| 2 object | text name or `none`, field count, then `(text name, child offset, flags)` per field |
| 3 function | parameter count, child offset per parameter, result child offset, flags, optional mask if flag `0x10` is set, properties child offset if flag `0x20` is set, `parameter, kind, type` if flag `0x40` is set |
| 4 union | member count, child offset per member |
| 5 named | text name |
| 6 alias | text name, target child offset |
| 7 literal | kind (`1` number, `2` boolean, `3` string), text index of exact spelling |
| 8 promise | offset of the earlier descriptor for the resolved value |
| 9 parameter | text name of a bound type variable |
| 10 tuple | position count, child descriptor offset per position |
| 11 generic | parameter count (1–64), earlier tag-9 or tag-15 offset per parameter, earlier tag-3 body offset |
| 12 overload | nonzero signature count, earlier tag-3 or tag-11 offset per signature in selection order, at most 1024 |
| 13 declaration | text name, parameter count (1–64), earlier tag-9 or tag-15 offset per parameter, body offset |
| 14 application | text name of a generic declaration, argument count (0–64), child offset per argument |
| 15 variable | tag-9 offset, flags, constraint offset if flag `1` is set, default offset if flag `2` is set |
| 16 intersection | member count (at least 2), child offset per member |
| 17 public | nonzero count, offset per named type in ascending order |
| 18 note | child offset, kind, text or `none` |

A tag-12 descriptor preserves ordered callable overloads. Child offsets must be
distinct; each generic child binds its parameters independently. A union remains
a choice of values and must never be interpreted as an overload. Existing tags,
magic and revision are unchanged. Current readers accept existing descriptors;
older readers reject an unknown tag rather than guessing its meaning.

A generic descriptor binds its variables independently for each use of its
function body. A parameter reference inside that body denotes the corresponding
binding, including inside tuples, arrays, callbacks and records. Tuple positions
are required and ordered. These descriptors introduce no execution behavior.

A tag-13 descriptor declares a named type with parameters and a tag-14 descriptor
applies one, as `Box<T>` and `Box<number>` do in TypeScript. The declaration is
written once with its parameters open. It is not a type itself, so only tag 17
refers to it. An application gives its arguments by position and leaves the rest
to the defaults. It refers by name, so a declaration can apply itself without
being written out again. A name with no declaration in the table is a type of the
source language or its host, such as `Map` or `Element`; a reader that does not
know it treats the application as unknown dynamic. A tag-15 descriptor adds a
constraint, a default or both to a parameter. It appears only in the parameter
list of a tag-11 or tag-13 descriptor, where at least one flag is set.

A tag-16 descriptor is a value that has the type of every member.

A tag-18 descriptor adds to what is known of its child. Kind 0 is a readonly list;
its child has tag 1 or 10 and it has no text. Kind 2 marks a tuple position that may
be left out, and kind 3 a position that collects the rest into the list it notes.
Kinds 1 and 4 are reserved: the name of a tuple position in the text, and the
receiver's own type. Writers do not record them yet; the receiver's own type is
written as unknown dynamic. A reader that does not know a kind reads the child
alone, so later kinds do not make an image unreadable. A compiler that records an
imported type again, as for a library that exports it once more, may drop the notes
whose kind it does not know.

Note kinds are the only values a reader may skip. Any other tag, scalar kind, literal
kind, type-guard kind, image revision or flag bit that this page does not define,
including the high 16 bits of a tag word, is an error that says the image was made
by a newer version or is damaged, and the reader reads no further.

Tag 17 lists the named types a library exports that none of its exported values
lead to. It is the last record and nothing refers to it. Each offset names a tag-2
record with a name, a tag-6 record or a tag-13 record. An image keeps only the
records its own exports and this list lead to: the types of modules within it
are not public.

Readers refuse a type nested deeper than 1024 records and one that writes out more
than 1048576 records, where a named type inside another counts once. Without
these bounds a short table could describe a type too large to visit. For the same
reason they refuse more than:

- 4096 members in a union or an intersection, counting those of a union directly
  within a union, or of an intersection within an intersection, as its own;
- 4096 positions in a tuple or parameters in a function, and 16384 fields in a record;
- 128 nested records or 65536 written out in a tag-11 or tag-13 descriptor, which is
  read as a whole wherever it is used.

Names and literals are printed into other languages, so readers check them. The name
of a record, an alias, a declaration, an application or a tag-5 reference is one or
more identifiers joined by dots, and that of a parameter is one identifier. An
identifier consists of ASCII letters, digits, `_`, `$` and letters outside ASCII, and
does not start with a digit. Outside ASCII, readers refuse spaces, controls, general
punctuation and unpaired surrogates. A name has at most 1024 UTF-16 units. The
parameters of one descriptor have different names, compared by their text. The text of
a number literal is an optional minus sign, digits, and an optional fraction and
exponent. That of a boolean literal is `true` or `false`. The names of fields and
exports are free, so whoever prints them has to quote them.

A typed promise preserves its type argument in tag 8, including `unknown`,
unions, objects and nested promises. Its child must name a completed earlier
record, as every other child reference does. Scalar kind 11 remains an opaque
promise with an unspecified result. It does not replace a known type argument.
Writers, binary imports and generated declarations preserve this distinction.

Function flags permit only bits 0, 1, 4, 5 and 6. Bit 0 (`0x1`) marks the last
parameter as a rest parameter: it collects every further argument, and its record
must have tag 1 (array) of the type each of them has, or tag 9 for a type
variable that stands for all of them. It requires at least one
parameter and excludes bit 1, which accepts arguments of any count and type. It
adds no word. `...values: number[]` in TypeScript, `*values: float` in Python and
an equal parameter in any other language give the same record. The optional mask uses bit `i` for
parameter `i`; bits beyond the parameter count must be zero. The mask remains
one word for arities of 32 or greater; no extra mask words are implied.
Bit 5 (`0x20`) preserves properties of a callable value alongside its parameter
and result types. It appends exactly one descriptor offset after the optional
mask, or immediately after flags when bit 4 is clear. That offset must name a
completed earlier record with tag 2 (object), whose fields describe the callable's
properties. An alias to an object, a named type, an interior word, the function
itself, a later record or `none` is invalid. Both trailing words occur when both
flags are set, in mask-then-properties order. With bit 5 clear, the function
record has exactly its previous encoding. This metadata introduces no runtime
operation, property lookup rule or source-language behavior.

Bit 6 (`0x40`) records what a call proves about one argument. After the other
trailing words come the parameter index, a kind and a type. Kind 0 proves the
type when the result is true, as `value is T` does. Kind 1 proves it when the
call returns, as `asserts value is T` does; its type may be `none`, which proves
that the argument is truthy.

A value that makes instances is an object with a member named `new`, whose type
is a function, a generic function or an overload. The remaining members are its
own properties, such as the static ones of a class. When the value can also be
called, `new` is among the properties bit 5 names. A property that only happens
to be called `new` has a union of one member instead.
Descriptor text references use the text pool, excluding the bytes pool.

Descriptor scalar kinds are a separate number space from instruction register
types: `0 void, 1 number, 2 boolean, 3 string, 4 array, 5 object, 6 function,
7 null, 8 cell, 9 userdata, 10 table, 11 promise, 12 bytes, 13 unknown dynamic
boundary, 14 undefined, 15 top, 16 bigint, 17 never, 18 non-primitive,
19 symbol`. For example descriptor scalar 4 means array,
whereas register type 4 means i32. Kinds 12–19 are public descriptor extensions.
This mapping follows the runtime value-kind enum and wire.h extensions; it does
not allow these kinds in a signature unless the register-type rules allow them.
Function flag bit 1 (`2`) denotes packed arguments in current type metadata.
Neither it nor bit 0 substitutes for the signature convention.

- A binding is `text name, value`. Names at a location describe the visible bindings until the next location in that block. Lines and columns start at one, columns count UTF-16 units. Locations sort by unique `(function, block, instruction)`. Keep binding data when required by reflection or the debug library. Files use reproducible module-relative names.
- Store equal text, bytes and signatures once, as [canonical images](encoding.md#the-tables) require. Preserve UTF-16 units exactly. Identity, import and export names are nonempty and contain no NUL. Require unique module identities, export names within a module and import triples. String equality uses exact code units. Do not normalize names at load time.
- A module identity names the module for linking. Dependencies use module indices. A linker that combines images keeps one module per identity. The entry source uses its path relative to the entry folder without the final extension. The stem preserves the spelling and case of the entry filename. Other sources keep their extensions so siblings such as `bars.ts` and `bars.c` remain distinct. Package sources use `package://` with the package name and path, such as `package://ziran/lua/base.c`. An identity never records a host path or the SDK location.
- Modules are in initialization order. Link dependency components before their importers. Within a cycle use source dependency order in depth-first postorder, starting at root, visiting a module once. Emit only reachable modules. Allocate all slots before initialization. A `dyn` slot starts as undefined and a numeric slot as zero, so a read never finds an empty slot. The root may be a library with neither entry. A present entry references a callable export. [Starting an image](host.md#starting-an-image) defines both entries.
- Convention `0` is exact positional parameters, convention `1` receives a single `dyn` argument pack and returns `dyn`. Convention `2` takes the same pack for single-result variadic callbacks. Convention `3` takes positional parameters and produces a promise for the async body. The pack holds the actual count and values, including zero arguments. Frontends implement missing parameters, extra arguments, Lua result expansion and default arguments explicitly. Initializers are capture-free, convention 0, `() → void`. They publish exports through slots. Lua chunk results bind the default export. The linker inserts entry adapters when signatures differ. A provider must match interface, operation, ABI version and signature exactly.
- A module may read another module's declared exported slots. Only the owner writes its slots. Exports with a callable signature hold a `fn` checked against that signature when bound. Typed direct links require matching parameter, result and convention records. Bindings that can be replaced must remain observable.

<!-- zx-figure: records -->

## Types, storage and control flow

| ID         | Type                  | Meaning                                                                                  |
| ---------- | --------------------- | ---------------------------------------------------------------------------------------- |
| 0          | `void`                | No result, forbidden for values and storage                                              |
| 1          | `bool`                | Exactly false or true                                                                    |
| 2, 3       | reserved              | Narrow integers exist only in linear memory. A load extends them to `i32`                |
| 4, 5       | `i32, i64`            | Bit vectors, signed interpretation selected by operation                                 |
| 6, 7       | `f32, f64`            | IEEE binary32 and binary64                                                               |
| 8          | `dyn`                 | Dynamic ZX value, including nil or undefined, null and result packs                      |
| 9, 10      | `text, bytes`         | Immutable UTF-16 units and byte strings respectively                                     |
| 11         | `fn`                  | Checked function identity and captured cells                                             |
| 12         | `cell`                | Shared mutable location containing `dyn`                                                 |
| 13         | reserved              | Formerly `ptr`. A C address is an `i32` byte offset into linear memory                   |
| 14         | reserved              | A host object is a `dyn` value                                                           |
| 15, 16, 17 | `array, object, null` | Checked positional parameter types. Object accepts userdata under the shared runtime ABI |

Each function starts with a `byteLength` word. It counts exactly the bytes
from the owner word through the last block’s padding. It excludes the length
word itself. Require at least 24 bytes, a multiple of four and no more than
the remaining input. Read only within this boundary and finish exactly at it.
The shortest complete function record occupies 28 bytes including its length.

A block starts with a canonical unsigned LEB128 parameter count, one byte per
parameter type, and a canonical unsigned LEB128 instruction count. Both counts
are bounded to u32: at most five bytes, with only four low bits allowed in the
fifth byte. Reject overlong forms. Zero is encoded as `00`. Type IDs retain
their existing meanings; unsupported IDs and `void` parameters are rejected.
Read that many compact instructions. Consume zero to three zero bytes to
reach the next four-byte boundary. Reject missing or nonzero padding. The
smallest block occupies four bytes. The first block
is the only entry, has no incoming edges and its parameters match the function
signature. Every block is reachable, contains at least one instruction and
ends in exactly one terminator. An edge is `block target, vec(value) arguments`.
Arguments are assigned simultaneously and match target parameter types exactly.
Within each function number definitions from zero in serialized block order,
first each block's parameters, then its non-void results in instruction order.
A use must be dominated by its definition, strictly earlier within a block.
Between blocks, every path from entry to use must pass through the defining
block. The defining block may be serialized after a block that uses it.
An edge uses its source block's values. Loop-carried values are parameters.

**Instruction header.** Read a little-endian 16-bit integer. The first byte
holds the lowest eight bits. The result ID is implicit.

| Bits | Meaning |
| --- | --- |
| 0–6 | Opcode |
| 7–11 | Result type, zero for void |
| 12–13 | Width code. `0`, `1`, `2` select one, two, four bytes. Reject `3`. |
| 14–15 | Operand count for `0`, `1`, `2`. Code `3` introduces a longer count. |

**Count.** For code `3`, read the actual count immediately after the header
as an unsigned LEB128 integer. Each byte contributes seven bits, lowest group
first. Bit 7 means another group follows. Require a count of at least three,
the shortest representation and at most five bytes. The fifth byte may be
at most `0f`. Reject a missing final group or any redundant high zero group.
Nested vectors, including branch arguments, retain their own counts as operands.

### Source lines

The Lines table tells which line of its source an instruction came from. Runners
name lines in error traces with it. It never changes what a program does: an image
without its Lines and without bit 5 is the same program.

The table holds one list for each function and nothing else but the padding of the
blob. A list starts with its size in bytes as an unsigned LEB128 integer. Size zero
says that the image knows no lines of this function; at least one list must be
longer. Next comes the line at which the function begins, as its difference from
that of the nearest earlier function with a list, or from zero. The rest are steps:

| Step | Meaning |
| --- | --- |
| One byte whose low four bits are 0–14 | They tell how many instructions to skip. The high four bits less 3 are the change of the line, from −3 to 12 |
| Byte `0f`, then two unsigned LEB128 integers | How many instructions to skip, and the change of the line, for whatever does not fit one byte |

A step gives the line of the instruction it stops at and of all after it, up to the
next step. Instructions are counted through all blocks in the order of the file,
and skipping starts behind the instruction of the step before. A difference `d` is
written as `2d`, or as `−2d − 1` when it is negative.

A reader rejects a list that ends inside a step or goes on behind its last one, a
step that stops behind the last instruction of the function or at a `debug.info`,
a line below 1 or above 4,194,303, a long step that fits one byte, and a step after
the first that changes nothing.

**Inputs.** For operations 12 through 26 only, both operands represent SSA
values by distance. Let `next` count all parameters and non-void results so
far in this function, including the current block’s parameters and excluding
this instruction’s result. Write `(next − 1 − id) modulo 2³²`. Subtract the
stored distance from `next − 1` the same way to recover the ID. This also
works when the defining block comes later in the file. Restore both IDs
before checking types and dominance. All other instructions store the
logical 32-bit operand patterns unchanged, including immediates and IDs.

**Width.** Use the smallest common width that holds every stored unsigned
pattern. Use one byte for an empty list. Two bytes require at least one
pattern of 256 or more, four require one of 65,536 or more. Each field is
little-endian. Check that the count fits the remaining function bytes divided
by the width before allocating or reading. A reader must reject a wider
encoding, an unknown operation or type, and an incorrect arity or signature.
There is no padding between instructions. For example, `text.const` with
pool index 7 and result type 9 is `82 44 07`.

<!-- zx-figure: instructions -->

The table below lists the contents of the operand vector. Lowercase
`x y z p c v` denote SSA IDs. Other fields are immediates designated by name.
`values…` consumes the rest of the vector, with no second count. `edge` includes
its internal count. Require exact length and type for every instruction. `T`
means the indicated type must agree at all uses in that row. `I` is an integer,
`F` is a float, `N` is either. Number ranges list opcodes in order. An instruction
with result `void` defines no value. All unlisted opcode numbers are reserved. A reader rejects a reserved number.

### Core operations

| Decimal | Operation                       | Operands                     | Result and constraints                                                                                                                                                                                              |
| ------- | ------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1       | `const`                         | `bits`                       | `bool` or `N`, one word through 32 bits with unused high bits zero, two for 64 bits. Floats use their bit representation                                                                                            |
| 2       | `text.const`                    | `index`                      | `text` from its pool                                                                                                                                                                                                |
| 3       | reserved                        |                              | Retired byte-string constant                                                                                                                                                                                        |
| 4, 5    | `undefined, null`               | empty                        | `dyn` for the corresponding sentinel                                                                                                                                                                                |
| 6, 7    | `box, unbox`                    | `x`                          | `T → dyn` or `dyn → T`, excluding `dyn, void, cell`. Exact tag check, failed unbox throws, no implicit numeric conversion                                                                                           |
| 8       | reserved                        |                              | Never used. `VALUE_TYPE` and `unbox` test a dynamic value |
| 9       | `convert`                       | `mode x`                     | `N → N`, modes below                                                                                                                                                                                                |
| 10      | `bits`                          | `x`                          | Equal-width numeric bit reinterpretation                                                                                                                                                                            |
| 11      | `select`                        | `c x y`                      | `bool, T, T → T`, both operands already evaluated                                                                                                                                                                   |
| 12–14   | `add, sub, mul`                 | `x y`                        | `N, N → N`                                                                                                                                                                                                          |
| 15–18   | `sdiv, udiv, srem, urem`        | `x y`                        | `I, I → I`                                                                                                                                                                                                          |
| 19, 20  | `fdiv, frem`                    | `x y`                        | `F, F → F`                                                                                                                                                                                                          |
| 21–26   | `and, or, xor, shl, lshr, ashr` | `x y`                        | `I, I → I`                                                                                                                                                                                                          |
| 27      | `compare`                       | `predicate x y`              | Matching numeric operands → `bool`. Booleans, functions and cells permit only equality and inequality                                                                                            |
| 28      | `neg`                           | `x`                          | `N → N`                                                                                                                                                                                                             |
| 29      | `not`                           | `x`                          | `bool → bool`                                                                                                                                                                                                       |
| 30      | `global.get`                    | `module slot`                | Declared slot type                                                                                                                                                                                                  |
| 31      | `global.set`                    | `module slot x`              | `void`, x matches slot                                                                                                                                                                                              |
| 32–34   | `cell.new, cell.get, cell.set`  | `x` or `c` or `c x`          | `dyn → cell`, `cell → dyn`, `cell, dyn → void`                                                                                                                                                                      |
| 35      | `capture`                       | `ordinal`                    | `cell`, ordinal below captureCount                                                                                                                                                                                  |
| 36      | `closure`                       | `function values…`           | `fn`, exactly the declared number of cells in capture order                                                                                                                                                         |
| 37      | `call`                          | `function values…`           | Declared result and parameters, capture-free target                                                                                                                                                                 |
| 38, 39  | reserved                        |                              | Never used. The `CALL` compatibility operation calls a function value, and `host.bind` turns an import into one |
| 40      | `resource`                      | `resourceIndex`              | `bytes` with the associated immutable MIME metadata                                                                                                                                                                 |
| 41      | `intrinsic`                     | `operation operands…`        | Closed semantic operation table below                                                                                                                                                                               |
| 42–46   | reserved                        |                              | Retired block-handle pointer operations                                                                                                                                                                             |
| 47, 48  | `load, store`                   | `kind x` or `kind x y`       | `i32 → T` or `i32, T → void` at byte address x. Kinds are listed under linear memory                                                                                                                                |
| 49–51   | reserved                        |                              | Retired block-handle pointer operations                                                                                                                                                                             |
| 52      | `host.bind`                     | `import`                     | `fn` bound to exactly the declared host operation                                                                                                                                                                   |
| 53      | reserved                        |                              | Never used. A dynamic call makes the pack |
| 54      | `argument.get`                  | `x ordinal`                  | `dyn` pack → `dyn`, zero-based, absent yields undefined                                                                                                                                                             |
| 55      | `argument.rest`                 | `x ordinal`                  | `dyn` pack → `dyn` pack from ordinal through end, possibly empty                                                                                                                                                    |
| 56      | `cell.renew`                    | `c x`                        | Rebind a local cell to fresh storage initialized to `dyn` x. Closures keep their previous storage. Captures cannot be rebound                                                                                       |
| 57–59   | reserved                        |                              | Retired block-handle pointer operations                                                                                                                                                                             |
| 60      | reserved                        |                              | Never used. A dynamic call checks the arguments |
| 61      | `line`                          | `line`                       | Record a source line for diagnostics                                                                                                                                                                                |
| 62      | `debug.info`                    | `first last names…`          | First instruction in a body that carries debugger metadata. Source line range and text ids for named captures, excluding the environment                                                                            |
| 63      | `debug.scope`                   | `line position (name cell)…` | Report the current line and source instruction position to the debug hook. Pairs bind text names to mutable local cells. Line zero denotes call entry                                                               |
| 64      | `env.cell`                      | none                         | `cell` for the initializer's implicit environment. At most once in an initializer entry block. It aliases the implicit environment on the initializer closure and leaves the public `() → void` signature unchanged |
| 65      | `memory`                        | `operation operands…`       | Linear memory operation from the rules below. Exactly the operation's required operands follow; no unused operands                                                                                                                                              |
| 66–69   | `floor, ceil, trunc, sqrt`      | `x`                         | `F → F`, exact or rounded once                                                                                                                                                                                                                                  |

### Terminators

| Decimal | Operation     | Operands              | Behavior                                                                                                                                              |
| ------- | ------------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 80      | `jump`        | `edge`                | Transfer to target                                                                                                                                    |
| 81      | `branch`      | `c edge edge`         | `bool`, true edge first                                                                                                                               |
| 82      | `return`      | empty or `x`          | Match function result exactly                                                                                                                         |
| 83      | `throw`       | `x`                   | Raise `dyn`, unwind to nearest active handler                                                                                                         |
| 84      | reserved      |                       | Never used |
| 85      | reserved      |                       | Never used. A path that cannot happen ends in `throw` |
| 86      | reserved      |                       | Retired dynamic tail call                                                                                                                             |
| 87      | `scope.exit`  | `edge`                | End lifetimes of block temporaries and jump. Preserve entry values, live dominating values and live cells. The entry block cannot use this terminator |

Terminators have type `void`. Protected evaluation uses the `TRY` intrinsic
with closures. Propagate exceptions through direct and dynamic calls and
across host callbacks. A suspended instruction resumes with its value or the
original error. Neither path repeats any already completed effect.

### Numeric and memory rules

- Integer add, subtract, multiply, negate and left shift wrap modulo the width. Shift counts use their low `log2(width)` bits. Arithmetic right shift sign-extends. Signed division truncates toward zero, with remainder `x − quotient × y`. A zero divisor throws. Minimum signed value divided by minus one yields that minimum with zero remainder. Frontends emit stronger language checks before these operations where needed.
- Float operations round once to their indicated width, nearest with ties to even, retaining subnormals and signed zeros. `frem` uses a truncated quotient as in `fmod`. `floor`, `ceil` and `trunc` keep the sign of a zero result, as in `ceil(-0.5) = -0`; `sqrt` is correctly rounded. Preserve IEEE infinities and NaNs. No implicit reassociation, contraction or flush to zero. Arithmetic NaNs use canonical quiet patterns `0x7fc00000` and `0x7ff8000000000000`. Constants, bitcasts, negating the sign bit, loads and stores preserve the remaining bits.
- Compare predicates `0..1` are equal and unequal. `2..5` are signed less, less-or-equal, greater, greater-or-equal. `6..9` are their unsigned counterparts. `10..13` are the ordered float counterparts. With NaN only unequal is true. Compare references by identity. C addresses compare as unsigned `i32`.
- Conversion modes `0..8` are truncate integer, sign-extend, zero-extend, signed integer to float, unsigned integer to float, float to signed integer, float to unsigned integer, float widen and float narrow. Require the indicated direction and widths. Float-to-integer truncates toward zero, throwing on a non-finite value or one that is out of range after truncation. Mode `9` is reserved. Mode `10` converts a float to `i32` modulo 2³²: it truncates toward zero, keeps the low 32 bits of the exact integer as a two's complement value, gives zero for NaN and both infinities, and never throws. A frontend implementing other modulo conversions must lower the extra semantics explicitly.
- Memory is one linear byte array per runtime, little-endian, with unaligned loads and stores, as in Wasm. An address is an unsigned `i32` byte offset. The first 16 bytes are reserved, so address zero is the C null pointer. An access that touches a byte outside the current size [traps](execution.md#traps), again as in Wasm. An access inside it is not checked further; a frontend that wants object bounds, lifetime or alias checks emits them explicitly. Memory grows on allocation, by whole 65,536-byte pages, and never moves an address. Zero-length bulk operations touch no memory and are valid at any address. The portable C data model uses 32-bit int, size_t and ptrdiff_t, and 64-bit long and long long. C pointers are 32-bit offsets stored in eight-byte slots. Frontend struct layout and language library semantics are outside the wire format; they must not be inferred from a host ABI.
- Load kinds `0..9` are u8, s8, u16, s16, i32, i64, f32, f64, pointer and dyn. Narrow integers extend to `i32`. A pointer load reads the low four bytes of an eight-byte pointer slot. Store kinds `0..7` are i8, i16, i32, i64, f32, f64, pointer and dyn. A pointer store writes the address and four zero bytes.
- A `dyn` value stored in memory occupies four bytes holding a marker derived from its address, and the value itself lives in a side table keyed by that address. A later byte write over the marker makes the entry stale. The collector drops stale entries and traces the rest. `copy` moves live entries with their bytes. A `dyn` load of memory without a live entry yields the Number zero.
- The 26 memory operations are listed below. An address, a size and a count are unsigned `i32` values. `alloc`, `resize`, `zeroed` and `utf8` return zero when memory cannot grow far enough.
- For a live block returned by `alloc`, `zeroed` or `resize` at address `p`, an `i32` load at `p − 4` reads the requested byte length, including zero. For `zeroed` the length is the product of the count and element size. A successful `resize` updates the length even when the address stays the same. A failed `resize` leaves the original block and length intact. The allocator owns this word and may reuse it after `free`.
- A module slot is `dyn`, `i32`, `i64`, `f32` or `f64`. A `dyn` slot starts as undefined and the others at zero. Only the owning module reads or writes a numeric slot; other modules reach it through a function.

| ID | Operation | Operands | Result |
| ---: | --- | --- | --- |
| 0 | alloc | size | `i32` address of a new block |
| 1 | free | address | none. Address zero does nothing |
| 2 | resize | address, size | `i32` address of the block with its new size, as C's `realloc` |
| 3 | copy | to, from, bytes | none. The ranges may overlap |
| 4 | fill | address, byte, bytes | none |
| 5 | compare | left, right, bytes | `i32` −1, 0 or 1 by the first unsigned byte that differs |
| 6 | zeroed | count, size | `i32` address of a new block filled with zeros |
| 7 | text | address | `dyn` text from UTF-8 up to a NUL |
| 8 | enter | bytes | `i32` address of a new frame on the shadow stack |
| 9 | leave | bytes | none. Ends that frame |
| 10 | length | address | `i32` number of bytes before a NUL |
| 11 | data | address, `dyn` byte string | none. Copies the string's bytes there |
| 12 | utf8 | `dyn` value | `i32` address of a new block with its text as UTF-8 and a NUL |
| 13 | text-bytes | address, bytes | `dyn` text from exactly that many bytes of UTF-8 |
| 14 | array | address, count | `dyn` array of that many stored `dyn` values |
| 15 | bytes | address, bytes | `dyn` byte string of exactly those bytes |
| 16 | units | address, count | `dyn` string of that many 16-bit units |
| 17 | unit-data | address, `dyn` string, capacity | `i32` number of units in the string. Stores at most the capacity of them as 16-bit units |
| 18 | tree-data | address, `dyn` value, capacity | `i32` size of the value's [tree](value-tree.md) in bytes, or −1 if it is not plain. Stores it if it is at most the capacity |
| 19 | tree | address, bytes | `dyn` value of exactly those [tree](value-tree.md) bytes |
| 20 | trim | unsigned top padding in bytes | `i32` 1 if the host released free pages, otherwise 0. Retain the requested prefix of the top free block. Live allocations and addresses are unchanged |
| 21 | sha256 | state, blocks, count | none. Runs the SHA-256 compression function of FIPS 180-4 over that many 64-byte blocks. The state is eight `i32` words, *a* to *h* |
| 22 | roots | bounds, to, capacity | `i32` number of words, or −1. See [Live words](#live-words) |
| 23 | fiber | zero | `i32` number of the running fiber, or 0. See [Fibers by number](#fibers-by-number) |
| 24 | resume | fiber number | `i32` 1 if the fiber waits again, 0 if it ended |
| 25 | yield | zero | none. Suspends the running fiber |

### Live words

A program can collect objects that it keeps in linear memory. `roots` tells it which of them its running functions use. *bounds* is the address of two `i32` words, the first address of a range and the one after its last. The operation finds the words in this range that the program holds outside of its allocated blocks: in values of functions that have not returned, in their frames on the shadow stack, in functions of suspended fibers and in module slots. It stores as many as *capacity* allows at *to*, in no order and possibly more than once, and returns how many it found. A program with too little capacity asks again.

A host may add numbers that only look like such an address, but never leaves out a value that the program still uses. A value can be the address of a place just outside of an object, when an optimizer kept that instead. Values inside texts, records and other `dyn` objects are not looked at. A host that cannot find the words returns −1, and the program then keeps its objects.

### Fiber stacks

Builtin 292 `FIBER_STACK(undefined, 0)` returns the running linear stack's
`[lowest usable address, usable bytes, reserved bytes below the limit]`.
`FIBER_STACK(newFiber, bytes)` reserves a new fiber's stack once before first
resume and returns the same triple. The positive unsigned 32-bit size rounds
up to 16 bytes. Allocation failure returns three zeros. Other arguments trap.

### Fibers by number

A program that keeps its own threads in linear memory switches fibers without `dyn` values. `fiber` gives the running fiber a number, which stays valid until the fiber ends and can then name another one. `resume` and `yield` do what the builtins `FIBER_RESUME` and `FIBER_YIELD` do, with undefined for the value that crosses. An error that ends the fiber goes on in the resumer. `resume` with a number that names no suspended fiber, and `yield` outside of a fiber, are errors. The number keeps nothing alive, so the program holds the fiber itself for as long as it uses the number.

A host that cannot do this returns 0 from `fiber`, and the program then uses the builtins. It also returns 0 when no fiber runs.

`resume` and `yield` run other code. An optimizer treats them like dynamic calls.

### Effects and code motion

Instruction order within the selected path defines observable order. The
verifier derives the following conservative effects. Optimizers may remove an
effect only with a proof valid on every incoming path. Apply the union for
instructions that belong to several rows.

| Operations                                                                         | Minimum treatment                                                                                                                                  |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Constants, bitcasts, comparisons, pure arithmetic and selection         | No externally observable effect. Keep dependencies on operands                                                                                     |
| Checked unboxing, conversions, integer division and remainder | May throw. Prove safety before speculation                                                                                                         |
| Globals, cells, captures and memory                                                | Track reads and writes by alias set. Loads and stores may trap, and a trap ends the program. A load whose result is not used may be removed                                |
| Closures, boxing, packs, allocation, resize and deallocation                       | Track identity, lifetime, allocation failure, collection and live roots. Unboxed materialization may be deferred only with a reconstruction recipe |
| Known calls                                                                        | Compute transitive effects to a fixed point over recursive components. Start conservatively. Never infer purity from a signature                   |
| Dynamic calls, host operations and semantic intrinsics                            | Assume reads, writes, allocation, throw, reentry and suspension until safely narrowed by a verified definition                                     |
| Terminators                                                                        | Preserve control, exception and return dependencies                                                |

## Current compatibility operations and extraction debt

The first operand of opcode 41 selects a compatibility operation. This separate
number space records established language behavior that still requires
extraction into frontend lowering and compatibility modules. The tables below
define what the operations do today, not completed neutral-runtime conformance.
Do not relabel these operations or add hidden dispatch in place of extracting
their policy. The verifier rejects arbitrary symbol lookups and calls outside
the declared interfaces.

### Typed compatibility intrinsics

Each `v` is a `dyn` SSA input. `v…` denotes zero or more of them. `s` is a text
index and `f` a function index. Results are `dyn` unless an exact result type is permitted below; `SET`
is `void`. Evaluate inputs in source order before the operation. Reject unknown
IDs, selectors and malformed lists.

| ID     | Operation                     | Operands after ID                                                          |
| ------ | ----------------------------- | -------------------------------------------------------------------------- |
| 17     | `CALL`                        | `v v…` for callee and arguments                                            |
| 20, 21 | `ARRAY, OBJECT`               | `v…` or repeated `s v` pairs                                               |
| 22, 23 | `GET, SET`                    | `v v` or `v v v` for object, key and optional stored value                 |
| 24     | `BUILTIN`                     | `builtinID` for a defined portable runtime primitive                       |
| 44     | `VARARGS`                    | `mode` immediate; legacy compatibility frame, result `dyn`                 |
| 25     | `METHOD`                      | `v s v…`                                                                   |
| 66, 67 | `TRY, AWAIT`                  | `v v v` for body, catch and finally, or `v` for awaited value              |
| 70, 71 | `SPREAD_ARRAY, SPREAD_OBJECT` | Repeated `v v` or `v v v` groups using the base spread markers             |
| 72, 73 | `CALL_SPREAD, METHOD_SPREAD`  | `v` or `v s` followed by repeated `v v` groups                             |
| 74     | `GUARDED`                     | `selector callee arg…` where the callee and each argument are `dyn` values |
| 78     | `ARITH`                       | `selector left right` or `selector left right f v…`                        |
| 79     | `UNARY`                       | `selector v` or `selector v f v…`                                          |

| Operation | What it does |
| --- | --- |
| `CALL` | Calls the function without a receiver. A parameter without an argument is undefined, in every dynamic call. A value that is not a function is an error |
| `ARRAY` | A new array of the values |
| `OBJECT` | A new record with the keys in that order. A repeated key keeps its place and takes the later value |
| `GET`, `SET` | Reads or stores `object[key]` as ECMA-262 defines it in strict mode, including getters, setters and parent objects |
| `METHOD` | Reads the named property and calls it with the first value as the receiver |
| `VARARGS` | An array of the arguments from ordinal `mode` on, in a function with convention 1 or 2 |
| `TRY` | [Calls the body](execution.md#errors) and handles its error |
| `AWAIT` | [Waits for a promise](execution.md#promises-and-tasks) |
| `SPREAD_ARRAY` | A new array from pairs of a value and a marker. A false marker adds the value, a true one adds everything that iterating the value gives, and undefined leaves a hole |
| `SPREAD_OBJECT` | A new record from groups of a marker, a key and a value. With a true marker the second value is an object whose own enumerable properties are copied, and the third is ignored |
| `CALL_SPREAD`, `METHOD_SPREAD` | As `CALL` and `METHOD`, with the arguments built like `SPREAD_ARRAY` |

[Builtin functions](builtins.md) lists every `builtinID` with its operands and
result, and the retired numbers that a reader rejects.

`GUARDED` evaluates the callee and arguments once, in source order.
Selectors `0..16`, `18..36` are retired and rejected by current readers.
Python arithmetic, truth, indexing, stores, append, reductions, conversions,
argument binding and range operations call explicit frontend-selected portable
compatibility bodies. The runtime does not select Python semantics from a
callee name, operand shape or trace hotness.

Selector `17` takes the saved `next` method as callee and a synchronous iterator
as its only argument. With the original array values method and a present,
defined element in a plain array it consumes one element and returns it.
Otherwise it returns undefined without advancing or invoking the method. The
caller then performs the full iterator step exactly once. Length is read on
every advance. Exhaustion, abrupt completion and iterator close retain their
ordinary behavior.

For the function wrapper builtin, leading mode `1` supplies the receiver as the
first private parameter, `2` and `3` the function being constructed (`3` says that
the body makes the object), and `4` an array of the receiver and the function being
constructed. Mode `0` omits it. List mode `2` supplies a fresh array
of only the rest arguments as the last private parameter. Mode `1` supplies a fresh
array of all arguments. Mode `0` omits that private parameter.

For `ARITH`, selectors `0..5` are add, subtract, multiply, divide, remainder
and power. `6..11` are identical, not identical, less, less-or-equal, greater
and greater-or-equal. `12..17` are bitwise and, or, xor, left shift, signed
right shift and unsigned right shift. `UNARY` selectors `0..3` are logical not,
minus, plus and bitwise complement.

These operations are computed directly, and no program code runs:

- every selector on two Numbers. Power is IEEE 754 `pow`: 1 when the base is 1.
  Bitwise selectors take each Number modulo 2^32.
- identity, not identical and logical not on any values;
- add (join) and the four orders on two strings. Strings order by code units;
- without `f`, every selector except `17` on two BigInts, and minus and
  complement on one. Division by zero is a RangeError.

For other operands the image names what happens. `f` is the index of a function
that has no captures and is no initializer. It is called with the inputs and
then the further operands, at most four, and its result is the result of the
operation. An image without `f` raises a
TypeError that names the operator and the type. The operation never converts a
value and never looks at the source language.

IDs `13` and `14` were earlier forms that converted operands by the rules of
ECMAScript. They are retired; readers reject them.

Service and provider references use declared imports. Language semantics such as Lua indexing, metamethods and multiple
results must become explicit calls into that language's C99 compatibility
module. Existing compatibility selectors and runtime implementations remain
extraction debt until that boundary is verified. The [host interface](host.md#imports)
defines the import interfaces, their ABI and how a host binds them. A linker
keeps the interface and the operation apart.
The C99 wire capability reader shares declaration validation with the production
loader and independent scanner: exact provider/ABI and packed signature,
bounded references and unique nonempty operation names without NUL. This
declaration check does not establish provider availability or grant host access.
Preserve protected-call, stack-inspection and debug behavior during adaptation.

`HANDLE_CALL(body, handler)` requires exactly two function operands, validated
before invocation. It calls `body()` and returns `[true, result]`. On an
exception, it calls `handler(exception)` exactly once before the failing
frames unwind and returns `[false, handlerResult]`. If that handler throws,
the result is `[false, newException]`. A handler that starts close to the limit
of active calls can still make 32 calls, so it can handle a stack overflow.
Values, including promises and arrays, cross this boundary unchanged; the
operation does not unpack or await them.
Invalid operands raise `HandledCallArgumentError`.

The shared C engine implements this operation on every host using it.
A runner without that engine recognizes the identifier and raises
`SharedEngineRequired` before invoking either operand, with the message
`HANDLE_CALL requires the shared C engine; this web runner does not include it`.
Such a runner supports the operation once it uses the shared C engine.

`RESULT_TYPE(value)` requires exactly one operand. For a closure it returns the
result type its function declares, as the function record stores it. Every other
value, including a builtin or host function, returns -1. A compiler can use it
to choose a direct call when a callee returns one ordinary value.

On a dynamic call, pack arguments once for convention 1. For convention 0,
apply the public signature adapter and check the resulting argument types.
The adapter maps a void result to undefined and boxes a typed result exactly
once. A failed argument or result check throws at the call. Invalid pack
operands throw at extraction. A primitive capable of calling user code is an effect boundary even when its
name appears to describe a read. Unrecognized primitives fail verification.

## Current reader profile

**Source locations.** The execution reader accepts a module source location
at block zero, instruction zero of the initializer, with line and column one
and no bindings. Records are strictly ordered by function index. The file
names the source for diagnostic frames throughout that module, including
reflected functions. Modules without a distinct source location use their
identity as their diagnostic label. The compiler records the actual relative
filename when a language adapter needs it. Literal output with no observable
source frames needs no location record. The `line`, `debug.info` and
`debug.scope` instructions remain separate from this table, and so do the
[lines](#source-lines) of functions.

Every operation that this page defines is recognized, and every reserved number
is rejected. The generated [opcode index](reference.md#opcode-index)
marks each numeric ID as supported or rejected using `ZX01_OPERATIONS` in
[wire.h](../src/wire.h). The same header defines recognized register type
IDs through `ZX01_TYPES`.

Signatures accept parameter types bool, i32, i64, f32, f64, dyn, text, fn,
array, object and null. Result types are the same plus void. Convention 0 is
positional. Conventions 1 and 2 require exactly `(dyn) → dyn`; convention 3
requires dyn result. Other conventions are rejected. A packed function's first
parameter is a private argument pack, accessible only through argument.get and
argument.rest, with operand 0 naming that parameter. The ordinal is an immediate.

For memory opcode 65, count includes the operation word and exactly the operands
listed in the numeric and memory rules. There are no placeholder operands.
The shared `zx01_memory_shape` supplies operand and result types. The reader
checks address and count inputs as i32, and dynamic text/bytes inputs as dyn.

Current box proof checking additionally rejects i64 sources. An unbox to bool
or f64 is permitted as a checked conversion boundary; an unbox to another
supported result requires an exact boxed-source or intrinsic proof. A dyn block
parameter carries no exact-tag proof. This describes the current acceptance
profile, without changing the broader operation semantics.

Compatibility frames require dyn results except SET, which is void. ARRAY and
OBJECT supply exact tag proofs without changing the result register from dyn.
UNARY selector 0 proves bool. Object operands after
its ID form text/value pairs. Spread-array groups have two dyn inputs;
spread-object groups have three; call-spread has a callee then two-input groups;
method-spread has callee and text name then two-input groups. VARARGS ID 44 has
one immediate mode and dyn result; this reader imposes no mode range. It does
not establish language-level meaning. BUILTIN accepts every ID in
[Builtin functions](builtins.md) and rejects the retired ones. Full numeric declarations and
all frame predicates are included in [the exact algorithms](reference.md#exact-reader-algorithms).

## Verification and errors

1. Validate framing, revision, features, padding and exact end of input. Decode with checked bounds, including nested counts. Distinguish an implementation resource limit from malformed input.
2. Resolve tables, ownership, initializers, entries, signatures, imports and locations. Reject dangling indices, duplicate identities, illegal globals, missing providers or incompatible ABI before executing user code.
3. Build predecessor sets, check terminators and reachability, compute dominance, then check all inputs, edges, results, captures and immediate ranges. Derive effects from operations. Treat calls, possible user code, suspension and unknown aliases conservatively. Revalidate proofs after transformation.
4. Report the first problem found, with a message that names the rule and, where the reader knows them, the byte offset or the function, block and instruction. Messages are for people: their wording is not part of the format. Never execute partial input or publish a partial linked artifact.

One machine-readable operation schema must generate encoder, decoder, verifier,
inspector and backend dispatch metadata. While ZX01 is evolving, change the shared declarations, writer, readers,
verifier, inspector, fixtures and documentation together. Rebuild stale images
from their sources. The descriptor revision selects only the descriptor table. Keep target-specific optimizations outside
this schema. Review a format change against native and web consumers together.

## Exact intrinsic result types

A successful array or object creation has the exact `array` or `object` tag.
`UNARY` produces `bool` for selector 0. These facts belong to immutable SSA values.
A boxed value retains its proven source type; a dynamic block parameter does
not inherit a proof from one incoming edge.

The encoder and shared C reader use the same result-type table. The reader
checks intrinsic arity, selectors, operands, dominance and direct-call
signatures before accepting an unbox justified by these facts. Allocation,
coercion and parameter checks retain their normal effects. No opcode or
instruction framing changes are required.

## Reference vector

This 128-byte library has one module `m`. Its only function is a zero-argument
initializer that returns void. Its length word at byte 80 counts the next 24
bytes. At byte 104, `00 01` declares no parameters and one instruction.
At byte 106, `52 00` returns without a value. This block needs no padding.
The resource count begins at byte 108.

```hex
5a583031 01000000 80000000 07000000
01000000 02000000 6d000000
00000000
01000000 00000000 00000000 00000000
00000000
01000000 00000000 00000000 00000000 00000000 00000000
01000000 18000000 00000000 00000000 00000000 00000000 01000000
00015200
00000000
00000000 ffffffff ffffffff
00000000
```

Run `make -j1` and `./build/zx01-check examples/library.zx` to check the
container without executing it. Changing any zero padding byte after text
`m` must fail. Changing the function length to 20 or 28 also fails.

For `(i32, i32) → i32`, the parameters are values 0 and 1. The complete
12-byte block below contains four bytes of counts and parameter types, a
four-byte addition, a three-byte return and one zero byte of padding.

```hex
02040402
0c820100 52400200
```

The add header is `0c 82`. With `next = 2`, distances `01 00` recover IDs
0 and 1. The result is value 2. `52 40 02` returns that ID. Inputs
`0xffffffff` and `2` give `1` under i32 wraparound. Changing the return ID
to 3 must fail the definition check. Changing the add header to `8c 83`
selects f64 and must fail type checking. Reject a trailing word, nonzero
padding or an out-of-range initializer before startup.
