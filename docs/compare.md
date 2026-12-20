# One addition, six machines

Each machine adds **2 + 3** and gets **5**. ZX01 uses the most bytes for this step. Eight of its twelve bytes say where to find the two inputs. A stack machine can leave those addresses out because the values are already on top.

| Machine | Add bytes | Where are the numbers? |
| --- | --- | --- |
| [ZX01](#inside-the-zx01-add) | 12 | Two numbered values |
| [Dis](#zx01-and-dis) | 5 | Two small offsets in a function’s memory |
| [Uxn](#zx01-and-uxn) | 1 | Top of the working stack |
| [Wasm](#zx01-and-webassembly) | 1 | Top of a typed stack |
| [JVM](#zx01-and-the-jvm) | 1 | Top of the method’s stack |
| [Lua 5.4](#zx01-and-lua-54) | 4 | Two numbered registers |

**What if we count the whole calculation?** Start with two 32-bit integer arguments and return their sum. ZX01 reads both inputs inside the add. Here are the bytes for each step, excluding declarations and file headers.

| Machine | Read | Add | End | Total |
| --- | ---: | ---: | ---: | ---: |
| [ZX01](#inside-the-zx01-add) | 0 | 12 | 8 | 20 |
| [Wasm](#zx01-and-webassembly) | 4 | 1 | 1 | 6 |
| [JVM](#zx01-and-the-jvm) | 2 | 1 | 1 | 4 |

ZX01 still uses more space. Look inside the [checked block](../examples/add-block.bin) to see why. Neither count measures how big an app is or how fast it starts or runs.

## Inside the ZX01 add

Think of the numbers as two cards. Card `v0` holds 2 and card `v1` holds 3. The instruction names both cards. The answer gets the next number, `v2`.

| Header | First input | Second input |
| --- | --- | --- |
| `0c 04 02 00` | `00 00 00 00` | `01 00 00 00` |

The header says to add two 32-bit integers. The other eight bytes identify the inputs. The complete [example block](guide.md#try-a-tiny-calculation) takes 36 bytes, including 16 for counts and parameter types, 12 for the addition and 8 to return its result.

## ZX01 and Dis

Limbo is a language. Dis is the machine that runs its compiled instructions. Both Dis and ZX01 say where to find the numbers.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Dis | Two frame slots | `addw` | Third slot |

The [Dis encoding](https://inferno-os.org/inferno/papers/dis.html) uses a byte for the operation and a byte for the addressing modes. With three small offsets, each needs just one more byte. Larger offsets cost more. ZX01 spends four bytes per input ID and leaves the destination implicit.

**Idea for ZX01** — Measure how often IDs are small. Compare the space a shorter encoding would save with the extra work of decoding it.

## ZX01 and Uxn

Uxntal is the notation people write. Uxn executes the assembled bytes. Imagine putting 2 and 3 on a pile. `ADD` takes the top two numbers and puts 5 back.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Uxn | Stack `[2, 3]` | `ADD` | Stack `[5]` |

[Uxn’s ADD](https://wiki.xxiivv.com/site/uxntal_opcodes.html) is one byte, `18` in hex. The [Uxntal](https://wiki.xxiivv.com/site/uxntal.html) fragment `#02 #03 ADD BRK` takes six bytes with the two numbers and a stop. This example uses 8-bit addition. Larger inputs can give different results from ZX01’s 32-bit operation.

**Idea for ZX01** — Show each operation with a small before-and-after picture. Keep the machine’s rules short and make device access explicit.

## ZX01 and WebAssembly

Both machines know the type of each input. WebAssembly puts the values on a stack first. ZX01 can point straight to them.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Wasm | Two local reads | `i32.add` | Stack `[5]` |

The [Wasm instructions](https://webassembly.github.io/spec/core/binary/instructions.html) `20 00 20 01 6a 0b` read two locals, add and end. Only `6a` is the add. A body with no extra locals takes eight bytes including its size and local declarations. The module has separate type and function declarations.

**Idea for ZX01** — Study how [Wasm separates declarations and bodies](https://webassembly.github.io/spec/core/binary/modules.html). A reader that knows each body’s bounds can inspect functions independently once it has the shared declarations.

## ZX01 and the JVM

The JVM runs instructions from a class file. A JAR bundles class files and resources. Compare the addition with the JVM and the whole `.zx` image with the package.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| JVM | Two local reads | `iadd` | Stack `[5]` |

In a static method with two integer arguments, [JVM bytecode](https://docs.oracle.com/javase/specs/jvms/se24/html/jvms-6.html) `1a 1b 60 ac` loads the arguments, adds and returns. Only `60` is the add. The [class file](https://docs.oracle.com/javase/specs/jvms/se24/html/jvms-4.html) carries additional information about the method. The [JAR specification](https://docs.oracle.com/en/java/javase/24/docs/specs/jar/jar.html) describes how to package it.

**Idea for ZX01** — Keep a single portable file. Explain the contents of a package separately from what happens inside a function.

## ZX01 and Lua 5.4

Both machines refer to numbered values. Lua can reuse a register for a later result. ZX01 gives each new result its own number within the block.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Lua 5.4 | Registers B, C | `ADD` | Register A |

A [Lua 5.4 instruction](https://www.lua.org/source/5.4/lopcodes.h.html) usually occupies four bytes. The compiler pairs `ADD` with `MMBIN`, which can invoke a user-defined rule when ordinary arithmetic does not apply. The pair occupies eight bytes even when the numbers take the fast path.

**Idea for ZX01** — Keep plain integer addition predictable. Let the Lua compatibility module handle Lua’s special cases.

## What to simplify first

Start with what the compiler writes. Look for repeated instructions that only fill constant tables and values carried between blocks that nobody reads. Keep the existing format while measuring the effect on complete apps, startup time and memory. A shorter instruction is only useful if the whole application benefits.

These comparisons are design notes. The [ZX01 rules](image.md) define the bytes that readers accept today.
