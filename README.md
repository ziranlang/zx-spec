# ZX01 specification and standalone reader

Start with [Open a ZX01 file, one step at a time](docs/guide.md): a real
128-byte file, original accessible diagrams, annotated layout, arithmetic example
and glossary. [Compare ZX01 with Dis, Uxn, Wasm, the JVM and Lua](docs/compare.md)
using the same two numbers. Continue to the [canonical specification](docs/image.md) and its chapters:
[how a program runs](docs/execution.md), [builtin functions](docs/builtins.md),
[value trees](docs/value-tree.md),
the [host interface](docs/host.md) and [canonical images](docs/encoding.md).
Look things up in the [opcode and exact algorithm reference](docs/reference.md)
or the [completeness audit](docs/audit.md). Website consumers use the self-contained
[source/build contract](docs/integration.md) and its JSON manifest.

```sh
make -j1 reader
make -j1 check-reader
```

The reader build requires Python 3.9 or newer and its standard library. It
regenerates indexes and binary examples from the canonical inputs; check-reader
also builds the C99 checker and rejects stale sources, broken local navigation,
invalid SVG structure and example disagreement. It requires no SDK or network.

The [self-contained web reader](web/README.md) adds byte stepping, searchable
navigation and opcodes, and print controls for A4, A5 and A5 booklets on A4.
Its source and pinned build dependencies live in `web/`; generated pages,
PDFs and preview images live under ignored `build/web/`. Rendering uses the
existing shared print module supplied explicitly at build time.

This package contains the evolving ZX01 specification, its canonical C99 wire
headers and an independently buildable conformance CLI. It uses the exact files
consumed by the SDK; there is no copied opcode schema or alternate image format.

This repository owns the specification, headers, validator and fixtures. SDK
consumers pin an exact Git revision. Run these commands from this repository's
root with a C99 compiler, Make and Python 3 installed.

```sh
make -j1
./build/zx01-check --help
./build/zx01-check application.zx
make -j1 check
python3 tests/run.py --runner 'ziran-run {}'
python3 tests/canonical.py application.zx
```

`tests/run.py` runs small programs with known results through any runner that
starts an image from the command line and shows its exit status.
`tests/canonical.py` lists where an image departs from the
[canonical form](docs/encoding.md), and `--same` tells whether two images hold
the same program.

The CLI build requires only Make and a C99 compiler with the standard C library.
The conformance suite additionally needs Python 3 and its standard library.
Neither requires Ziran, its compiler or engine, Node, npm, a provider, a generated
reader, `libzx.a`, a network connection or a production build. `CC`, `CPPFLAGS`,
`CFLAGS`, `LDFLAGS` and `PYTHON` can be set on the Make command line.

The four standalone tools use [FTLC](https://github.com/rysana-os/ftlc) with
one worker if installed, otherwise `cc`. An explicit `CC` takes precedence.
Custom flags leave compiler selection with `cc` unless you set `CC` too.
Use `make -B CC=gcc check` to rebuild with GCC. Linux sanitizer verification uses:

```sh
make clean
make -j1 check CFLAGS='-std=c99 -pedantic-errors -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie' LDFLAGS='-fsanitize=address,undefined -no-pie'
```

To check existing real encoder output without compiling or executing it:

```sh
python3 tests/conformance.py --reader build/zx01-check --oracle build/zx01-ssa-oracle --saved-image /absolute/path/to/application.zx
```

Each of the six `tests/*_fixtures.py` CLIs can also compare the same bytes with
an explicitly supplied production inspector, without discovering an SDK from
its file location:

```sh
python3 tests/signature_fixtures.py --production /absolute/path/to/ziran-compile
```

The corresponding Python API is `check(executable, work, production=None)`.
When supplied, `production` must be an absolute `pathlib.Path` to the compiler
executable. The default runs only the independent reader. Both modes inspect
fixtures without executing guest instructions. Linked SDK consumers must pass
their compiler path explicitly.

The JSON report includes fixture counts, an optional export inventory digest
and SHA256/layout of each supplied saved image. Fixtures are binary files written
directly by the existing generators into a temporary directory. Add
`--fixtures /absolute/path/to/new-corpus` to retain the binary files and a manifest
of their exact hashes, case names and expected acceptance. They cover valid
and malformed revision 1/2 descriptors and exports, SSA/CFG availability and
dominance, import declarations, memory operand types, callable signatures,
direct calls, closures, argument packs, compatibility intrinsic frames and exact
result proofs, plus the specification's
reference vector and malformed containers. The graph oracle checks 15,349 small
graphs and a 10,000-block chain. Run `make -C spec/zx-spec check` from the SDK root.

Callable descriptor fixtures also preserve a signature and its properties through
flag `0x20` and an earlier object record. They check exact starts, direct object
tags, optional-mask ordering, legacy encodings and byte truncations. This is type
metadata shared by all frontends and consumers; it defines no execution behavior.

The CLI accepts one `.zx` file. Exit 0 means the documented checks passed and
prints a JSON layout; exit 1 rejects malformed wire data; exit 2 reports command
usage or file I/O failure. JSON names the checked scope and reports
`semantic_complete: false`. Passing this checker is not authorization to execute
an image. It checks container bounds, canonical instruction framing, descriptors,
selected table references, CFG/neutral SSA, import ABI declarations, memory
operand types, signatures, direct-call/closure agreement, argument pack uses,
compatibility intrinsic selectors and operand roles, and exact result proofs.
It does not execute guest instructions or resolve providers.

Remaining gaps of the scanner are explicit: general non-memory instruction type
agreement, module dependency cycles and host/provider availability are unchecked.
The production loader remains responsible for these checks. Host availability and
authorization are separate from portable declaration conformance. Nonempty
location tables are framed, without claiming current engine execution support.
The package is an independent wire conformance boundary, not a complete semantic
verifier or evidence of full runtime neutrality.

The compatibility schema records existing legacy wire IDs and selectors so both
readers reject the same malformed records. It adds no language behavior to the
neutral runtime contract. Adapter extraction may retire entries; it must preserve
remaining IDs and reject retired holes. The builtin declarations retain their
existing attribution and order. Production adapters consume the same declarations.

See [the normative image specification](docs/image.md). BSD 3-Clause terms and
attribution are preserved in [LICENSE](LICENSE).

## Extraction provenance

[Ziran at extraction](https://git.waozi.xyz/ziran/ziran/src/commit/6796d423ca10232585ce8df62dbaafc870b80c7f)
supplied the paths in [SOURCE-MAPPING.json](SOURCE-MAPPING.json). The
[commit map](provenance/commit-map) pairs original and filtered Git revisions.
The [inventory](provenance/SOURCE-INVENTORY.json) records the 21 files at
`18262a3e739368316590f39546b4980552abb38a` before standalone maintenance.
It remains a historical record as the specification evolves.
