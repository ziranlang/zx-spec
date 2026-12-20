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
| [reference.md](reference.md) | Generated opcode index and exact checked source algorithms |
| [audit.md](audit.md) | Verification scope and completeness findings |
| [library.zx](../examples/library.zx) | Complete 136-byte revision 1 container |
| [library-layout.json](../examples/library-layout.json) | Every word's offset, bytes, label, hex and explanation |
| [library-layout.md](library-layout.md) | The same complete layout as a readable table |
| [add-block.bin](../examples/add-block.bin) | Arithmetic block fragment, not a container |

The layout schema is `{format:1,file:string,bytes:integer,fields:array}`.
Each field is `{offset:integer,bytes:integer,field:string,hex:string,meaning:string}`.
Offsets and lengths count bytes. Fields partition the file without overlap or
gaps. `hex` has two hexadecimal digits per byte, in disk order. The source file
is a sibling of the layout, not an SDK build output.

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
layout, and disagreement with the built C99 checker. `check` runs the existing
full conformance corpus and graph oracle. Neither command executes guest code.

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

Edit facts in image.md or the owning C99 declaration/algorithm, then regenerate.
The guide explains those facts through examples. New reader predicates require
corresponding conformance fixtures. A build must fail on stale inputs; it must
not substitute another implementation, an old artifact or a second fact table.
Website integration owns presentation/routing and the SDK pin; this repository
owns these source inputs. Coordinate any path change before either side commits.
