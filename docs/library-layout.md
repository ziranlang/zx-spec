# Every word in the first library

Generated from the [formal vector](image.md#reference-vector).
Read [the illustrated walkthrough](guide.md) first.
Offsets and values below are decimal unless marked hex. Each row is four bytes.
The rows cover all 128 bytes without gaps. Table indices start at zero.

| Offset | Bytes in disk order | Field | Explanation |
| --- | --- | --- | --- |
| 0 | `5a 58 30 31` | magic | The first four bytes spell ZX01 |
| 4 | `01 00 00 00` | revision | Revision 1 has no descriptor table |
| 8 | `80 00 00 00` | total bytes | 128 bytes, including this header |
| 12 | `07 00 00 00` | required features | Bits 0–2 require compact instructions, blocks and text |
| 16 | `01 00 00 00` | text count | One text record |
| 20 | `02 00 00 00` | text unit count and width | 2 means one ASCII unit |
| 24 | `6d 00 00 00` | text and padding | 6d spells m. Three zero bytes fill the word. |
| 28 | `00 00 00 00` | bytes count | No byte strings |
| 32 | `01 00 00 00` | signature count | One signature |
| 36 | `00 00 00 00` | parameter count | No parameters |
| 40 | `00 00 00 00` | result type | void |
| 44 | `00 00 00 00` | convention | Give exactly the arguments listed, in order |
| 48 | `00 00 00 00` | import count | No host imports |
| 52 | `01 00 00 00` | module count | One module |
| 56 | `00 00 00 00` | module identity | Text index 0: m |
| 60 | `00 00 00 00` | initializer | Function index 0 |
| 64 | `00 00 00 00` | dependency count | No dependencies |
| 68 | `00 00 00 00` | global count | No global slots |
| 72 | `00 00 00 00` | export count | No exports |
| 76 | `01 00 00 00` | function count | One function |
| 80 | `18 00 00 00` | function byte length | 24 bytes follow |
| 84 | `00 00 00 00` | function owner | Module index 0 |
| 88 | `00 00 00 00` | function name | Text index 0: m |
| 92 | `00 00 00 00` | function signature | Signature index 0 |
| 96 | `00 00 00 00` | capture count | No captured cells |
| 100 | `01 00 00 00` | block count | One block |
| 104 | `00 01 52 00` | block prefix and return | 00: no parameters. 01: one instruction. 52 00: return void. |
| 108 | `00 00 00 00` | resource count | No resources |
| 112 | `00 00 00 00` | entry root | Module index 0 |
| 116 | `ff ff ff ff` | program entry | none: no program launch |
| 120 | `ff ff ff ff` | view entry | none: no UI launch |
| 124 | `00 00 00 00` | location count | No source locations |

Download [the complete binary](../examples/library.zx) or
[the same annotations as JSON](../examples/library-layout.json).
