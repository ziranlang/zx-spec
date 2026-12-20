# Run from this checkout's root, or from the exported package root.
CC = cc
PYTHON = python3
CPPFLAGS = -Isrc
CFLAGS = -O2 -std=c99 -pedantic-errors -Wall -Wextra -Werror
PACKAGE_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
HEADERS := src/zx/wire.h src/zx/descriptors.h src/zx/ssa.h src/zx/capabilities.h src/zx/signatures.h src/zx/intrinsics01.h src/zx/builtin_ids.h

.PHONY: all check clean reader check-reader
all: build/zx01-check

build/zx01-check: tests/zx-image/wire-framing.c $(HEADERS)
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

build/zx01-ssa-oracle: tests/zx-image/ssa.c src/zx/ssa.h
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

check: build/zx01-check build/zx01-ssa-oracle
	$(PYTHON) $(PACKAGE_DIR)conformance.py --root . --reader build/zx01-check --oracle build/zx01-ssa-oracle

reader:
	$(PYTHON) tools/reader.py

check-reader: build/zx01-check
	$(PYTHON) tools/reader.py --check

clean:
	rm -f build/zx01-check build/zx01-ssa-oracle
