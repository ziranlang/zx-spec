# One addition, six machines

**ZX01 takes four bytes to add these two numbers.** Two bytes say what to do. The other two say where to find the numbers. If the numbers were produced a long time ago, those last two bytes can grow to four or eight. [Try changing the inputs](#how-small-could-it-be).

A stack machine can spend just one byte on the addition. It always takes the top two numbers, so the program may have to put them there first. Start with both inputs ready and count only the addition.

| Machine | Add bytes | Where are the numbers? |
| --- | --- | --- |
| [ZX01](#inside-the-zx01-add) | 4 | Two nearby values, one byte each |
| [Dis](#zx01-and-dis) | 5 | Three small frame offsets, including the result |
| [Uxn](#zx01-and-uxn) | 1 | Two bytes on the working stack |
| [Wasm](#zx01-and-webassembly) | 1 | Two 32-bit integers on a typed stack |
| [JVM](#zx01-and-the-jvm) | 1 | Two integers on a method’s stack |
| [Lua 5.4](#zx01-and-lua-54) | 4 | Two registers, plus a separate word for special cases |

**What if we use the answer twice?** Add 2 and 3, then square the sum. Start with the inputs ready and stop when 25 is ready. Count the instructions needed to reuse 5, too.

| Machine | Sum squared | Steps with inputs ready |
| --- | ---: | --- |
| ZX01 | 8 | Add, then multiply the result by itself |
| Dis | 10 | Write a slot, then read that slot twice |
| Uxn | 3 | Add, duplicate, multiply using bytes |
| Wasm | 6 | Add, keep a copy in local 0, read it, multiply |
| JVM | 3 | Add, duplicate, multiply |
| Lua 5.4 | 16 | Two arithmetic words and their two companion words |

These are specific instruction sequences. Uxn uses narrower integers. Lua includes two extra instructions in the second example to support user-defined operators. Dis uses three small, direct offsets for each operation. None of these counts tells us how long the calculation takes.

**What if we count from arguments to return?** Use two 32-bit integer arguments. Include both reads and the end of the function. Exclude signatures, metadata, package headers and the caller. ZX01 names its inputs inside the add.

| Machine | Read | Add | End | Total |
| --- | ---: | ---: | ---: | ---: |
| [ZX01](#inside-the-zx01-add) | 0 | 4 | 3 | 7 |
| [Wasm](#zx01-and-webassembly) | 4 | 1 | 1 | 6 |
| [JVM](#zx01-and-the-jvm) | 2 | 1 | 1 | 4 |

The squared sum takes **11, 11 and 6 instruction bytes** respectively. Both ZX01 examples need one extra zero byte for block alignment. That gives 8 bytes for the sum and 12 for its square before counting the block fields. Dis uses a caller-provided frame and a result location. Uxn has no single 32-bit add. Lua’s arithmetic can call user code. Their operations are useful to study without pretending the calling conventions match.

## Inside the ZX01 add

Think of the numbers as cards. Card `v0` holds 2 and `v1` holds 3. The answer goes on a new card, `v2`. The bytes name the cards, so the very same instruction also adds 8 and 9 when those are the inputs.

| Header | First input | Second input |
| --- | --- | --- |
| `0c 82` | `01` | `00` |

Read the header as a little-endian number, `0x820c`. Its [four fields](image.md#encoding) say add, `i32`, one byte per input, two inputs. The newest value is `v1`. Go back one step for `v0` and zero steps for `v1`. The next free number is `v2`, so the answer gets that number for free.

The [checked block](../examples/add-block.bin) spends 4 bytes on counts and parameter types, 4 on the add and 3 on `return v2`. A final zero byte aligns the next record. The [guide](guide.md#try-a-tiny-calculation) walks through all 12 bytes.

To square the sum, write `v3 = mul.i32 v2 v2`. The newest value is now `v2`. Both distances are zero, so `0e 82 00 00` multiplies the sum by itself. Adding and multiplying together take eight bytes. No copying is needed.

### How small could it be?

Both distances share one width. A distance of 255 fits in one byte. At 256 both inputs need two bytes each. When either distance exceeds 65,535 they each take four. The operation and precision stay the same.

| Latest value | Inputs | ZX01 bytes |
| --- | --- | --- |
| `v1` | `v0 + v1` | `0c 82 01 00` |
| `v999` | `v998 + v999` | `0c 82 01 00` |
| `v999` | `v0 + v999` | `0c 92 e7 03 00 00` |
| `v65536` | `v0 + v1` | `0c a2 00 00 01 00 ff ff 00 00` |

A large value number can still be cheap. When `v999` is the latest value, `v998` is only one step away. Reaching all the way back to `v0` takes more room. A compiler can often keep a calculation close to the values it needs, as long as it preserves execution order and effects.

[See the measurements on real apps](#real-apps) to find out how often that helps.

## ZX01 and Dis

Limbo programs compile to Dis. Imagine a desk with three numbered drawers. Dis can read two drawers and put the answer directly into a third. ZX01 gives the answer a fresh number instead.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Dis | Two frame slots | `addw` | Third slot |

### What fits in five bytes?

Choose aligned frame offsets 32, 36 and 40. The operation takes one byte, the addressing modes take one, and each offset fits in one. In the file the offsets are ordered middle, source, destination. In a second `mulw`, name the result slot twice and another small slot for the destination. That gives 5 + 5 bytes. Larger offsets and indirect addressing can cost more.

### What changes at a call or a branch?

A Dis frame is a piece of memory. A caller can allocate it, fill arguments and arrange a place for a result before transferring control. A branch identifies a destination instruction. ZX01 describes a function by its signature and passes typed arguments to a destination block. At a merge, the block explicitly names the values that arrive. That makes it possible to check that both paths supply the right types.


[Dis specification, sections 2 to 4](https://inferno-os.org/inferno/papers/dis.html) · [ZX01 function layout](image.md#encoding)

## ZX01 and Uxn

Uxntal is the notation people write. Uxn executes the assembled bytes. Imagine putting 2 on a pile and then 3 on top. `ADD` takes both away and leaves 5.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Uxn | Stack `[2, 3]` | `ADD` | Stack `[5]` |

### Where did the missing bytes go?

The one-byte `ADD` assumes its inputs are waiting. `#02 #03 ADD BRK` assembles to `80 02 80 03 18 00`, six bytes with two literal instructions and a stop. To square the result before stopping, use `ADD DUP MUL`. The stack goes from `[2, 3]` to `[5]`, `[5, 5]` and `[25]`.

**Try 255 + 1.** The byte result wraps to 0. Uxn’s short mode works on two-byte values, so it can produce 256. ZX01’s `i32` add also produces 256 and handles much larger inputs. A byte count can hide a difference in what a machine can represent.

### What changes at a call or a device?

Uxn has a working stack and a return stack. A subroutine can keep its return address separate from its inputs. Branches change the program counter. Device reads and writes use ports, with the device contract supplied by the environment. A ROM for Varvara expects particular devices there. ZX01 declares named operations and signatures so a host can check them before starting the program.


[Uxntal opcodes and modes](https://wiki.xxiivv.com/site/uxntal_opcodes.html) · [Varvara devices](https://wiki.xxiivv.com/site/varvara.html)

## ZX01 and WebAssembly

Both machines know the types of their inputs. WebAssembly puts the values on a stack. ZX01 can point straight to them.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Wasm | Two local reads | `i32.add` | Stack `[5]` |

### How does a six-byte function work?

`20 00` reads local 0. `20 01` reads local 1. `6a` adds them and `0b` ends the function. The enclosing code entry uses `07 00` for the body size and zero groups of additional locals. That makes eight bytes for this entry. Type, function, export and section records live elsewhere.

For the square, insert `22 00 20 00 6c` before `0b`. The first two bytes write 5 to local 0 while leaving it on the stack. The next two read it again. `6c` multiplies. Overwriting local 0 is safe here because the original argument is dead.

### How does a reader check branches?

A Wasm branch names an enclosing label by depth. The validator knows what values the label expects. ZX01 edges name blocks and carry argument IDs. Both can reject a branch carrying the wrong type. ZX01 also has to establish that each value is available along every path where it is read.


[Instructions](https://webassembly.github.io/spec/core/binary/instructions.html) · [Integer encoding](https://webassembly.github.io/spec/core/binary/values.html) · [Module layout](https://webassembly.github.io/spec/core/binary/modules.html) · [Validation](https://webassembly.github.io/spec/core/valid/instructions.html)

## ZX01 and the JVM

The JVM runs methods from class files. A JAR is an archive that can carry many class files and resources. Compare a ZX01 instruction with bytecode and a whole app with the contents of its package.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| JVM | Two local reads | `iadd` | Stack `[5]` |

### Why does the JVM add take one byte?

Because the byte says everything. A JVM opcode is one byte, so there are 256 of them, and `60` means exactly one thing: take the top two `int` values off the stack, add them and push the sum. The type is part of the name. The inputs are always the top of the stack. The result always goes back on top. Nothing is left to write down.

| JVM byte | Bits | Holds |
| --- | --- | --- |
| `60` | `0110 0000` | iadd — pops two int values and pushes their sum |

ZX01 writes down what the JVM leaves out. Its first two bytes, read as one number, hold four fields: the operation, the type, how wide each input is and how many inputs follow. Then come the inputs themselves, one byte each here.

| Header bits | Field | Holds |
| --- | --- | --- |
| `0–6` | Operation | 12 (add) |
| `7–11` | Type | 4 (i32) |
| `12–13` | Input width | 0 (one byte each) |
| `14–15` | Inputs | 2 |

So the JVM pays one byte and ZX01 four. The three extra bytes buy two things. One add serves every type, and the inputs can be any earlier values, not only the top two.

### One add per type, or one opcode per type?

The JVM spends a separate opcode on each type. ZX01 keeps one add and changes five bits of its header.

| Type | JVM add | ZX01 add |
| --- | --- | --- |
| i32 (`int`) | `60` | `0c 82 01 00` |
| i64 (`long`) | `61` | `8c 82 01 00` |
| f32 (`float`) | `62` | `0c 83 01 00` |
| f64 (`double`) | `63` | `8c 83 01 00` |

The same holds for subtraction, multiplication, loads, stores and returns. Many of the JVM’s opcodes are typed copies like these.

### Where do the inputs come from?

The add itself is one byte, but the numbers must be on the stack first. In a static method `int add(int a, int b)`, the arguments wait in local slots 0 and 1. Follow the stack as the method runs:

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `1a` | iload_0 | 2 |
| `1b` | iload_1 | 2 3 |
| `60` | iadd | 5 |
| `ac` | ireturn | — |

Four bytes from arguments to return. ZX01 needs seven: no reads, because the add names its inputs, then four for the add and three for the return.

| ZX01 block part | Bytes | Holds |
| --- | --- | --- |
| Counts and parameter types | `02 04 04 02` | two parameters, both i32 |
| Add | `0c 82 01 00` | `v2 = add.i32 v0 v1` |
| Return | `52 40 02` | `return v2` |
| Padding | `00` | ends the block on a four-byte boundary |
| Total | 12 bytes | |

### What does reading a local cost?

The JVM gives the first four slots their own one-byte loads. After that a load needs a second byte for the slot number, and past slot 255 a `wide` prefix and a two-byte number.

| Local | JVM bytes | Instruction |
| --- | --- | --- |
| 0 | `1a` | iload_0 |
| 3 | `1d` | iload_3 |
| 4 | `15 04` | iload 4 |
| 255 | `15 ff` | iload 255 |
| 256 | `c4 15 01 00` | wide iload 256 |
| 65535 | `c4 15 ff ff` | wide iload 65535 |

ZX01 has no separate read. Its add counts back from the newest value instead, so what matters is how far back the input is, not where it was stored. See [how small it could be](#how-small-could-it-be).

### What if we use the answer twice?

To square the sum, the JVM copies it with `dup` and multiplies:

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `1a` | iload_0 | 2 |
| `1b` | iload_1 | 2 3 |
| `60` | iadd | 5 |
| `59` | dup | 5 5 |
| `68` | imul | 25 |
| `ac` | ireturn | — |

Six instructions in six bytes. ZX01 needs no copy: `0e 82 00 00` multiplies the newest value by itself. That makes three instructions in eleven bytes. The JVM runs twice as many instructions, each doing less.

### What does a constant cost?

Small numbers have their own opcodes. Larger ones carry their value, and the largest live in the constant pool, a table at the start of the class file.

| Constant | JVM code | JVM constant pool | ZX01 |
| --- | --- | --- | --- |
| 2 | `05` | — | `01 42 02` |
| -1 | `02` | — | `01 62 ff ff ff ff` |
| 100 | `10 64` | — | `01 42 64` |
| 1000 | `11 03 e8` | — | `01 52 e8 03` |
| 100000 | `12 01` | `03 00 01 86 a0` | `01 62 a0 86 01 00` |

ZX01 stores the 32-bit pattern of the number at the smallest width that holds it, so -1 takes four bytes of `ff`. The JVM's `iconst_m1` takes one.

### What does a branch cost?

`if (x > 0) return 1; return 0;` jumps over two instructions when x is not positive. The jump distance is counted in bytes from the `ifle`.

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `1a` | iload_0 | x |
| `9e 00 05` | ifle +5 | — |
| `04` | iconst_1 | 1 |
| `ac` | ireturn | — |
| `03` | iconst_0 | 0 |
| `ac` | ireturn | — |

Eight bytes of code. Since Java 7 the class file must also say what the stack and locals hold where the jump lands, in a stack map frame next to the code. ZX01 has no byte offsets: a branch names a block, and the reader [checks the edges](#how-does-a-reader-check-branches) itself.

### Two ways to add one

`x = x + 1` can be four instructions, or one special instruction that changes the local without touching the stack:

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `1a` | iload_0 | x |
| `04` | iconst_1 | x 1 |
| `60` | iadd | x+1 |
| `3b` | istore_0 | — |

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `84 00 01` | iinc 0 1 | — |

Opcodes like `iinc`, `iload_0` and `iconst_1` exist because they are common. Each one saves a byte or two where it fits and costs an opcode number forever.

### What does a call cost?

`invokestatic` is three bytes: the opcode and a two-byte index into the constant pool. The index does not point at code. It points at a chain of entries that spell out the class, the name and the types.

| Bytes | JVM instruction | Stack after |
| --- | --- | --- |
| `1a` | iload_0 | 2 |
| `1b` | iload_1 | 2 3 |
| `b8 00 01` | invokestatic #1 | 5 |
| `ac` | ireturn | — |

| Pool entry | Bytes | Holds |
| --- | --- | --- |
| #1 method | `0a 00 02 00 03` | class #2, name and type #3 |
| #2 class | `07 00 04` | name #4 |
| #3 name and type | `0c 00 05 00 06` | name #5, type #6 |
| #4 text | `01 00 04 43 61 6c 63` | “Calc” |
| #5 text | `01 00 03 61 64 64` | “add” |
| #6 text | `01 00 05 28 49 49 29 49` | “(II)I”: two ints in, one int out |
| #7 text | `01 00 04 43 6f 64 65` | “Code”: names the attribute that holds a method’s bytecode |

The first call to `Calc.add` costs entries #1 to #6, 34 bytes, once. Entry #7 is shared by every method in the class. Every later call in the class costs only its three. The JVM finds the method by its name when the class is linked, which lets classes be compiled and replaced separately.

### What does the class file add?

The four bytes of `add` sit inside a method record and its Code attribute. Here is that whole record, with the pool entries above:

| Method part | Bytes | Holds |
| --- | --- | --- |
| Access flags | `00 09` | public static |
| Name | `00 05` | pool entry #5, “add” |
| Type | `00 06` | pool entry #6, “(II)I” |
| Attribute count | `00 01` | one attribute: Code |
| Attribute name | `00 07` | pool entry #7, “Code” |
| Attribute length | `00 00 00 10` | 16 bytes follow |
| Max stack | `00 02` | at most two values on the stack |
| Max locals | `00 02` | two local slots |
| Code length | `00 00 00 04` | four bytes of code |
| Code | `1a 1b 60 ac` | the method itself |
| Exception table | `00 00` | no handlers |
| Code attributes | `00 00` | no stack maps, no line numbers |
| Total | 30 bytes | |

So a one-byte add lives in four bytes of code, inside thirty bytes of method, next to a pool of names. The class file also has a header, the class's own pool entries and its fields. A JAR may then compress each class, which removes much of that repeated structure. To compare whole programs, see [real apps](#real-apps).

[JVM instructions](https://docs.oracle.com/javase/specs/jvms/se24/html/jvms-6.html) · [Class file and verification](https://docs.oracle.com/javase/specs/jvms/se24/html/jvms-4.html) · [JAR specification](https://docs.oracle.com/en/java/javase/24/docs/specs/jar/jar.html)

## ZX01 and Lua 5.4

Both machines refer to numbered values. Lua can reuse a register for another result. ZX01 gives each result a new number and can reuse storage later when the previous value is dead.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| Lua 5.4 | Registers B, C | `ADD` | Register A |

### How do three registers fit in one word?

Lua 5.4’s ABC layout spends 7 bits on the opcode, 8 each on A, B and C, and one on a flag. All 32 bits fit in four bytes. A register field has only 256 bit patterns. Different layouts let the same word carry a larger index or jump offset.

For two unknown registers the compiler emits `ADD` followed by `MMBIN`. Ordinary arithmetic skips the companion. Otherwise it can invoke a user-defined arithmetic rule. The file stores both words either way. Squaring the sum with `MUL` and its companion brings the two pairs to 16 bytes. Literal or constant operands can use other forms.

### What is portable here?

Lua function prototypes include instructions, constants, nested functions and captured-variable information. Its binary loader checks the version, instruction and numeric sizes and test values for the integer and floating-point representations. ZX01 defines little-endian words independent of the host. A device-specific compiled cache can have different constraints from the portable source image.


[Opcode layouts](https://www.lua.org/source/5.4/lopcodes.h.html) · [Compiler](https://www.lua.org/source/5.4/lcode.c.html) · [Execution](https://www.lua.org/source/5.4/lvm.c.html) · [Chunk reader](https://www.lua.org/source/5.4/lundump.c.html)

## Real apps

A ZX01 image contains the program’s typed instructions, declarations, constants and resources. These are freshly rebuilt Explorer, Kanban, Terminal and Workbook images and the three guide examples. All require feature mask 7 for the ZX01 format. Each gzip size compresses one complete file at level 9 with zlib 1.3.1. The total counts each app separately, including any shared library code.

| Stored bytes | ZX01 |
| --- | ---: |
| Four apps | 3,596,540 |
| Explorer | 465,868 |
| Kanban | 1,812,436 |
| Terminal | 850,556 |
| Workbook | 467,680 |
| Library | 128 |
| Hello | 776 |
| Guest | 1,020 |

| Gzip bytes | ZX01 |
| --- | ---: |
| Four apps | 1,575,151 |
| Explorer | 202,363 |
| Kanban | 761,164 |
| Terminal | 403,190 |
| Workbook | 208,434 |
| Library | 59 |
| Hello | 456 |
| Guest | 576 |

The [measurement record](https://git.waozi.xyz/ziran/ziran/src/branch/master/tests/benchmarks/suites/zx01-production.json) identifies every measured image by SHA-256 and records compiler and repository revisions. The [library](../examples/library.zx) is the checked reference vector. Hello and Guest are the compiled examples on the [Ziran specification page](https://ziran-lang.org/zx). File size measures the portable image; it does not include the host runtime or predict execution speed.

### Where the bytes go

The four apps contain 475,842 instructions. Each instruction starts with a two-byte header. Counts of three or more operands use an additional unsigned LEB128 field. All operands within an instruction share the smallest width that holds them: one, two or four bytes. Arithmetic inputs name distances from the latest value.

| Part | Bytes | What it pays for |
| --- | ---: | --- |
| Instruction headers | 951,684 | Operations, types, widths and short counts |
| Extended counts | 158,931 | Operand counts of three or more |
| Operands | 1,507,301 | Values, indices, lengths and immediate data |
| Other records | 978,624 | Function and block fields, padding, declarations, pools and resources |

### How a host opens an image

A function’s byte length marks its boundary. A reader checks the header fields, operand widths, counts and record bounds, then restores the instruction’s value references. An eager reader retains decoded functions. A resident reader keeps the image bytes and can decode a function when it is needed. Both read the same portable encoding.

File size, time to validate and decode, and peak loaded memory are separate measurements. Startup also includes initialization, host services and the first visible frame. A useful performance comparison runs the same program and inputs on the same device and reports these costs separately.
