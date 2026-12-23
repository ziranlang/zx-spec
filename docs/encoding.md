# Canonical images

A valid image can say the same thing in several ways: its tables can be in
another order, or a function can hold a value nobody uses. A reader accepts them
all. A **canonical** image follows the rules here, which leave a writer no such
choice for the parts they cover. Two writers that lower a program to the same
operations then produce the same bytes, apart from names.

A writer must produce canonical images. A tool may rely on that only after
checking it.

```sh
python3 tests/canonical.py app.zx             # list every broken rule
python3 tests/canonical.py --same a.zx b.zx   # compare two programs
```

The first word of a reported problem is the name of a rule below.

## The bytes

Framing has no choices left, and [Encoding](image.md#encoding) already makes a
reader refuse the alternatives: every count has its shortest form, operands use
the narrowest width that holds them all, text is stored as ASCII when it can be,
and padding is zero.

## The tables

- **repeat.** No two text, byte, signature or import records are equal.
- **revision.** An image has revision 2 exactly when it has a type descriptor.
- **unused.** Every signature belongs to a function or an import, every byte
  record to a resource, and every function is reached from the initializer of a
  module or a parent through `call` and `closure`.
- **order.** Each table has one order:

| Table | Order |
| --- | --- |
| Text | The program's strings, then what the writer adds: `1` and the interface names for imports, then MIME types. A string that is already there is not added again |
| Bytes | First use by the resources |
| Signatures | First use by the functions, then the one for imports if no function has it |
| Imports | `zx.native`, `zx.service`, `zx.value-service`, with each Android form beside its plain one; then the operation's text index |
| Modules | The order in which they start. Each depends on exactly the module before it, and the first on none |
| Functions | The program's functions in the order of their modules, then functions the writer adds to read another module's slots, then those that write them |
| Locations | Function, block, then instruction |

- **lines.** Lines do not count as part of a program, so two writers may give
  different ones, or none. `--same` ignores them. A step stops at an instruction
  that can fail or act, never at one that [may go unused](#function-bodies).

## Function bodies

- **branch.** The two edges of a `branch` differ in target or arguments. A branch
  with equal edges is a `jump`.
- **parameter.** A block parameter that receives the same value on every edge is
  not a parameter. The block uses that value directly. An edge from the block to
  itself that passes the parameter on does not count.
- **unused.** Every block parameter is used, and so is every value made by
  `const`, `text.const`, `undefined`, `null`, `bits`, `select`, `add`, `sub`,
  `mul`, `fdiv`, `frem`, `and`, `or`, `xor`, `shl`, `lshr`, `ashr`, `compare`,
  `neg`, `not`, `floor`, `ceil`, `trunc` and `sqrt`. A value counts as used when an instruction with an effect
  needs it, directly or through other values. The other operations stay even when
  nothing uses their result, because they can fail or act.
- **block.** A block that only continues the one written before it is part of it:
  the first ends in a `jump` to the second, no other edge leads there, and the
  second has no parameters.

Three exceptions keep the meaning of a program:

- The entry block keeps all its parameters, because they are the function's.
- The target of a `scope.exit` keeps all its parameters, because their number
  says which values stay alive. No block of a function with a `scope.exit` is
  joined to the entry block, whose values outlive all others.
- A function with `debug.info` or `debug.scope` keeps its blocks, because a
  debugger can stop there.

Blocks and values are numbered in the order in which they are written.

## The same program in two languages

Two images hold the same program when they have the same modules, slots, exports,
functions and instructions in the same order. Numbers that point into a table
count as what they point at. These may differ, because they say where a program
came from and not what it does: module identities, function names, type
descriptors and [Locations](image.md#encoding).

Two source programs that do the same thing should give the same ZX. That is a
rule for frontends: a language brings its own rules as ordinary functions of its
modules, and only when the program uses them. `--same` tests it. Build both
images without source positions first, because line markers are instructions.

Printing a constant text already gives the same program from C, Java, JavaScript,
Lua, Python and TypeScript. Programs that use more of a language still differ
where a frontend has not yet reached the shared form.
