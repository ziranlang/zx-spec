# Every word in the first library

Generated from the [formal vector](image.md#reference-vector).
Read [the illustrated walkthrough](guide.md) first.
Offsets and values below are decimal unless marked hex. Each row is four bytes.
The rows cover all 136 bytes without gaps. Table indices start at zero.

| Offset | Bytes in disk order | Field | Explanation |
| --- | --- | --- | --- |
| 0 | `5a 58 30 31` | magic | The first four bytes spell ZX01 |
| 4 | `01 00 00 00` | revision | Revision 1 has no descriptor table |
| 8 | `88 00 00 00` | total bytes | 136 bytes, including this header |
| 12 | `01 00 00 00` | required features | Bit 0 requires compact instructions |
| 16 | `01 00 00 00` | text count | One text record |
| 20 | `01 00 00 00` | text unit count | One UTF-16 unit |
| 24 | `6d 00 00 00` | text and padding | 6d 00 spells m. Two zero bytes fill the word. |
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
| 80 | `20 00 00 00` | function byte length | 32 bytes follow, including block padding |
| 84 | `00 00 00 00` | function owner | Module index 0 |
| 88 | `00 00 00 00` | function name | Text index 0: m |
| 92 | `00 00 00 00` | function signature | Signature index 0 |
| 96 | `00 00 00 00` | capture count | No captured cells |
| 100 | `01 00 00 00` | block count | One block |
| 104 | `00 00 00 00` | block parameter count | No parameters |
| 108 | `01 00 00 00` | instruction count | One instruction |
| 112 | `52 00 00 00` | return and padding | Opcode 82 returns void. Two zero bytes end the block. |
| 116 | `00 00 00 00` | resource count | No resources |
| 120 | `00 00 00 00` | entry root | Module index 0 |
| 124 | `ff ff ff ff` | program entry | none: no program launch |
| 128 | `ff ff ff ff` | view entry | none: no UI launch |
| 132 | `00 00 00 00` | location count | No source locations |

Download [the complete binary](../examples/library.zx) or
[the same annotations as JSON](../examples/library-layout.json).
