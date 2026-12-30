# Reader source and verification contract

This repository owns the reader text, wire declarations, diagrams, examples and
standalone conformance checks. The SDK and website consume an exact Git revision;
they must not maintain another opcode or field schema. No website deployment is
part of this repository's build.

## Stable inputs

[reader-contract.json](reader-contract.json) is a format-1 manifest. All paths in
it are relative to this repository root. `documents` maps reader roles to Markdown
files; `assets` lists self-contained SVGs; `examples` maps download roles to files.
ZX01 is the sole magic. Revisions 1 and 2 are layouts within ZX01, not new magics.

| Input | Role |
| --- | --- |
| [guide.md](guide.md) | Beginner entry, illustrations, annotated examples and glossary |
| [compare.md](compare.md) | Worked comparisons with Dis, Uxn, WebAssembly, the JVM and Lua 5.4 |
| [image.md](image.md) | Authoritative prose facts and hex vectors |
| [execution.md](execution.md) | Order, values, errors, traps, tasks, fibers and limits |
| [builtins.md](builtins.md) | Every builtin ID with its operands and result |
| [host.md](host.md) | Starting an image, imports and what a host provides |
| [encoding.md](encoding.md) | The canonical form of an image |
| [reference.md](reference.md) | Generated opcode index and exact checked source algorithms |
| [audit.md](audit.md) | Verification scope and completeness findings |
| [library.zx](../examples/library.zx) | Complete 128-byte revision 1 container |
| [library-layout.json](../examples/library-layout.json) | Every word's offset, bytes, label, hex and explanation |
| [library-layout.md](library-layout.md) | The same complete layout as a readable table |
| [add-block.bin](../examples/add-block.bin) | Arithmetic block fragment, not a container |
| [hello-world/](../examples/hello-world/example.json) | Console Hello World compiled from TypeScript, JavaScript, Lua, Python, Java and C |
| [hello-window/](../examples/hello-window/example.json) | Visual Hello World compiled from TSX |

Each explored example is one folder: `example.json` and one image per language,
such as `hello-world/lua.zx`. The sources live in the SDK's `examples/` folder
of the same name. The SDK's `python3 website/scripts/site_zx_examples.py --write-explore`
compiles every language with the SDK compiler, checks every field and boundary
against `ziran-compile inspect --graph`, and rejects stale public bytes during
site generation. It requires the example folder to be committed: each manifest
links its sources at that SDK commit. `check-reader` independently checks every
saved container, its SHA-256 and each byte partition. The standalone reader
needs no compiler to explore these saved images.

The manifest schema is `{format:1,title,description,source,variants:array}`.
`source` links the SDK folder. Each variant is
`{key,language,file,bytes,sha256,source:{name,url,text},modules,functions,tables}`.
`modules` lists the module identities in initialization order. `tables` holds
`{table,offset,bytes}` for every table in file order. Variants after the first
add `differs`, the tables whose bytes differ from the first variant's. Images of
at most 1024 bytes add `fields`, each
`{offset,bytes,table,field,hex,meaning}`. Offsets and lengths count bytes.
Tables and fields each partition the file without overlap or gaps. `hex` has two
hexadecimal digits per byte, in disk order.

The reader addresses every view by route: `#explore/hello-world/lua` selects an
example and language, and `#explore/hello-world/lua/byte-196` one field. Chapter
headings use their tab, such as `#rules/encoding` and `#appendix/integration`.

## Markdown and assets

Use standard Markdown headings, fenced code, tables and relative links. Heading
IDs are lowercase text, punctuation removed, spaces replaced by hyphens.
Headings are unique per document. Links to anchors use that convention. Resolve
relative links from the document directory, including downloads and `.h` sources.
The reference's opcode table has columns `Decimal`, `Operation`, `Operands`,
`Result and constraints`, `Reader`. Decimal IDs are explicit, one per row.
`supported` means recognized by the independent reader, not executable everywhere.

SVGs use a viewBox, title, description and `role="img"`. They contain no remote
assets, scripts or fonts. The surrounding prose and tables provide text equivalents;
color is never the only signal. Render images at intrinsic aspect ratio, fit
their container, and retain alt text. Keep tables scrollable on small screens.
Do not parse numbers out of diagrams: facts come from the canonical prose and headers.

## Reproduce and verify

Requirements: Make, C99 compiler, Python 3.9 or newer, standard libraries only.
No SDK, Node, npm, compiler engine, network, provider or renderer is required.

```sh
make -j1 reader
make -j1 check-reader
make -j1 check
```

`reader` regenerates reference.md, both binary examples and their layout from
image.md and src headers. It writes a source SHA256 inventory to
`build/zx-reader.json`. `check-reader` rejects stale generated inputs, broken local
links and anchors, malformed/inaccessible SVG structure, wrong binary words or
layout, and disagreement with the built C99 checker. Both compare the builtin
IDs, memory operations and descriptor tags in the text with the headers. `check`
runs the full conformance corpus, the graph oracle and the canonical-form cases,
and verifies the images of the shared programs. None of them executes guest code;
`tests/run.py --runner` does, with the runner you name.

The build inventory identifies inputs; pin the Git commit as the compatibility
boundary. Headers live directly in `src/`, documents in `docs/`, fixtures and
conformance.py in `tests/`. SDK adapters may preserve `zx/*.h` include spelling
through consumer-owned links. Exported C identifiers and all wire bytes remain
unchanged. SOURCE-MAPPING.json describes
historical extraction; it is not the website asset manifest.

The flattened source mapping is `src/zx/*.h → src/*.h`, `docs/zx/* → docs/*`,
`tests/zx-image/* → tests/*`, and `conformance.py → tests/conformance.py`.
The provenance inventory retains original paths and hashes as a historical
record. Consumers must update their pinned source paths when adopting this
layout; SDK source changes are outside this repository.

## Authoring boundary

Edit facts in image.md, its four companion chapters or the owning C99
declaration/algorithm, then regenerate.
The guide explains those facts through examples. New reader predicates require
corresponding conformance fixtures. A build must fail on stale inputs; it must
not substitute another implementation, an old artifact or a second fact table.
Website integration owns presentation/routing and the SDK pin; this repository
owns these source inputs. Coordinate any path change before either side commits.
