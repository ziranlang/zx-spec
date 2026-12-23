# How a ZX program runs

This chapter says what every runner does with a verified image: the order in
which things happen, what an error does, and when a program ends. The
[instruction rules](image.md#types-storage-and-control-flow) define each
operation, [Builtin functions](builtins.md) defines the functions it can call,
and [Host interface](host.md) defines what the program gets from outside.

`python3 tests/run.py --runner 'COMMAND {}'` runs programs with known results
through one runner. Each rule marked **R** has at least one such program.

## Order of a run

1. Read and verify the whole image. No guest code runs before this ends.
2. Resolve every import against the host. A missing one stops the run here.
3. Create every module's slots. An `i32`, `i64`, `f32` or `f64` slot starts at
   zero and a `dyn` slot at undefined. **R**
4. Run each module's initializer once, in table order. **R**
5. Call the entry, if the image has one. The entry is a slot of the root module.
   With a program entry, call the function in it with no arguments. With only a
   view entry, call it the same way when it holds a function; its result, or the
   value itself, is the root of the interface.
6. Run pending work until none is left.

A run that reaches the end of step 6 ends normally. An error that nothing
catches ends the run at once, without starting more pending work, and so does a
trap. A command-line runner exits with zero after a normal end and with another
status otherwise. **R**

An image with neither entry is a library. Its host runs steps 1 to 4 and then
calls the exports it needs.

## Values

A `dyn` value is one of these. The storage category is what the builtin
[VALUE_TYPE](builtins.md#identity-calls-and-storage) returns.

| Category | Value | From a typed value by `box` |
| ---: | --- | --- |
| 0 | undefined | |
| 1 | Number, an IEEE binary64 | `f64`; `f32` widened exactly; `i32` as its **unsigned** value |
| 2 | Boolean | `bool` |
| 3 | string: UTF-16 units, or bytes when marked as a byte string | `text`, `bytes` |
| 4 | array | |
| 5 | object: a record with ordered keys | |
| 6 | function | `fn` |
| 7 | null | |
| 9 | host object, such as an awaitable | |

Categories 8 (cell) and 10 to 15 never reach a program as a value. An `i64`
cannot be boxed. Boxing −1 as an `i32` gives 4294967295; a frontend with signed
integers converts to `f64` with mode 3 first. **R**

Records keep their keys in one order everywhere: array-index keys ascending,
then the other string keys as they were first added. **R**

Passing a `dyn` value where a typed parameter is declared checks it. An `i32`
accepts a Number that is a whole number from 0 to 4294967295. An `f64` accepts
any Number, an `f32` any Number and rounds it, and the other types accept their
own category only. Anything else is an error at the call.

## Lazy members

A function record may name one lazy member: a key, an initializer and the
property's flags ([Encoding](image.md#encoding)). Every closure of that record
has the property from its creation. Its value is computed by calling the
initializer with the closure, at most once per closure, when the first of these
touches the closure:

- reading the key, also through a parent chain or by checking whether it is there;
- listing the closure's own keys, or asking for the key's descriptor;
- defining, assigning or deleting the key;
- freezing, sealing or preventing extensions of the closure.

The result is stored as an ordinary own property with the record's flags, and
from then on the property is ordinary: deleting it removes it for good. In the
closure's own keys it comes after the properties the closure had when it was
created and before those added later.

If the initializer throws, nothing is stored and the operation that touched the
closure throws the same value; the next one calls the initializer again. An
initializer that touches the same key of the same closure before it returns is
an error. A runner calls no initializer for any other operation, and an image
without lazy members behaves exactly as before. **R**

## Parents

A value can have a parent, where a read, a write or a check for a key goes on
when the value itself does not have the key. A program gives one value a parent
with `PARENT_SET`. For values without one of their own, an image names a function
that makes the parent of their whole kind:

| Kind | Values |
| --- | --- |
| 1 | Records |
| 2 | Arrays |
| 3 | Functions, also those that construct |
| 4 | Functions with the result async |
| 7 | Booleans |
| 8 | Numbers |
| 9 | Strings |
| 10 | Big integers |
| 11 | Symbols |
| 12 | Awaitables |
| 20 – 23 | Iterators that the runner makes for an array (20), a string (21), a map (22) and a set (23) |
| 32 – 37 | Keyed tables, by the number of the function that makes them less 73: 105 (`MAP`) to 110 |
| 49 – 63 | Buffers and numeric arrays, by their kind in `NUMERIC_ARRAY` plus 48 |
| 64 – 72 | Errors that the runner throws itself, by the number of their class less 54: 118 (`ERROR`) to 126 |
| 128 – 32767 | Instances of a class of the program, which numbers its classes itself |

The runner gives no value the kinds 5, 6 and 13 to 17. They are parents that
others share, and that compiled code gives its own values: of generator functions
(5) and async generator functions (6), of iterators (13), async iterators (14),
generators (15) and async generators (16), and of all numeric arrays (17).

A class has a kind only when the program makes it once; its base is the kind of the
class it extends, or of records, and its initializer gives the object that the
class shares with its instances. Any other instance gets its parent with
`PARENT_SET`. `INSTANCE` gives a record its class.

A kind without a record in the image has no parent: a key that the value does
not have is undefined when read and absent when checked, and a write adds it
where the value can hold it. An image that names no parents therefore has none.

The initializer is called with the kind as a Number and returns the parent, an
object. The runner then gives that object the parent of the record's base kind,
which it makes first if needed, or none without a base. The initializer runs at
most once per kind and realm, when the first of these needs the parent:

- a read, a write or a check that comes to the parent with a key in the record's
  names, with the name of a method that the image has
  [registered](builtins.md#methods-of-plain-values) for the kind, or with a symbol;
- asking for the parent, for example with operation 7 or `PROTOTYPE`, listing
  keys through the parents, or following them to compare objects.

Any other text key passes over a parent that does not exist yet and goes on at
the parent of its base kind by the same rule, without making the first. A key
added later to the parent of records is thus found through an array whose own
parent was never needed. The names must hold every own text key that the
initializer gives the parent, except registered methods; another one is an error. Defining, deleting and
listing a value's own keys never need the parent.

From then on the parent is an ordinary object. Changes to it are seen by every
value of the kind in that realm that has no parent of its own. Its parent can be
changed like that of any object, except that a parent without a base keeps
having none: `PARENT_SET` gives 0 for it.

If the initializer throws, nothing is stored and the operation throws the same
value; the next one calls the initializer again. An initializer that needs the
parent it is making is an error. It can use operations on own keys, such as
`PROPERTY_DEFINE`, and the parent of any other kind. `OBJECT` can wrap a plain value
whose parent is being made, for an initializer that gives such an object as the parent.

A parent can hold the functions of [`METHODS`](builtins.md#methods-of-plain-values).
A method that the image registers after the parent was made is added to it when it
has no such key yet. **R**

## Calls

Operands are evaluated before the instruction that uses them, in the order the
instructions appear. Edge arguments are assigned together, so an edge can swap
two parameters. **R**

A call through `CALL` packs its arguments. For a positional target, missing
arguments are undefined and extra ones are dropped. A packed target sees the
exact count through `argument.get` and `argument.rest`. **R**

Up to 4,000 calls can be active at a time in one execution. The next one throws a
`RangeError` with the message `stack overflow (function call depth exceeded)`.
A runner whose host has less stack than that reports the same error earlier; it
never crashes and never lets the overflow pass unnoticed. **R**

## Errors

An error carries one `dyn` value. `throw` raises its operand. An operation that
fails raises an error of its own: a wrong operand of a builtin, a failed
`unbox`, integer division by zero, a float outside the range of its integer
type, too many active calls, or a full shadow stack. Both kinds are caught the
same way. **R**

The value of an operation's own error is an object with the string properties
`name` and `message`, or a string. Which of the two is
[not yet the same in every runner](audit.md#known-differences-between-runners),
so a program can show it but must not depend on its form. Its text is free too,
except where this specification quotes one.

An error leaves each active function until something catches it. These do:

| Operation | What it does |
| --- | --- |
| `TRY(body, catch, finally)` | Calls `body()`. After an error, calls `catch(error)` when `catch` is a function; otherwise the error continues. Then calls `finally()` when it is a function, on every path. Its result is ignored, but an error from it replaces the outcome before it. **R** |
| `PROTECT(body, x…)` | Calls `body(x…)` and returns `[true, result]` or `[false, error]`. |
| `HANDLE_CALL(body, handler)` | Like `PROTECT`, but calls `handler(error)` first, while the failing functions are still active, and returns `[false, handlerResult]`. **R** |
| An async body | An error in it fails the body's awaitable. An error in a reaction or a queued call is one that nothing handles. |
| `FIBER_RESUME` | An error that leaves a fiber's body finishes the fiber and returns `[2, error]`. **R** |

`TRY` returns `[tag, value, mark]`, where `mark` is the Number 2052674642
(`0x7a595452`). Tag 0 means that the body returned `value`, and tag 5 that
`catch` did. A body or `catch` that itself returns such an array has it passed
on unchanged. Frontends use that to carry a `return` (tag 2), `break` (3) or
`continue` (4) out of the protected code. **R**

The shadow stack returns to its level at the `TRY` before `catch` runs. Changes
to slots, cells, objects and memory that happened before the error stay.

### Errors that nothing catches

An error that leaves the program, or that an awaitable keeps and nothing asks for,
is reported by the runner. Only the program knows how its language writes such a
value. `ERROR_TEXT(function)` adds a function that does: the runner calls the
added functions with the value, in the order they were added, and reports the
first text that one returns. Any other result, or an error inside the function,
means that it does not know the value. When none of them knows it, the runner uses
its own words. The functions run at most once per error, after every `finally`,
and may end the program. **R**

## Traps

A trap ends the program. There is one cause: a load, a store or a bulk memory
operation that touches a byte outside linear memory. Its text is
`trap: memory access out of range`. **R**

No guest code runs after a trap. It does not call a `catch` or `finally`
function or a `HANDLE_CALL` handler, reject a promise, or finish a fiber. The
same program instance refuses every later call from its host. **R** The host
itself goes on and can start the program again from its image.

A trap happens at the access. Output from before it stays, and none from after
it appears. A runner may leave out a load whose result is never used, together
with its trap.

Checking has to be cheap enough to leave on. An interpreter compares the
address with the current size. Compiled code on a 64-bit host can reserve the
whole 4 GiB range and let the processor report the fault, which costs nothing
per access. A runner may offer an **unchecked** mode for a host where neither is
possible or wanted. It says so, and in that mode an access outside memory has no
defined result.

Ziran's own runners check in the interpreter on every host, in the browser and
in compiled code on 64-bit Linux, Android and Windows. Compiled code for 32-bit
hosts is unchecked.

## Linear memory

The [memory rules](image.md#numeric-and-memory-rules) define the operations.
These points complete them.

- The size is a multiple of 65,536 bytes. It starts at zero, grows when an
  allocation needs it, and never shrinks. New bytes are zero.
- An address from `alloc` or `zeroed` is a multiple of 8 and at least 16. Beyond
  that its value is not defined, and neither are the bytes that `alloc` returns.
- `alloc`, `resize`, `zeroed` and `utf8` return 0 when memory cannot grow far
  enough. That is not an error. A failed `resize` keeps the old block. **R**
- A count of zero touches nothing, so it is valid at any address. **R**
- An access inside the memory but outside a live block is not detected. It reads
  or changes whatever is there.
- `enter` and `leave` move the shadow stack, which has 1 MiB for the main
  execution and 64 KiB for each fiber. A frame that does not fit is an error.

## Promises and tasks

A call to a function with convention 3 starts its body at once, in the caller's
turn, and returns a promise. The body runs until its first `AWAIT`. **R**

`AWAIT` always suspends the body, even for a settled promise or a value that is
not a promise. The caller continues. **R**

One queue holds the bodies and callbacks that are ready to continue:

- Work joins the end when it becomes ready and leaves from the front, one item
  at a time. Nothing else runs in the middle of an item. **R**
- When a promise settles, its waiters join in the order in which they were
  registered.
- `DELAY(ms)` returns a promise that settles once the time has passed. Delays
  settle by deadline, and equal deadlines in the order of registration. The
  queue is emptied between two delays. A program that settles the promise itself
  ends the delay; it is no longer pending work. **R**

Pending work is anything in the queue, an unfinished delay, a suspended body or
an operation the host has not finished. A callback registered on a promise that
nothing can settle is not pending work and does not keep the program running.

Outside an async body, `AWAIT` gives the value of a settled promise, or a value
that is not a promise, without suspending anything. A pending promise there is
an error, and so is any `AWAIT` inside a fiber. A frontend with a top-level
`await` makes its initializer start an async body instead. **R**

A run whose entry returned a promise ends with that promise's error when it is
rejected. Another rejection that nothing handles does not end the run; a host
may report it.

An awaitable is a result that arrives later, such as the one an async function
returns. `AWAITABLE_NEW` makes one that only `AWAITABLE_SETTLE` settles, with the
value as it is: an awaitable or any other object inside stays what it is. A
second attempt changes nothing. `AWAITABLE_REACT` puts its call in the queue when
the awaitable settles, or at once when it is settled already, and counts as
handling an error. `JOB_ENQUEUE` puts any call in the queue. An error that such a
call throws is an error that nothing handles. **R**

`TASK_FINISH(function)` applies to the async body that is running; outside one it
is an error. When the body returns, the function runs in the same queue item with
the body's awaitable and its result, and decides when and how to settle it. If the
function throws, the awaitable fails with that error. When the body throws, its
awaitable fails without the function. **R**

### Awaitables without a parent object

An awaitable has no parent object of its own unless a program sets one. Its
members are looked up on the object that the running module gave to
`AWAITABLE_PARENT`. If that module gave none, the module that called it decides,
and so on outward. If none of them gave one, the object that applied in the same
way where the awaitable was made is used; for the awaitable of an async function
that search starts with the function's own module. Null means that there are no
members and ends the search. So each language sees every awaitable with its own
members. **R**

## Fibers

`FIBER_NEW(function)` makes a fiber; nothing runs yet. `FIBER_RESUME(fiber,
value)` runs it until it yields, returns or throws, and returns `[0, value]`,
`[1, result]` or `[2, error]`. The first resume passes its value as the
function's argument; later ones make it the result of the `FIBER_YIELD` that
suspended the fiber. **R**

A fiber has its own 4,000 active calls and shadow stack. It shares slots, cells,
memory and the promise queue. Resuming a fiber that is running, that is resuming
another or that has finished is an error.

## Collection

A runner frees unreachable values at times it chooses. A program can observe
that only through weak references, finalization callbacks and the `GC_*`
builtins, and must not depend on when it happens. Values reachable from slots,
active functions, cells, live memory entries, pending work and host callbacks
stay.

## Limits

These are the limits of the reference runners. Another runner may set its own,
but reports what it cannot do as an error, never as a wrong result.

| Limit | Value |
| --- | ---: |
| Active calls in one execution | 4,000 |
| Linear memory | 4 GiB − 64 KiB |
| Largest single allocation | 2 GiB |
| Shadow stack, main execution | 1 MiB |
| Shadow stack, each fiber | 64 KiB |
| Units in one string | 2,147,483,647 |
| `DELAY` | 2,147,483,647 ms |
| Image | 4 GiB − 1 byte |

## Numbers as text

`PRINT` and `STRING` write a Number in the shortest decimal form that reads back
to the same value, laid out as ECMA-262's `Number::toString` with radix 10. Both
zeros print as `0`, and the special values as `NaN`, `Infinity` and `-Infinity`.
**R**

## What must match between runners

Two runners agree when the same image, input and host answers give the same
output, results, errors caught, order of effects and ending. Speed, memory use,
the text of uncaught error reports, the values of addresses and `VALUE_ID`, and
the time of collection may differ.
