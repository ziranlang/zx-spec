# Run from this checkout's root, or from the exported package root.
# Keep custom toolchains and instrumentation on the requested compiler.
ifneq ($(filter default undefined,$(origin CC)),)
CC := cc
ifeq ($(strip $(CPPFLAGS) $(CFLAGS) $(LDFLAGS)),)
ifneq ($(shell command -v ftlc 2>/dev/null),)
CC := ftlc -j 1
endif
endif
endif
PYTHON = python3
CPPFLAGS = -Isrc
CFLAGS = -O2 -std=c99 -pedantic-errors -Wall -Wextra -Werror
PACKAGE_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
HEADERS := src/wire.h src/descriptors.h src/ssa.h src/capabilities.h src/signatures.h src/intrinsics01.h src/builtin_ids.h

.PHONY: all check clean reader check-reader
all: build/zx01-check

build/zx01-check: tests/wire-framing.c $(HEADERS) Makefile
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

build/zx01-ssa-oracle: tests/ssa.c src/ssa.h Makefile
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

build/zx01-compact: tests/compact.c src/wire.h Makefile
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

build/zx01-metadata: tests/metadata.c src/wire.h Makefile
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

check: build/zx01-check build/zx01-ssa-oracle build/zx01-compact build/zx01-metadata
	./build/zx01-compact examples/add-block.bin
	./build/zx01-metadata
	$(PYTHON) $(PACKAGE_DIR)tests/conformance.py --root . --reader build/zx01-check --oracle build/zx01-ssa-oracle
	$(PYTHON) $(PACKAGE_DIR)tests/run.py --check build/zx01-check
	$(PYTHON) $(PACKAGE_DIR)tests/canonical_fixtures.py --reader build/zx01-check

reader:
	$(PYTHON) tools/reader.py

check-reader: build/zx01-check build/zx01-compact
	$(PYTHON) tools/reader.py --check

clean:
	rm -f build/zx01-check build/zx01-ssa-oracle build/zx01-compact build/zx01-metadata
