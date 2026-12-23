# Host interface

An image cannot reach outside itself except through the host. This chapter lists
everything that crosses that line: how a host starts an image, the operations an
image can import, and the builtins that ask the host for something.

## Starting an image

The [Entry record](image.md#encoding) decides which starts are possible.

| Entry record | Kind | The host does |
| --- | --- | --- |
| `program` set | Program | Calls the function in that root slot with no arguments, then finishes the pending work |
| only `view` set | Interface | Calls the function in that root slot with no arguments, or takes the slot's value, and shows the result. It redraws when a signal changes |
| both set | Either | A host with a screen starts the view after the program function returns; one without runs the program only |
| neither | Library | Loads the modules and calls exports by name |

A host that cannot show an interface refuses an image with only a view before
running any of it, and says why.

Calling an export runs the initializers first if they have not run. It finds the
name among the root module's exports. A function is called with the given values;
any other export is returned as it is and accepts no arguments. The result, or
the value of the promise it returns, goes back to the caller.

**Launch arguments** are not part of the image or the entry call. A command-line
host gives them to its command-line service, and a program that wants them
imports that service. The same holds for the environment, files, the clock and
the network.

## Imports

An import names an interface, an operation, an ABI version and a signature. All
current ones use version `1` and the packed signature `(dyn) → dyn`
(convention 1). `host.bind` turns an import into an ordinary function value.

| Interface | Operand | Result |
| --- | --- | --- |
| `zx.native` | Any arguments | Any value. The operation is `package.function`, such as `sqlite.open`, and belongs to the native part of that package |
| `zx.service` | One string, the request | A string, or undefined when the service has no answer |
| `zx.value-service` | One value | One value |
| `zx.android-service` | As `zx.service` | As `zx.service`. Required on Android, optional elsewhere |
| `zx.android-value-service` | As `zx.value-service` | As `zx.value-service`. Required on Android, optional elsewhere |

**Binding.** The host resolves each import before the first initializer runs. It
compares the interface, the operation, the version and the signature exactly. A
host never finds out whether an operation exists by calling it. The rules for a
missing one are:

- `zx.native` stops the start with an error that names the package and the
  operation.
- `zx.service` and `zx.value-service` do the same on a host that knows all its
  services before the start. Another host starts the program, and the call gives
  undefined.
- The `zx.android-…` forms stop the start on Android. Elsewhere a missing one
  gives undefined for the call.

**One name, one owner.** Two imports of the same operation are invalid, even when
one is an Android form. A service's name is exact text; case matters.

**A declaration grants nothing.** The host decides what a program may use, and
can refuse an operation that it has. The image cannot tell a refusal from an
absence, except by the error or value that the operation's own package documents.

**Calls.** A host operation can take time, call back into the program, throw, or
return a promise. The program is on hold until it returns, so a slow operation
returns a promise. A host calls back only between two items of the
[queue](execution.md#promises-and-tasks) or during a call that the program itself
made. After the program has ended or trapped it calls nothing.

**Host objects.** A value of category 9 belongs to the host. A program can keep
it, compare it and pass it back. The operation that receives it checks that it
is of the right kind and still open. The host closes what is left when the
program ends.

## Builtins that need the host

These [builtins](builtins.md) reach the host without an import. A host that lacks
one answers as shown; it does not refuse the image.

| Builtins | Host provides | Without it |
| --- | --- | --- |
| `PRINT`, `C_STREAM` | Standard output, as UTF-8 | Output is always available |
| `NOW`, `TODAY`, `DELAY`, `LOCAL_TIME` | A clock and the local time zone | Always available |
| `HOST_LOCALE` | The user's locale | Empty string |
| `RANDOM`, `RANDOM_ID` | Unpredictable bytes | Error |
| `READ_DATA`, `WRITE_DATA` | A store for small values, one per application | Error |
| `VIEWPORT`, `BOUNDS`, `FOCUS` | The shown interface | Error; `UI_CAPABILITIES` tells in advance |
| `MONITOR_BOUNDS` | Screen sizes | Undefined |
| `WINDOW_BOUNDS`, `REQUEST_CLOSE`, `CLOSE` | A window | `false` |
| `DROPPED` | Files dropped on the window | Empty array |
| `DOCUMENT` | An HTML document | Undefined |
| `QUERY_SELECTOR`, `ELEMENT_BY_ID`, `DOM_PARSER`, `PARSE_HTML_UNSAFE` | An HTML document | Error |
| `C_ENVIRONMENT`, `C_SYSTEM`, `C_TERMINATE` | A process | Undefined, −1, error |

**Is there a page?** The import `html.document` gives the same document. Called with
the operand `true` it gives the document only if the program shows a page: always in a
browser's page, elsewhere for a program with a view. Otherwise it gives undefined, also on
a host that has no HTML documents. A host from before this rule ignores the operand and
gives the document, or stops the start if it has none. Compilers use this for code that
asks where it runs, such as `typeof window`.

**Limit.** An app compiled to a native program has no HTML document yet, so it gives
undefined there even while it shows a window. A browser's worker shows no page either.
JavaScript's `self` follows the page as well, so for now it is missing in a worker.

## Ending

The host closes the services and frees the program after its last pending work.
It passes on an exit status that a service set. A trap or an uncaught error is
reported once, with the error's text and, where the image has source positions,
the active functions.
