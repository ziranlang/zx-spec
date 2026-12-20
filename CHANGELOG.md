# Changelog

## [Unreleased]

- Flatten standalone headers, documentation and tests into src/, docs/ and
  tests/; preserve original provenance and C API identifiers. Add a readable
  generated table covering every word of the first library.

- Add an illustrated ZX01 beginner guide, complete annotated library bytes,
  generated supported-opcode/algorithm reference, glossary and local navigation.
- Publish a reproducible standalone reader input manifest and verification
  contract; audit completeness and reconcile memory/frame documentation with
  the existing C99 reader without changing wire bytes, headers or SDK APIs.

- Reject retired GUARDED selectors in both ZX01 revisions. Only selector 17 accepts the four-word frame.

- Extract the ZX01 specification and standalone conformance suite from Ziran with their Git history.
