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

### What should ZX01 borrow?

Dis separates its stored instructions from the representation used to run them. Its type descriptors also identify which words hold pointers. ZX01 stores narrow operands and restores direct value IDs while loading. Keep the existing typed edges. Adding arbitrary memory addressing to every arithmetic operation would also introduce aliasing, where two names can refer to the same storage.

**Test it** with small and large frames. Measure file size, time to decode and peak memory when a large module calls just one function. Count the memory for both the file and expanded instructions while both are live.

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

### What should ZX01 borrow?

Give each primitive a short, precise input and output rule. Put screen, file and other device behavior behind explicit interfaces. A single instruction that secretly asks which language called it would defeat that separation.

**Test it** with two tiny programs that do the same calculation. Only one requests a display. A headless host should accept the first and diagnose the missing display for the second before its initializer runs.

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

### What should ZX01 borrow?

Wasm separates declarations from sized bodies. A loader can locate a later body without decoding all the earlier instructions. ZX01 now uses a byte length per function. Also test variable-length integers against the simpler policy of one width per instruction. Each extra byte of a variable-length integer adds a continuation decision for the decoder.

**Test it** with the last body truncated and the first body containing an initializer. Detect the error before guest effects. Separately measure how many bytes a reader must inspect to locate the last function in a valid file.

[Instructions](https://webassembly.github.io/spec/core/binary/instructions.html) · [Integer encoding](https://webassembly.github.io/spec/core/binary/values.html) · [Module layout](https://webassembly.github.io/spec/core/binary/modules.html) · [Validation](https://webassembly.github.io/spec/core/valid/instructions.html)

## ZX01 and the JVM

The JVM runs methods from class files. A JAR is an archive that can carry many class files and resources. Compare a ZX01 instruction with bytecode and a whole app with the contents of its package.

| Machine | Read | Do | Write |
| --- | --- | --- | --- |
| ZX01 | `v0`, `v1` | `add.i32` | Next ID `v2` |
| JVM | Two local reads | `iadd` | Stack `[5]` |

### Why only four bytes from arguments to return?

In a static method with two integer arguments, `1a 1b 60 ac` loads slots 0 and 1, adds, then returns an integer. The first four integer slots have their own one-byte load instructions. Slot 4 needs `15 04`. Slot 256 needs the widened form `c4 15 01 00`. The same logical read costs one, two or four bytes.

For the square, `1a 1b 60 59 68 ac` duplicates 5 with `59` and multiplies with `68`. There are six instructions. ZX01 does the work with three instructions and more bytes. Counting dispatches alone misses the work inside each operation.

### What does the class file add?

A method’s Code attribute gives limits for the stack and locals, the bytecode length, exception handlers and nested attributes. Branches use byte offsets. Stack map frames describe expected types at selected points. Symbolic references in a constant pool support linking. A JAR may compress the whole class entry, including all that repeated structure.

### What should ZX01 borrow?

Measure how often small operands occur before assigning special encodings. A shared width rule avoids a family of short opcodes for each operation. Keep the information needed for validation distinct from debug locations and packaging costs.

**Test it** with and without locations and with repeated resources. Measure the file, the compressed transfer and peak loaded memory separately. Check that the same failed call still reports a useful location when debug information is present.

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

### What should ZX01 borrow?

Compare fixed, compact instructions with wide operands on large functions. Keep the result implicit where it is already implied. Keep Lua’s operator lookup and multiple-result behavior in the compatibility module. A typed ZX01 add has no reason to inspect a Lua metatable.

**Test it** with numeric operands, an object with a custom addition rule and an object whose rule raises an error. Check the value, callback count and error order on the interpreter, web and native executors. Plain integer addition must never trigger the callback.

[Opcode layouts](https://www.lua.org/source/5.4/lopcodes.h.html) · [Compiler](https://www.lua.org/source/5.4/lcode.c.html) · [Execution](https://www.lua.org/source/5.4/lvm.c.html) · [Chunk reader](https://www.lua.org/source/5.4/lundump.c.html)

## Real apps

A ZX01 image contains the program’s typed instructions, declarations, constants and resources. These are freshly rebuilt Explorer, Kanban, Terminal and Workbook images and the three guide examples. All require feature mask 7 for compact instructions, blocks and text. Each gzip size compresses one complete file at level 9 with zlib 1.3.1. The total counts each app separately, including any shared library code.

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

## What to simplify first

**Keep typed values. Remove work the program never uses.** A smaller file can still load more slowly or use more memory. The [ZX01 rules](image.md) define the shared encoding. The ideas below concern further improvements.

### The same branch on six machines

Imagine a game that adds one point on a win and keeps the old score on a loss. Both paths arrive at the same screen. How does each machine know where to find the score?

| Machine | Where the paths meet | What a tool needs to know |
| --- | --- | --- |
| ZX01 | Each edge supplies a score to the next block. | Every incoming value exists and matches the parameter type. |
| Dis | Both paths can write a known frame slot. | Which memory writes may reach the read, including through aliases. |
| Uxn | Both paths can leave one score on top. | Both agree on stack depth and whether the score is one or two bytes. |
| Wasm | A typed `if` can yield one `i32` on either path. | Each reachable arm supplies the required stack result. |
| JVM | Branches meet at a bytecode offset. | The merged locals and stack must satisfy verification types. |
| Lua 5.4 | Both paths can put the result into register A. | A later instruction may interpret the value according to its runtime type. |

A ZX01 optimizer can remove a block parameter when every incoming path supplies the same available value. It must update every incoming edge. It must keep distinct scores when the paths disagree. Dropping an unused result must preserve calls, traps and writes that produced it.

### Separate a small machine from a rich language

A portable program is more than an opcode list. The runtime needs one rule for typed addition, calls, branches, memory and effects. The compiler and compatibility modules decide how a source expression gets there. For example, adding two numbers, joining two strings and invoking a Lua operator can all start with the same source symbol.

| Question | Keep in the shared machine | Decide outside the machine |
| --- | --- | --- |
| What does an integer add do? | Width, wraparound and result type | String conversion and user-defined operators |
| What happens on a call? | Signature, value transfer and control flow | Argument defaults, receiver lookup and language exceptions |
| How does an app reach a file? | A declared operation and its signature | Device implementation, access policy and user consent |
| Which bytes can be reused? | The same verified portable program | Target-specific decoded structures and native caches |

The [current audit](audit.md#remaining-implementation-gaps) lists behavior still to extract or specify. A smaller header cannot solve those disagreements.

### What should we measure next?

1. **Improve the compiler first.** Compare before and after on identical sources. Count instructions, operand bytes, repeated constants and unused edge arguments. Run both outputs and compare values, errors and observable effects. These improvements can ship without changing the reader.
2. **Measure the actual reader.** Use the same sources, devices and build options. Check the time spent unpacking instructions and the memory saved. Include large operands, long calls and tiny programs. Keep just one encoding for each instruction so that readers agree on which files are valid.
3. **Separate finding code from running it.** Use the function lengths to skip cold code. Measure how quickly the reader locates a cold function, how long full validation takes and how much memory the index occupies. Reject invalid inputs before any guest effect.
4. **Measure real startup and use.** On the same Linux and Android devices, alternate the baseline and candidate runs. Record cold and warm time to first frame, peak memory, code size, repeated execution and the slow cases. Report medians and tail latency per app. Use the same assets, features and input sequence.
5. **Agree on the hard cases.** Check partial copies of dynamic values, text errors, conversions, allocation lifetimes and calls against independent implementations. Resolve the [open semantic decisions](audit.md#decisions-before-a-permanent-standard) before freezing the format.

When measurements reveal a regression, profile the shared reader and fix the costly step. Keep the writer, readers, checked examples and specification in sync.
