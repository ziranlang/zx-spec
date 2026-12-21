# Open a ZX01 file, one step at a time

A `.zx` file stores instructions, data and links between them. The reader checks
that each link points to an existing item. The runtime uses those links to find
the first function to call. You can trace the same steps by hand.

## Your first file

Download [library.zx](../examples/library.zx). It is exactly 128 bytes.
It describes one library named **m**. An **initializer** is the function the
runtime calls to set up a module. This one immediately returns to its caller.
It has no program or view entry, so it prints nothing and opens no window.

![Four steps: bytes on disk, check the box, connect module m, return without a value.](figures/journey.svg)

Run these commands from this repository's root:

```sh
make -j1
./build/zx01-check examples/library.zx
```

Exit code **0** means the file passed this reader's checks. Its JSON includes
`revision: 1`, `modules: 1`, `functions: 1`, `instructions: 1` and
`semantic_complete: false`. The checker does not run the initializer.
Following the documented instruction would immediately return without a value.

Here are the important stops. An **offset** counts bytes from the start, beginning
at zero. All offsets in the following table are decimal.

| Offset | Bytes on disk | What to read | What it tells us |
| --- | --- | --- | --- |
| 0 | `5a 58 30 31` | The letters ZX01 | This is a ZX01 container |
| 4 | `01 00 00 00` | Revision 1 | There is no descriptor table |
| 8 | `80 00 00 00` | Size 128 | Include every byte, even the header |
| 12 | `07 00 00 00` | Required features 7 | Read typed instructions, block declarations and tagged text |
| 16 | `01 00 00 00` | Text count 1 | Read one text record next |
| 20 | `02 00 00 00` | Tagged count 2 | Read one ASCII unit |
| 24 | `6d 00 00 00` | m, then three padding bytes | The name is m |
| 80 | `18 00 00 00` | Function length 24 | The next record starts 24 bytes after this word |
| 104 | `00 01 52 00` | No parameters, one instruction, return | The initializer ends |
| 108 | `00 00 00 00` | Resource count 0 | These bytes are not instruction operands |
| 112 | `00 00 00 00` | Root module 0 | The first module is the root |
| 116 | `ff ff ff ff` | No program entry | No command to launch |
| 120 | `ff ff ff ff` | No view entry | No view to launch |
| 124 | `00 00 00 00` | Location count 0 | End of file |

The [annotated layout](library-layout.md) explains **every word**,
including the counts, signature, module, function and block between these stops.
The [formal vector](image.md#reference-vector) contains the complete hex listing.
These downloads are generated from that listing and checked for exact agreement.

## A word is four bytes

A **byte** is a number from 0 to 255. Hexadecimal writes it with two symbols:
`00` is zero, `0a` is ten, `ff` is 255. A **word** here is four bytes, not a
word in a sentence. ZX01 stores the smallest part first: **little-endian**.

![Bytes 80 00 00 00 become the word 128; byte positions have weights 1, 256, 65536 and 16777216.](figures/word.svg)

To turn `80 00 00 00` into a number, take `0x80 × 1`, then add
`0 × 256`, `0 × 65536` and `0 × 16777216`. The answer is 128.
Do not read the four bytes backwards as text. The magic is literal text;
the size is a number.

The special word `ff ff ff ff` means **none** only in fields that allow it.
It never means “skip any field you like.” See [Encoding](image.md#encoding).

## Walk through the whole box

Read the file in order, even when a field refers to something later in the file. A **table** is a numbered list.
Most tables begin with a count. A reference such as “text 0” names an item
in a particular table; it is not a byte address.

![Header, text, bytes, signatures, optional revision 2 descriptors, imports, modules, functions, resources, entry and locations in file order.](figures/layout.svg)

1. **Read the label.** Check magic, revision, total length and required features.
2. **Read shared pieces.** Text holds UTF-16 units. Bytes holds raw bytes.
   Signatures describe what goes into and comes out of a function.
3. **Read type descriptions when present.** Revision 2 adds descriptors here.
   Revision 1 has no descriptor count word at all.
4. **Read connections.** Imports request host operations. Modules name their
   initializer, dependencies, global slots and exports.
5. **Read work.** Each function starts with its byte length. Its blocks hold instructions.
6. **Read the finish.** Resources point to bytes, Entry selects the root and
   optional launches, and Locations connects instructions to source positions.
7. **Stop exactly at the end.** A spare word is an error, even if it is zero.

In our file, text 0 is m, signature 0 is `() → void`, module 0 owns function 0,
and function 0 has block 0. Block 0 contains just `return`. All the empty
tables still have their count words. The exception is the revision 2 descriptor
table: it is entirely absent in revision 1.

Text counts measure **UTF-16 units**, not displayed letters or UTF-8 bytes.
The low bit of the tagged count chooses the unit width. ASCII uses one byte
per unit; text containing any other unit uses two bytes per unit. The name m
uses one byte and three zero padding bytes. Both forms preserve exact code
units, including isolated surrogates. A raw
byte blob counts bytes instead and pads with zeroes to the next four-byte boundary.
See [the complete record layouts](image.md#encoding) for field order.

## How an instruction fits together

Read two bytes together. They tell you **what to do**, **what the result is**,
**how wide each input is** and **how many inputs follow**.

![The two-byte block prefix at byte 104 is followed by the return at byte 106. The next record starts at byte 108.](figures/instruction.svg)

At byte 104, `00 01` gives zero parameters and one instruction. Each block
count uses its shortest unsigned LEB128 spelling; parameter types each use
one byte. At byte 106, `52 00` says **return**. Its opcode is 82, its result type is
`void` and it takes no inputs. The instruction is complete after two bytes.
The block already ends on a four-byte boundary. The resource count begins
at byte 108.

The count field can say zero, one or two directly. A count code of three
means “read the count next.” Each count byte holds seven digits in binary.
The high bit tells you whether another byte follows. For example, `03`
means three and `80 01` means 128. Only the shortest spelling is valid.
The [encoding rules](image.md#encoding) show every bit and limit.

The [opcode index](reference.md#opcode-index) shows both the formal operation
space and the current reader's supported subset. Unlisted IDs are not free
instructions. The reader must reject them.

## Try a tiny calculation

The second example is a **block fragment**, [add-block.bin](../examples/add-block.bin),
not a whole `.zx` file. It needs a containing function with signature
`(i32, i32) → i32`. Do not pass the fragment to the image checker as a container.

| Fragment offset | Words or hex bytes | Read it as |
| --- | --- | --- |
| 0 | `02 04 04` | Two parameters, both type 4 (`i32`) |
| 3 | `02` | Two instructions |
| 4 | `0c 82` | Add two i32 values, one byte per input |
| 6 | `01 00` | Take one step back from value 1, then zero steps |
| 8 | `52 40 02` | Return value 2 |
| 11 | `00` | Finish the block on a four-byte boundary |

Values get numbers when they are defined. The two parameters are values 0 and 1.
When the add starts, value 1 is the newest. The two distances mean `1 − 1 = 0`
and `1 − 0 = 1`. The result gets the next number, 2. The return names value 2
directly. Only the two inputs of arithmetic operations 12 through 26 count back.
With inputs `0xffffffff` and `2`, the result wraps to `1`, because i32 arithmetic
keeps 32 bits. The example check verifies the bytes and this arithmetic rule.

Change the final value ID from 2 to 3 and it points at a value that does not
exist. Change only the add result to f64 and the return no longer matches the
function's i32 result. Both violate the formal rules. Full validation tests
exercise SSA definitions, signatures and control flow in complete containers.

## Follow a path through blocks

A **block** is a straight stretch of instructions. Its final instruction chooses
what happens next: jump, branch, return or another terminator. A branch takes
one path, never both. A jump can carry values into the next block's parameters.
All the assignments on that edge happen together.

A value must already be available wherever it is used. Across blocks, every
path to the use must pass through the definition. This is **dominance**.
Loop-carried values travel through block parameters. File order alone does
not prove availability. See [control flow](image.md#types-storage-and-control-flow).

## Names, types and host connections

A **signature** is a function's input/output shape. A **descriptor** describes
an exported public type. They are different tables, and a descriptor offset
counts words from the first descriptor tag, not entries or bytes. Child
descriptors must already be complete. An export may refer to any completed
record start. Never point into the middle of a record.

A **cell** shares mutable storage between closures. An SSA value itself does
not change. A closure remembers cells; renewing a local cell leaves existing
closures attached to their previous storage.

An **import** declares a connection to a host operation, such as a service.
Its interface, operation name, ABI version and signature must match. A valid
declaration does not supply a provider or grant permission. The standalone
checker checks declarations and never calls providers.

## Why does the same name keep coming back?

Look at `ZX_BUILTIN_TABLE_GET`. Read the three pieces from left to right.

| `ZX` | `BUILTIN` | `TABLE_GET` |
| --- | --- | --- |
| Whose name is this? | Which list do we look in? | Which item do we want? |
| ZX | Built-in operations | Read a value from a table |

C puts these names in a shared space. The first two pieces keep the name
apart from a different library's `TABLE_GET`. In the file, the instruction
uses a **number** to pick the item. The computer never has to read that long
C name to find the operation.

Imagine a list with a number beside each name. If you remove an item, leave
its number empty. Moving the next name up could make an older file ask for
the wrong operation.

Some names, such as `ZX_BUILTIN_REFLECT_GET`, still describe JavaScript
rules. Those rules belong in the language's compatibility module. The
[reference](reference.md#builtin_idsh) records the IDs readers encounter today.

## When a file is wrong

Readers must reject broken sizes, nonzero padding, unknown operations, invalid
references and invalid types or control flow before executing the input.
An unsupported feature and an unavailable provider are different problems.
Running out of memory is an implementation limit, not proof of malformed bytes.

The [formal error rules](image.md#verification-and-errors) describe the required
categories and context. The current standalone CLI gives a rejection cursor
and exit code; it does not yet provide that full diagnostic interface.
The [diagnostic index](reference.md#rejection-diagnostics) lists its helper messages.
The [completeness audit](audit.md) states precisely which checks remain outside it.

## Small glossary

| Word | Meaning |
| --- | --- |
| ABI | Agreement between caller and provider about a call |
| Blob | Byte count, that many bytes, then minimum zero padding |
| Block | Parameters and instructions ending in one terminator |
| Byte | Eight bits; a number from 0 to 255 |
| Capture | A cell remembered by a closure |
| Cell | Shared mutable location containing dyn |
| Closure | Function identity together with captured cells |
| Descriptor | Public type description used by exports |
| Dominance | Every entry-to-use path passes the definition |
| dyn | A dynamic ZX value; its tag determines its kind |
| Entry | Root module and optional program and view slots |
| Export | A named global slot offered by a module |
| Feature bits | Header flags requiring reader support |
| Global slot | Storage belonging to a module |
| Host | Environment providing external operations |
| i32 | A 32-bit integer bit vector |
| Import | Explicit declaration of a required host operation |
| Index | Zero-based position in a specified table |
| Initializer | Capture-free, no-argument function returning void |
| Little-endian | Lowest-order byte first |
| Module | Named unit with initializer, dependencies, slots and exports |
| Offset | Distance from a specified starting point, in specified units |
| Opcode | Instruction's operation number |
| Operand | Input belonging to an instruction, encoded in one, two or four bytes |
| Padding | Required zero bytes to finish a four-byte boundary |
| Revision | Container layout choice under the ZX01 magic |
| Signature | Parameter types, result type and calling convention |
| SSA | Numbered definitions; each value is assigned once |
| Table | Counted list of records |
| Terminator | Last instruction of a block |
| Trap | Execution failure defined by the operation |
| UTF-16 unit | A 16-bit text unit, not necessarily a whole character |
| void | No value; not a value to store or pass |
| Word | Four bytes interpreted as an unsigned little-endian integer |

## Choose your next page

- [Compare the same addition across six machines](compare.md).
- [Canonical specification](image.md): exact records, types, opcodes, numeric rules and errors.
- [Reader reference](reference.md): supported opcode index, compatibility frames and exact algorithms.
- [Completeness audit](audit.md): facts checked, implementation limits and evidence contract.
- [Website input contract](integration.md): filenames, assets, reproduction and pin compatibility.
