# Value trees

`tree-data` lays a plain value out as bytes in linear memory and `tree` builds a
value from such bytes. A language module uses them to read or write a whole
document without one call for every value. They belong to the
[memory operations](image.md#numeric-and-memory-rules).

The bytes are a means of exchange between a runner and the image it runs. They are
not a file format: a later version may change them.

## Bytes

A tree is one value. Every value starts with an unsigned 32-bit word: the low three
bits are its kind and the upper 29 bits its count. All words are little-endian. Text
is padded to a multiple of four bytes, so every word starts at a multiple of four
from the start of the tree. The writer sets the padding to zero; the reader ignores
it. An address need not be aligned.

| Kind | Value | Count | What follows |
| ---: | --- | --- | --- |
| 0 | undefined, null, false, true | 0, 1, 2, 3 | nothing |
| 1 | a Number that is an integer from −2^28 to 2^28 − 1, but not −0 | the integer in two's complement | nothing |
| 2 | any Number | 0 | eight bytes of binary64 |
| 3 | a Number in decimal | bytes of text | the text, padded |
| 4 | a string | bytes of text | UTF-8, padded |
| 5 | an array | items | the items |
| 6 | a record | fields | for each field its name, as kind 4, and its value |

Kind 7 is reserved. A decimal is an optional minus sign, digits with at most one
point before, among or after them, and an optional exponent: `e` or `E`, an optional
sign and digits. It stands for the nearest binary64, ties to even. `tree-data` never
writes kind 3.

## From a value to bytes

`tree-data` takes an address, a value and a capacity in bytes. It runs no function
of the program and changes no value. It gives the size of the whole tree. The bytes
are complete only if that is at most the capacity; otherwise the memory within the
capacity holds unspecified bytes, and the caller tries again with more room. No byte
beyond the capacity is written.

It gives −1 if the value is not plain or if its tree has more than 2^31 − 1 bytes.
A value is plain if it is undefined, null, a Boolean, a Number, or one of these:

- a string without a lone surrogate. A byte string is not plain;
- an array of plain values with the default parent, without a hole or a field of its
  own beside its items;
- a record of plain values with the default parent, whose fields are all named by
  strings, are enumerable and hold a value rather than a getter or setter. An object
  with state of its own, such as an error, a map, a wrapped plain value or an exotic
  object, is not such a record.

At most 512 arrays and records may be open inside each other, and none may contain
itself. The same array or record may occur in several places and is then written each
time. A runner may give −1 for further values, so a caller always needs another way.

The fields of a record are in the order of its own keys: integer-like names first, in
ascending order, then the others as they were added.

## From bytes to a value

`tree` takes an address and a size and gives the value of exactly those bytes. Arrays
and records are new and have the default parents. Records are built as an
[object](image.md#core-operations) operation with the same names in the same order
builds them. A name that occurs again gives its value to the field that is there.
`__proto__` is a name like any other. UTF-8 is read as `text-bytes` reads it, and any
NaN is the one NaN.

The bytes come from the program, so a reader trusts none of them. It throws an error
and gives no value if a word, a text or a number passes the end, bytes are left over,
a kind or count is not in the table, a field has no kind 4 name, a decimal does not
have the form above, or more than 512 arrays and records are open inside each other.
It compares each count with the bytes that are left before it reserves memory for it:
an item takes at least four bytes and a field at least eight.
