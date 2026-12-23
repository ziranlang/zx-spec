# Builtin functions

A builtin is a function every runner has. Code reaches it in two ways:
`function.reference 1 id` gives it as an ordinary function value, and the
`BUILTIN` operation in the [compatibility table](image.md#typed-compatibility-intrinsics)
calls it directly.

The number is the identity. A number keeps its meaning for good, and a number
that is taken out of use is never given out again. There are 292 slots (0 to
291): 228 are in use and [64 are retired](#retired-numbers). A reader rejects a
retired number and any number from 292 up.

**How to read the tables.** Operands are listed in order. `?` marks one that may
be left out, and `…` any number of the one before it. "Integer" means a Number
with an integer value. A missing operand counts as undefined. An operand that
does not fit is an [error](execution.md#errors) unless the row says otherwise.
A question gives a Boolean, or the Number 1 or 0 in the rows marked ¹.

**Three groups.** The first sections hold operations that belong to no language.
[ECMAScript compatibility](#ecmascript-compatibility) holds functions that exist
because JavaScript has them. Frontends for other languages use them only through
their own modules. [Host functions](#host-functions) need something from outside.

## Text, strings and units

A string is a row of 16-bit units. A **byte string** carries a mark, and each of
its units is one byte from 0 to 255. These operations never convert an operand
and never look up a property.

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 0 | `PRINT` | primitive value… | Writes each value as text, separated by one space, then a line feed. Undefined. Convert an array, object or function with `STRING` first |
| 2 | `STRING` | value? | The value as a string, converting objects as JavaScript's `String` does; the empty string without an operand |
| 22 | `FROM_CHAR_CODE` | number… | A string with one unit for each number, truncated and taken modulo 65,536. Converts operands as JavaScript does |
| 65 | `FROM_CODE_POINT` | integer 0–1114111… | A string with the given Unicode code points, one or two units each. Converts operands as JavaScript does |
| 211 | `BYTES_OF` | array of integers 0–255 | A byte string |
| 220 | `IS_BYTES` | value | Whether the value is a byte string ¹ |
| 227 | `LENGTH_OF` | string, array or numeric array | The number of units or items |
| 228 | `UNIT_AT` | string, index | The unit at the index, or NaN outside the string |
| 229 | `UNITS` | string, start, count | The run of units, as a string of the same kind |
| 230 | `JOIN` | string, string | Both strings together: a byte string when both are, else plain text |
| 231 | `UNIT_STRING` | integer 0–65535 | The string of that one unit |
| 278 | `TEXT_HASH` | text | Its 32-bit FNV-1a hash over the code points. A lone surrogate counts as itself, and the empty text gives 0 |
| 236 | `UNITS_FIND` | string, string, start, 0 or 1 | The index where the second string occurs in the first, from the start on (0) or from the start back (1); −1 without one |

A start, count or index that is not whole is truncated. A run that reaches
outside the string or array is cut to the part inside. `STRING` turns a byte
string into text by decoding it as UTF-8, with U+FFFD for each invalid part.

## Arrays and records

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 57 | `NUMERIC_ARRAY` | kind, operation, value… | [Makes a buffer or numeric array](#numeric-arrays) |
| 232 | `ITEMS_APPEND` | array, value | Adds the value at the end. The new length |
| 233 | `ITEMS_SPLICE` | array, start, count, array or undefined | Replaces the run with the items of the second array. An array of the removed items |
| 234 | `ITEMS_RANGE` | array, start, count | A new array with the run |
| 235 | `ITEMS_FIND` | array, value, start | The index of the first item that is `SAME_VALUE` with the value; −1 without one |
| 237 | `OWN_KEYS` | plain record | An array of its visible string keys: array indexes ascending, then the others as they were added |
| 279 | `TABLE_CHANGES` | Map or Set | A number that grows with every write to it |

`ITEMS_…` take an array as it is stored and never call a getter, a proxy or a
parent object. The ones that change it refuse a frozen, sealed or fixed array.

### Numeric arrays

`NUMERIC_ARRAY` serves JavaScript's buffers and typed arrays, and follows
ECMA-262 for each of them. The kind is one of the numbers in the first table and
the operation one of those in the second.

| Kind | JavaScript class | Kind | JavaScript class |
| ---: | --- | ---: | --- |
| 1 | `ArrayBuffer` | 9 | `Float32Array` |
| 2 | `Int8Array` | 10 | `Float64Array` |
| 3 | `Uint8Array` | 11 | `Float16Array` |
| 4 | `Uint8ClampedArray` | 12 | `DataView` |
| 5 | `Int16Array` | 13 | `BigInt64Array` |
| 6 | `Uint16Array` | 14 | `BigUint64Array` |
| 7 | `Int32Array` | 15 | `SharedArrayBuffer` |
| 8 | `Uint32Array` | | |

| Operation | Gives |
| ---: | --- |
| 0 | `new` with the remaining operands |
| 1 | `of` |
| 2 | `from` |
| 3 | `ArrayBuffer.isView`, with kind 1 only |
| 4 | `Uint8Array.fromHex`, with kind 3 only |
| 5 | `Uint8Array.fromBase64`, with kind 3 only |
| 6 | With kind 1: the kind of a numeric array, 0 for any other value |
| 7 | With kind 1: the length of a numeric array, -1 while it lies outside its buffer |
| 8 | With kind 1: whether the length of a numeric array follows its buffer's |

## Identity, calls and storage

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 206 | `SAME_VALUE` | value, value | Whether both have the same category and value ¹. Numbers compare as IEEE 754 says, so NaN differs from itself and 0 equals −0. Strings compare by units and kind, everything else by identity |
| 213 | `INVOKE_VALUES` | function, array | Calls the function with the array's items as arguments. Its result |
| 214 | `VALUE_ID` | value | A Number that stays the same for one reference while it is alive; 0 for a value without identity. It can differ from run to run |
| 215 | `IS_CLOSURE` | value | Whether the value is a function from this program, not a builtin or host function ¹ |
| 216 | `CALL_WITH_RECEIVER` | function, receiver, array | Calls the function with a receiver and the array's items. Its result |
| 217 | `PARAMETER_TYPE` | function, index | The declared category of a parameter; 0 for a function that is not a closure, −1 for an index outside the parameters |
| 218 | `VALUE_TYPE` | value | The [category](execution.md#values) of the value |
| 222 | `USERDATA_STATE` | value | The record that a host object keeps for the program; undefined without one |
| 223 | `IS_ACCESSOR` | value | Whether the value is a getter and setter pair as stored in a record ¹ |
| 225 | `USERDATA_CLASS` | value | The name of a host object's kind; undefined for anything else |
| 269 | `RESULT_TYPE` | value | The [declared result](image.md#typed-compatibility-intrinsics) of a closure; −1 for anything else |
| 280 | `BOXED_VALUE` | object | The plain value the object wraps, read from the object itself; an error for one that wraps none |
| 128 | `SYMBOL` | text? | A new unique key with that description |
| 129 | `SYMBOL_FOR` | text | The unique key that every program and realm of this runner gets for the text |
| 281 | `KEY_DESCRIPTION` | unique key | The description the key was made with; undefined for one made without |
| 114 | `BIGINT` | whole number, Boolean, text or big integer | The big integer. A number that is not whole is a RangeError and a text that is no integer literal a SyntaxError |
| 115 | `BIGINT_AS_INT_N` | whole number, big integer | The lowest bits of the integer, that many, read as a signed integer |
| 116 | `BIGINT_AS_UINT_N` | whole number, big integer | The same bits as an unsigned integer |
| 282 | `DIGITS` | big integer, radix 2–36 | The integer written in that radix, with lowercase letters and a leading `-` when negative |
| 283 | `BIND` | function, receiver, array | A function that calls the function with that receiver and the array's items before its own arguments. Constructing it constructs the function with them, and an instance test asks the function. It has no own name or length |
| 284 | `PATTERN_COMPILE` | text, option bits | A pattern in the default syntax of PCRE2 10.49 over code units, without `\C`; the reason as text when it does not compile or the runner cannot match it exactly. Bits: 1 ignores case, 2 matches code points (a lone surrogate reads as U+FFFD), 4 allows a group set only in an earlier repetition to be left unset |
| 285 | `PATTERN_MATCH` | pattern, text, start, option bits | The first match at or after start, as a start and end offset per group (-1 for an unset one), or null. Bit 1 matches at start only; bit 2 searches from 0 and leaves start to callout 2. Three bits choose another answer: 4 the text of each group and then the start, 8 the offsets of all matches in one array, 16 true or false. The [callouts](#pattern-callouts) check what a pattern cannot say. A matcher limit reached is an error |
| 286 | `STATE_NAME` | value | The class name its hidden state was given by `STATE_SET`; undefined without one |
| 287 | `METHOD_DEFINE` | core, name, length, other, … | Registers [methods of plain values](#methods-of-plain-values), four operands each or one text that lists several. Gives undefined |
| 288 | `LOCALE` | operation, array of operands | [Reads locale data](#locale-data) |
| 289 | `INSTANCE` | kind, record, optional number of fields | Makes a record that nothing changed yet an instance of the class with this [kind](execution.md#parents), and gives it. The number, 0 to 65535, is how many fields the record is going to have; it changes nothing but speed |
| 290 | `METHODS` | kind | An array with the name, the core number and a function for each [method](#methods-of-plain-values) that the image has registered for this [kind](execution.md#parents) of value, in no set order. The function runs the method on its receiver and is a new one each time. Some kinds add [functions of the runner](#functions-of-the-runner), with core number 0 |

### Methods of plain values

A number, a text, an array or a keyed table has no methods of its own. The image
names each one it uses with
`METHOD_DEFINE`, before the first `METHOD` that needs it:

- `core` is the operation below that the method runs.
- `name` is the name `METHOD` looks for, and `length` the count of declared parameters.
- `other` is a function of the source language, called with the receiver, an
  array of the arguments and the method itself when the operation does not cover
  the arguments. With undefined, the function registered before stays; without
  any, such a call is an error.

A single text operand registers methods without `other` in less space. For each
method it holds the name, whose code units are below 256, then the unit 256 +
`core` and the unit 256 + `length`. An incomplete list is an error.

| Core | Receiver | Argument | Result |
| --- | --- | --- | --- |
| 1 | Number | any, ignored | The Number itself |
| 2 | Number | radix 2–36? | Its text in that radix, 10 when left out |
| 3 | Number | digits 0–100? | Its text with that many decimals, none when left out |
| 4 | Number | digits 0–100? | Its text with an exponent and that many decimals, as many as needed when left out |
| 5 | Number | digits 1–100? | Its text with that many significant digits, the shortest text when left out |

An argument that is not a Number or undefined goes to `other`. A Number outside
the range is a range error.

The receiver of the operations from 64 is a text, and positions count its UTF-16
code units. A position is a Number, of which the integer part counts. Left out or
undefined, it has the value given after `=`. Positions beyond an end mean that
end, unless the result says otherwise.

| Core | Arguments | Result |
| --- | --- | --- |
| 64 | – | None: every call goes to `other` |
| 65 | any, ignored | The text itself |
| 66 | at = 0 | The code unit there as a Number, NaN outside |
| 67 | at = 0 | The code point that starts there, undefined outside |
| 68 | at = 0 | The code unit there as a text, empty outside |
| 69 | at = 0 | The same, from the end when negative, undefined outside |
| 70 | start = 0, end = length | The part between them. Negative positions count from the end |
| 71 | start = 0, end = length | The part between them in either order |
| 72 | start = 0, count = rest | That many units. A negative start counts from the end |
| 73 | part, from = 0 | The first position of the part, or -1 |
| 74 | part, from = length | Its last position no later than `from`, or -1. NaN means the length |
| 75 | part, from = 0 | Whether the part occurs |
| 76 | part, at = 0 | Whether the part starts there |
| 77 | part, end = length | Whether the part ends there |
| 78 | any number of texts, Numbers, Booleans, nulls or undefined | All of them joined |
| 79 | count = 0 | The text that many times. A negative or infinite count is a range error |
| 80, 81 | length = 0, filler = one space | Filled to that length at the start (80) or the end (81) |
| 82, 83, 84 | any, ignored | Without white space at both ends, the start or the end |
| 85, 86 | any, ignored | In lower case (85) or upper case (86), the same in every language |
| 87, 88 | language tag? | The same by the rules of that language |
| 89 | any, ignored | Whether every surrogate has its pair |
| 90 | any, ignored | Each lone surrogate replaced by U+FFFD |
| 91 | separator?, limit = 2³²-1 | An array of the parts, single units for an empty separator, the whole text without one |
| 92, 93 | part, text or function | With the first (92) or every (93) occurrence replaced. `$$`, `$&`, `` $` `` and `$'` have their meaning in the text; the function gets the part, its position and the whole text |
| 94, 95, 96 | – | None: match, match all and search belong to the source language |

Any other argument, and any other receiver, goes to `other`. For a text receiver
of 91 to 96 the runner still applies ECMAScript's pattern rules itself.

The receiver of the operations from 128 is an array. Positions are Numbers and
count from the end when negative; otherwise the rules above apply. An array can
have holes, positions without an element. A function gets the element, its
position and the array, and the argument after it as its receiver. The count of
elements is read once, before the first call.

| Core | Arguments | Result |
| --- | --- | --- |
| 128 | – | None: every call goes to `other` |
| 129, 130, 131 | any, ignored | An iterator of the positions, the elements or pairs of both |
| 132 | at = 0 | The element there, undefined outside |
| 133 | start = 0, end = length | A new array of the part between them |
| 134 | value, from = 0 | Whether the value occurs. NaN equals NaN, a hole counts as undefined |
| 135 | value, from = 0 | The first position of the value, or -1. Holes are skipped |
| 136 | value, from = length - 1 | Its last position no later than `from`, or -1 |
| 137, 138 | function, receiver? | The first (137) or last (138) element the function accepts, or undefined |
| 139, 140 | function, receiver? | The position of that element, or -1 |
| 141, 142 | function, receiver? | Whether the function accepts every (141) or some (142) element. Holes are skipped here and from 143 to 148 |
| 143 | function, receiver? | A new array of the elements it accepts |
| 144 | function, receiver? | Undefined, after a call for each element |
| 145 | function, receiver? | A new array of its results, with the same holes |
| 146 | function, receiver? | The same, with the elements of a result that is an array in its place |
| 147, 148 | function, start? | One value, from the first (147) or the last (148) element. The function gets the value so far, the element, the position and the array. An empty array without a start is a type error |
| 149 | depth = 1 | A new array with the elements of inner arrays in their place, that many levels deep |
| 150 | any number | A new array of the elements and the arguments, or an argument's elements when it is an array |
| 151 | at = 0, value | A copy with the value there. A position outside is a range error |
| 152 | any, ignored | A copy in reverse order |
| 153 | function? | A copy in order. The function returns a Number below, at or above 0; without one, texts are compared. Undefined comes last |
| 154 | start = 0, count = rest, any number | A copy with that many elements replaced by the arguments that follow |
| 155, 156 | any, ignored | The last (155) or first (156) element, which is removed |
| 157, 158 | any number | The new length, after adding them at the end (157) or the start (158) |
| 159 | start = 0, count = rest, any number | A new array of that many elements, which are replaced by the arguments that follow |
| 160 | any, ignored | The array, now in reverse order |
| 161 | function? | The array, now in the order of 153. Holes come last |
| 162 | value, start = 0, end = length | The array, with the value at each position between them |
| 163 | to = 0, start = 0, end = length | The array, with the part between them copied to that position |
| 164 | separator = `,` | The texts of all elements joined, empty for a hole, undefined or null |
| 165 | any, ignored | What the array's own `join` returns |

An argument of another type goes to `other`. So does a receiver of 133, 143, 145,
146, 149, 150 or 159 whose `constructor` or prototype was changed, and an object
that may not be a plain element for 150. The operations 129 to 131 take any object
with a length.

An array needs no registration to become text: without a registered `toString` it
is the text of 165, and without a registered `join` that of 164.

The receiver of the operations from 192 is a numeric array. 192 to 229 are the
operations 128 to 165 on it, with three differences: a result of its elements is
a numeric array of the same kind, sorting without a function compares the Numbers,
and 209 and 215 convert the new values as storing them does. The operations that
would change its length, 146, 149, 150 and 154 to 159, have no counterpart.
Registering one of the others also registers its counterpart under the same name,
without `other` and unless that name is registered already.

| Core | Arguments | Result |
| --- | --- | --- |
| 232 | start = 0, end = length | A numeric array over the same bytes, from start to end |
| 233 | list, position = 0 | Undefined, after copying the elements of an array or a numeric array to that position |
| 234 | options? | The Base64 text of a `Uint8Array` |
| 235 | any, ignored | Its text in hexadecimal digits |
| 236 | text, options? | What was read and written, after decoding Base64 into a `Uint8Array` |
| 237 | text | The same for hexadecimal digits |

A numeric array whose bytes were taken away is a type error. An argument of
another type goes to `other`. So does a receiver of 197, 207, 209 or 232 that has
its own class or `constructor`.

The receiver of the operations from 256 is a keyed table, made by a built-in from
105 to 110. An image registers each operation once, for all classes that have it.
Keys are the same when `===` says so or both are NaN, and entries keep the order in
which their keys were added. The four weak classes hold their keys weakly.

| Core | Classes | Arguments | Result |
| --- | --- | --- | --- |
| 256 | `Map`, `WeakMap` | key | Its value, or undefined |
| 257 | `Map`, `WeakMap` | key, value | The table, after adding or replacing the entry |
| 258 | `Set`, `WeakSet` | key | The table, after adding the key |
| 259 | `Map`, `Set`, `WeakMap`, `WeakSet` | key | Whether the table has it |
| 260 | `Map`, `Set`, `WeakMap`, `WeakSet` | key | Whether the table had it, after removing it |
| 261 | `Map`, `Set` | | Undefined, after removing all entries |
| 262 | `Map`, `Set` | | The number of entries. A property to read, not a method |
| 263 | `Map`, `Set` | function, receiver? | Undefined, after calling the function with the value, the key and the table of each entry, also of those added meanwhile |
| 264–266 | `Map`, `Set` | | An iterator over the keys, the values or arrays of both. The key of a `Set` is its value, and its 264 is the same function as 265 |
| 267 | `WeakRef` | | Its object, or undefined once that is gone |
| 268 | `FinalizationRegistry` | object, held value, token? | Undefined. The registry's function gets the held value after the object is gone |
| 269 | `FinalizationRegistry` | token | Whether a registration with that token was removed |
| 270 | | | No method. See below |

A new `Map`, `Set`, `WeakMap` or `WeakSet` adds what its operand's iterator gives: an
array of a key and a value for a map, and a key for a set. Two cases go to the `other`
of 270, which has an empty name. It is called with the table, the operand, undefined,
undefined and whether the table is a map if 257 or 258 was replaced or the table has a
class of its own. It is called with the table, undefined, the open iterator, its last
item and true if that item is another object than a plain array. Without 270 both
cases are type errors.

### Functions of the runner

`METHODS` also gives what only the runner can do for a kind, for the initializer of
its parent. They are no methods of the values:

| Kind | Name | The function |
| --- | --- | --- |
| 20 – 23 | `next` | Advances the iterator that is its receiver and gives `{value, done}` |
| 20 – 23 | `open` | Gives a new iterator of this kind over its receiver, an array, a string, a `Map` or a `Set` |
| 3 | `inherits` | Whether the function that is its receiver has its `prototype` among the parents of the operand |
| 3 | `compile` | Makes a function from source text. Only on hosts that bring a compiler |
| 17 | `kind` | The [kind](#numeric-arrays) of its operand, a numeric array; undefined for any other value |
| 17 | `from`, `of` | Operations 2 and 1 of `NUMERIC_ARRAY` for the constructor that is its receiver |
| 17 | `buffer`, `byteLength`, `byteOffset`, `length` | Reads that of its receiver, a numeric array |
| 49 – 63 | `construct` | Makes a value of this kind when constructed. A new function each time |
| 51 | `fromBase64`, `fromHex` | Operations 5 and 4 of `NUMERIC_ARRAY` |
| 49, 60, 63 | the accessors and methods of `ArrayBuffer`, `DataView` and `SharedArrayBuffer` in ECMAScript | Reads or changes its receiver. An accessor gives its value when called without operands |

### Pattern callouts

A callout in a pattern fails the path being tried:

| Callout | Fails |
|---|---|
| `(?C1)` | when the group closed last is empty |
| `(?C2)` | before the start, and with option bit 1 anywhere but the start |
| `(?C'U<a>-<b>')` | unless the text's own code unit there is from a to b, in decimal. A lone surrogate reads as U+FFFD, so this tells them apart |
| `(?C'G<n>,<m>…')` | when another listed group ends after group n, or is set while group n is not |

## Errors, fibers and tasks

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 64 | `PROTECT` | function, x… | Calls it with the other operands. `[true, result]` or `[false, error]` |
| 268 | `HANDLE_CALL` | function, handler | [Calls the handler](execution.md#errors) before the failing functions end |
| 263 | `FIBER_NEW` | function | A new fiber that has not started |
| 264 | `FIBER_RESUME` | fiber, value | Runs the fiber until it stops. `[0, value]` after a yield, `[1, result]` after a return, `[2, error]` after an error |
| 265 | `FIBER_YIELD` | value | Suspends the running fiber. The value given to its next resume |
| 266 | `FIBER_STATE` | fiber | 0 not started or suspended, 1 running, 2 resuming another fiber, 3 finished |
| 267 | `FIBER_CURRENT` | | The running fiber; undefined outside every fiber |
| 270 | `AWAITABLE_NEW` | | A new open awaitable |
| 271 | `AWAITABLE_SETTLE` | awaitable, value, failed | Settles it with exactly this value, or with this error when *failed* is not 0. 1, or 0 when it was settled before |
| 272 | `AWAITABLE_REACT` | awaitable, function, function, state | Once it is settled, calls the first function with the state and the value, or the second with the state and the error, as a queue item. Undefined |
| 273 | `AWAITABLE_PARENT` | object or null | Sets where the calling module [looks up members](execution.md#awaitables-without-a-parent-object) of awaitables. Undefined |
| 274 | `JOB_ENQUEUE` | function, array | Calls the function with the array's items, as a queue item. Undefined |
| 275 | `TASK_FINISH` | function | When the running async body ends without an error, the function gets the awaitable and the result, and the runner does not settle it. Undefined |
| 291 | `ERROR_TEXT` | function | Adds a function that [describes errors](execution.md#errors-that-nothing-catches) that nothing catches. Undefined |
| 196 | `DELAY` | integer 0–2147483647 | An awaitable that settles with undefined after that many milliseconds |
| 62 | `AWAITABLE_INFO` | value | `[status, value]` of an awaitable, where the status is `"pending"`, `"fulfilled"` or `"rejected"`; undefined for anything else |
| 63 | `TASK_AWAITABLE` | | The awaitable of the async body that is running; undefined outside one |
| 194 | `ASYNC_GET` | record | The value that `ASYNC_RUN` set for this key around the current work; undefined without one |
| 195 | `ASYNC_RUN` | record, value, function, array | Calls the function with the array's items. During the call, and in work it starts, `ASYNC_GET(key)` gives the value |

[Promises and tasks](execution.md#promises-and-tasks) and
[Fibers](execution.md#fibers) give the order in which these run.

## Reflection and collection

These describe the running program. A line is a source line from 1. An image
without source positions has no lines or local names to show.

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 238 | `FRAME_AT` | level, fiber? | `[function, line, kind, calls host]` of the active function that many steps out from the caller; undefined past the outermost. Kind 0 is a host function, 1 code without source positions and 2 code with them |
| 239 | `FUNCTION_INFO` | value | `[source, first line, last line, kind, parameters, captures, name, is initializer]`, with lines −1 for a host function; undefined for anything but a function |
| 240 | `FUNCTION_LINES` | function | An array with the line of each line marker, in code order; undefined for a host function |
| 241 | `CAPTURE` | function, index | `[name, value]` of a captured variable; undefined outside the captures |
| 242 | `SET_CAPTURE` | function, index, value | Stores into a shared captured variable. 1, or 0 when the variable is a copy |
| 243 | `FRAME_LOCAL` | level, index, fiber? | `[name, value]` of a named local in that active function; undefined outside them |
| 244 | `SET_FRAME_LOCAL` | level, index, value, fiber? | Stores into it. 1, or 0 when it cannot be changed |
| 245 | `GC_COLLECT` | | Collects every unreachable value now. Undefined |
| 246 | `GC_COUNT` | | An estimate of the memory in use, in KiB |
| 247 | `GC_AUTOMATIC` | 0 or 1 | Turns automatic collection off or on. The previous setting ¹ |

## Objects with exact operands

These work on one object without converting anything. A key is a string or a
symbol, and a list of arguments is an array without holes. Every "Whether" here
gives 1 or 0.

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 248 | `PROPERTY_GET` | object, key, receiver | The property's value as the receiver sees it |
| 249 | `PROPERTY_SET` | object, key, value, receiver | Whether the value was stored |
| 250 | `PROPERTY_HAS` | object, any key `GET` takes | Whether the object or one of its parents has the property |
| 251 | `PROPERTY_DEFINE` | object, key, descriptor | Whether the property was defined |
| 252 | `PROPERTY_DELETE` | object, key | Whether the property is gone |
| 253 | `PROPERTY_KEYS` | object | An array of every own key, in storage order |
| 254 | `PARENT_SET` | object, object or null | Whether the parent was changed |
| 255 | `EXTENSIONS_PREVENT` | object | Whether the object accepts no more properties |
| 256 | `CALL_THIS` | function, receiver, array | Calls the function. Its result |
| 257 | `CONSTRUCT` | function, array, new target | Constructs an object |
| 258 | `IS_CONSTRUCTOR` | value | Whether `CONSTRUCT` accepts it |
| 261 | `RECEIVER_FUNCTION` | function, context, name, length | A function that runs `function(context, [receiver, …arguments])`. It has the given name and length and cannot be constructed |
| 259 | `EXOTIC_NEW` | methods, state, kind, backing | An object that calls `methods[operation](state, operands…)` for every operation below. Bit 0 of the kind makes it callable and bit 1 constructible |
| 260 | `EXOTIC_STATE` | value | The state of such an object; undefined for any other value |
| 262 | `EXOTIC_REVOKE` | object | Ends its operations. Each later one is an error and calls no method |
| 276 | `STATE_SET` | object, key, name, value, parent? | Gives an ordinary object a hidden state and the class name it reports. The key is an object, compared by identity; a second key is an error. With a parent, `object` is undefined and the result is a new object with that parent and state |
| 277 | `STATE_GET` | value, key | The hidden state; undefined when the value has none under this key |

The methods of `EXOTIC_NEW` are an array in this order:

| Index | Operation | Operands after the state |
| ---: | --- | --- |
| 0 | get | key, receiver |
| 1 | set | key, value, receiver |
| 2 | has | key |
| 3 | own property | key; gives a complete descriptor or undefined |
| 4 | own keys | |
| 5 | define | key, descriptor |
| 6 | delete | key |
| 7 | parent | |
| 8 | set parent | object or null |
| 9 | extensible | |
| 10 | prevent extensions | |
| 11 | call | receiver, array |
| 12 | construct | array, new target |
| 13 | value type | |

## Numbers

The first table takes Numbers only and gives a Number.

| ID | Name | Operands | Result |
| ---: | --- | --- | --- |
| 5 | `FLOOR` | x | The nearest whole number that is not greater |
| 6 | `CEIL` | x | The nearest whole number that is not less |
| 7 | `TRUNC` | x | x without its fraction |
| 8 | `ABS` | x | x without its sign |
| 9 | `SQRT` | x | The square root, correctly rounded |
| 10 | `MINIMUM` | x… | The smallest; NaN when one is NaN; +Infinity without operands |
| 11 | `MAXIMUM` | x… | The largest; NaN when one is NaN; −Infinity without operands |
| 30 | `SIN` | x | Sine, in radians like the others below |
| 31 | `COS` | x | Cosine |
| 33 | `TAN` | x | Tangent |
| 34 | `ASIN` | x | Inverse sine |
| 35 | `ACOS` | x | Inverse cosine |
| 36 | `ATAN` | x | Inverse tangent |
| 37 | `ATAN2` | y, x | The angle of the point (x, y) |
| 38 | `POW` | x, y | x to the power y, as `pow` in IEEE 754: 1 when x is 1, or when x is −1 and y is infinite |
| 39 | `EXP` | x | e to the power x |
| 40 | `LOG` | x | Natural logarithm |
| 41 | `LOG2` | x | Logarithm to base 2 |
| 42 | `LOG10` | x | Logarithm to base 10 |
| 43 | `ROUND` | x | The nearest whole number; a half goes towards +Infinity |
| 44 | `SIGN` | x | 1, −1, or x itself when it is a zero or NaN |
| 45 | `CBRT` | x | The cube root |
| 46 | `HYPOT` | x… | The square root of the sum of the squares; 0 without operands |
| 66 | `ACOSH` | x | Inverse hyperbolic cosine |
| 67 | `ASINH` | x | Inverse hyperbolic sine |
| 68 | `ATANH` | x | Inverse hyperbolic tangent |
| 69 | `CLZ32` | x | The leading zero bits of x as a 32-bit integer |
| 70 | `COSH` | x | Hyperbolic cosine |
| 71 | `EXPM1` | x | e to the power x, minus 1 |
| 72 | `FROUND` | x | x rounded to binary32 |
| 73 | `F16ROUND` | x | x rounded to binary16 |
| 74 | `LOG1P` | x | Natural logarithm of 1 + x |
| 75 | `SINH` | x | Hyperbolic sine |
| 76 | `TANH` | x | Hyperbolic tangent |
| 77 | `IMUL` | x, y | The low 32 bits of the product, as a signed integer |

`FLOOR`, `CEIL`, `TRUNC`, `ABS`, `SQRT`, `MINIMUM`, `MAXIMUM`, `ROUND`, `SIGN`,
`CLZ32`, `FROUND`, `F16ROUND` and `IMUL` have one correct result, and every
runner gives it. The others may differ in the last binary digits between
runners.

| ID | Name | Operands | Result |
| ---: | --- | --- | --- |
| 78 | `RANDOM` | | A random Number from 0 up to but not including 1, with 53 random bits |
| 79 | `IS_FINITE` | value | Whether it is a Number other than NaN and the infinities |
| 80 | `IS_INTEGER` | value | Whether it is a whole Number |
| 81 | `IS_NAN` | value | Whether it is the Number NaN |
| 82 | `IS_SAFE_INTEGER` | value | Whether it is a whole Number from −(2⁵³ − 1) to 2⁵³ − 1 |

## Host functions

[Builtins that need the host](host.md#builtins-that-need-the-host) says what
happens on a host that lacks one.

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 3 | `TODAY` | | Whole days since 1 January 1970, in UTC |
| 18 | `NOW` | | Whole milliseconds since then |
| 25 | `LOCAL_TIME` | seconds since then, part? | `{year, month, day, hour, minute, second, offset}` in the local time zone. The offset is in minutes, positive west of UTC. With a part, only the value of that name; `zone` is the time zone's English name |
| 26 | `RANDOM_ID` | | 32 random hexadecimal digits |
| 53 | `HOST_LOCALE` | | The user's locale as a string |
| 12 | `READ_DATA` | namespace, key, default | The stored value, or the default when there is none. The default is a string or a signed 32-bit integer, and the stored value has the same type |
| 13 | `WRITE_DATA` | namespace, key, value | Stores a string or a signed 32-bit integer. Undefined |
| 1 | `SIGNAL` | value | A record `{value}`. Changing its `value` redraws the interface that read it |
| 4 | `ELEMENT` | tag, properties, children | A record `{tag, props, children}`, one part of an interface |
| 14 | `STYLESHEET` | string | Adds style rules to the interface, after the ones already there. Undefined |
| 27 | `VIEWPORT` | | The size of the shown interface |
| 28 | `BOUNDS` | element name | The place and size of an element on the screen |
| 29 | `FOCUS` | element name, caret? | Moves the keyboard focus to an element, and its text cursor to the caret. Undefined |
| 47 | `DROPPED` | | An array of the files the user just dropped on the window |
| 48 | `MONITOR_BOUNDS` | | The place and size of the screens |
| 49 | `WINDOW_BOUNDS` | x, y, width, height | Moves and sizes the window. Whether it could. Integers: −32768 to 32767 for x and y, 1 to 65535 for the others |
| 50 | `REQUEST_CLOSE` | | Asks the window to close, as its close button does. Whether it could |
| 51 | `CLOSE` | | Closes the window without asking. Whether it could |
| 52 | `UI_CAPABILITIES` | | `{bounds, viewport, focus}`, three Booleans |
| 54 | `QUERY_SELECTOR` | selector | The first matching HTML element |
| 55 | `ELEMENT_BY_ID` | id | The HTML element with that ID |
| 56 | `DOCUMENT` | | The HTML document |
| 87 | `DOM_PARSER` | | An HTML parser object |
| 88 | `PARSE_HTML_UNSAFE` | string | An HTML document from the text, with no cleaning |
| 89 | `C_STREAM` | stream, byte | Stream 1 (output) and 2 (error) write the byte and return it; byte −1 flushes and gives 0. Stream 0 ignores the operand and reads a byte, or −1 at the end |
| 90 | `C_CLOCK` | | Processor time used, in microseconds; −1 when unknown |
| 91 | `C_TERMINATE` | status, mode | Ends the process: mode 0 like C's `exit`, 1 like `_Exit`, 2 like `abort` |
| 92 | `C_ENVIRONMENT` | name | The environment variable as a string; undefined without one |
| 93 | `C_SYSTEM` | command or null | Runs the command in the system shell. Its status, or −1 without a shell. With null, nonzero when there is a shell |

### Locale data

`LOCALE` gives a language module the host's locale data. Tags are BCP 47
language tags. An operand that the data rejects, such as a malformed tag, gives
undefined; an operand of the wrong type is an error. So is every operation but
0 and 5 on a host without locale data.

| No. | Operands | Result |
| ---: | --- | --- |
| 0 | | The host's own object for formatting, where the host has one, as a browser does; else undefined |
| 1 | text, language?, script?, region?, array of keys and types? | The canonical tag, with those parts replaced |
| 2 | tag, part | A part of the tag: 0 the tag without keys, 1 language, 2 script, 3 region, or the type of a key such as `"nu"`. Undefined without one |
| 3 | tag, 0 or 1 | The tag with its likely parts removed (0) or added (1) |
| 4 | tag | The tag without keys, or the nearest parent of it, that has data; undefined without one |
| 5 | tag? | `[tag, digits, calendar]`: the defaults of the locale, or of the host |
| 6 | kind | Every code in code unit order: 0 calendars, 1 collations, 2 currencies, 3 time zones, 4 digits |
| 7 | currency | The number of digits after its decimal separator |
| 8 | zone? | The canonical name of the time zone, or of the host's |
| 9 | tag, number skeleton, value, value? | Formatted text of a number or a range |
| 10 | tag, date skeleton | The locale's date pattern with those fields |
| 11 | tag, date, time | The date pattern of a style from 0 (full) to 3 (short), or −1 for none |
| 12 | date pattern | Its skeleton |
| 13 | tag, date pattern, zone, milliseconds | Formatted text of a date |
| 14 | tag, date skeleton, zone, milliseconds, milliseconds | Formatted text of a range of dates |
| 15 | tag, kind, width, array of strings | Formatted text of a list: 0 and, 1 or, 2 units |
| 16 | tag, width, unit, amount, 0 or 1 | Formatted text of a relative time. Units go from 0 (years) through quarters, months, weeks, days, hours and minutes to 7 (seconds). 1 allows words such as "tomorrow" |
| 17 | tag, kind, number skeleton, value, value? | The plural form of the number or range: kind 0 cardinal, 1 ordinal |
| 18 | tag, kind | An array of the forms that 17 can give |
| 19 | tag, kind, code, width, 0 or 1 | The name of a region (0), script (1), language (2), calendar (3), currency (4) or date field (5). 1 selects the standard form of a language's name |
| 20 | tag, string, string, strength, digits, first case, punctuation | The order as −1, 0 or 1. Strength: 0 letters, 1 accents, 2 case, 3 letters and case. Digits: 1 compares them as numbers. First case: 0 none, 1 upper, 2 lower. Punctuation: 1 skips it. −1 keeps the locale's rule for each |
| 21 | tag, kind, string, index | `[start, end, word]` around the index: 0 characters, 1 words, 2 sentences. `word` is 1 for letters or digits. Undefined outside the string |
| 22 | form, string | The normal form: 0 NFC, 1 NFD, 2 NFKC, 3 NFKD |

Skeletons and patterns are those of Unicode's locale data. Those that a host gives
may begin with quoted text whose first character is U+0002. It is the host's own
note, not part of the format, so pass it on with the rest. A number is a Number, or
a string of decimal digits. A width is 0 (wide), 1 (short) or 2 (narrow).

Formatted text is `[string, runs]`. Runs hold three numbers for each part of the
string, in order: its end, its field and its side of a range (0 both, 1 start,
2 end). Fields are 0 literal, 1 integer, 2 fraction, 3 decimal separator,
4 exponent symbol, 5 exponent sign, 6 exponent, 7 grouping separator,
8 currency, 9 percent, 10 per mille, 11 sign, 12 unit, 13 compact,
14 approximately, 15 plus sign, 16 infinity, 17 not a number, 18 list element,
19 era, 20 year, 21 month, 22 day, 23 weekday, 24 hour, 25 minute, 26 second,
27 fraction of a second, 28 part of the day, 29 time zone, 30 related year and
31 year name.

## ECMAScript compatibility

Each builtin below behaves as the named function of
[ECMA-262](https://tc39.es/ecma262/), or of the ECMA-402 or TC39 proposal text
that defines it, called with the same arguments and no receiver. They convert
operands and call user code where that text says so.
[JavaScript operators](image.md#typed-compatibility-intrinsics) are separate
operations.

| ID | Name | Behaves as |
| ---: | --- | --- |
| 32 | `NUMBER` | `Number(…)` |
| 83 | `PARSE_FLOAT` | `parseFloat` |
| 84 | `PARSE_INT` | `parseInt` |
| 85 | `ARRAY_FROM` | `Array.from` |
| 86 | `ARRAY_OF` | `Array.of` |
| 103 | `GET_PROTOTYPE_OF` | `Object.getPrototypeOf` |
| 105 | `MAP` | `new Map(…)` |
| 106 | `SET` | `new Set(…)` |
| 107 | `WEAK_MAP` | `new WeakMap(…)` |
| 108 | `WEAK_SET` | `new WeakSet(…)` |
| 109 | `WEAK_REF` | `new WeakRef(…)` |
| 110 | `FINALIZATION_REGISTRY` | `new FinalizationRegistry(…)` |
| 112 | `ARRAY` | `Array(…)` |
| 118 | `ERROR` | `Error(…)` |
| 119 | `EVAL_ERROR` | `EvalError(…)` |
| 120 | `RANGE_ERROR` | `RangeError(…)` |
| 121 | `REFERENCE_ERROR` | `ReferenceError(…)` |
| 122 | `SYNTAX_ERROR` | `SyntaxError(…)` |
| 123 | `TYPE_ERROR` | `TypeError(…)` |
| 124 | `URI_ERROR` | `URIError(…)` |
| 125 | `AGGREGATE_ERROR` | `AggregateError(…)` |
| 126 | `SUPPRESSED_ERROR` | `SuppressedError(…)` |
| 132 | `OBJECT_SYMBOLS` | `Object.getOwnPropertySymbols` |
| 136 | `OBJECT_VALUES` | `Object.values` |
| 137 | `OBJECT_NAMES` | `Object.getOwnPropertyNames` |
| 138 | `OBJECT_ENTRIES` | `Object.entries` |
| 21 | `OBJECT_KEYS` | `Object.keys` |
| 142 | `OBJECT_GROUP_BY` | `Object.groupBy` |
| 143 | `OBJECT_ASSIGN` | `Object.assign` |
| 144 | `OBJECT` | `Object(…)` |
| 145 | `OBJECT_DESCRIPTOR` | `Object.getOwnPropertyDescriptor` |
| 146 | `OBJECT_DESCRIPTORS` | `Object.getOwnPropertyDescriptors` |
| 147 | `OBJECT_CREATE` | `Object.create` |
| 148 | `OBJECT_DEFINE` | `Object.defineProperty` |
| 149 | `OBJECT_DEFINE_MANY` | `Object.defineProperties` |
| 150 | `OBJECT_FREEZE` | `Object.freeze` |
| 151 | `OBJECT_SEAL` | `Object.seal` |
| 152 | `OBJECT_PREVENT` | `Object.preventExtensions` |
| 153 | `OBJECT_EXTENSIBLE` | `Object.isExtensible` |
| 154 | `OBJECT_FROZEN` | `Object.isFrozen` |
| 155 | `OBJECT_SEALED` | `Object.isSealed` |
| 156 | `OBJECT_SET_PROTOTYPE` | `Object.setPrototypeOf` |
| 174 | `ATOMICS` | Gives the `Atomics` object; takes no operands |
| 177 | `BOOLEAN` | `Boolean(…)` |
| 178 | `GLOBAL_NAN` | `isNaN`, which converts its operand |
| 179 | `GLOBAL_FINITE` | `isFinite`, which converts its operand |
| 180 | `ENCODE_URI` | `encodeURI` |
| 181 | `ENCODE_COMPONENT` | `encodeURIComponent` |
| 182 | `DECODE_URI` | `decodeURI` |
| 183 | `DECODE_COMPONENT` | `decodeURIComponent` |
| 188 | `STRING_RAW` | `String.raw` |

These have no function of their own in JavaScript. A JavaScript frontend emits
them for a part of the language.

| ID | Name | Operands | Result and effects |
| ---: | --- | --- | --- |
| 19 | `TYPE_NAME` | value | The result of `typeof` as a string |
| 20 | `IS_ARRAY` | value | `Array.isArray` for the language's arrays |
| 104 | `PROTOTYPE` | name or kind, value… | With a Number, the [parent of that kind of value](execution.md#parents) in the current realm, or null when the image has no record for it. With a name, the prototype object of a builtin class, such as `"Array"`. `"PropertyKey"` converts a value to a property key, `"ClassPrototype"` gives the prototype object that a class extending the given one inherits from, and `"ShadowRealm"` links two realms for the proposal of that name |
| 117 | `PRIVATE_RECEIVER` | value | Undefined. A TypeError when the object cannot hold private fields |
| 127 | `IS_ERROR` | value, class? | Whether the value is an error, or one made by that error class |
| 131 | `WELL_KNOWN_SYMBOL` | name | The symbol, such as `Symbol.iterator` for `"iterator"` |
| 133 | `JSX_BINDING` | function, value | A property of an interface element that is computed again when a signal changes |
| 134 | `ITERATOR_OPEN` | value | The iterator that the value's `Symbol.iterator` method gives, or the value itself when it has none. An error unless that is an object |
| 169 | `DELETE` | object, key | The `delete` operator |
| 184 | `BOXED_IS` | value, kind | Whether the value is an object that wraps a string (kind 2), number (32), big integer (114), symbol (128) or boolean (177). It reads the wrapped value itself, so no property or prototype changes the result. Any other kind is an error |
| 185 | `FUNCTION_WRAP` | closure, receiver?, new target?, mode | A function with JavaScript's `this`, `new.target` and `arguments`. The [mode](image.md#typed-compatibility-intrinsics) selects the arguments object |
| 189 | `TEMPLATE_OBJECT` | array, array | The strings of a tagged template: cooked and raw |
| 191 | `CREATE_REALM` | | A separate set of builtin objects |
| 192 | `DYNAMIC_IMPORT` | importing module, specifier, options | A promise of the namespace of the module that the specifier names for the importing one, which is given by index or name. It is rejected for a module that is not in the image |
| 193 | `FOR_IN_KEYS` | value | The keys that `for…in` visits, in order |

## Retired numbers

These 64 slots once held functions that now live in language modules. A reader
rejects them: 15 to 17, 23, 24, 58 to 61, 94 to 102, 111, 113, 130, 135, 139 to 141,
157 to 168, 170 to 173, 175, 176, 186, 187, 190, 197 to 205, 207 to 210, 212, 219, 221, 224 and 226.
