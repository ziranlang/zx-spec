#!/usr/bin/env python3
"""Descriptor fixtures usable without a compiler/runtime; --production checks both."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import re

from ssa_fixtures import block, envelope, function_record, op, text, words

# Keep the invoking SDK root when this fixture is linked into its test suite.
ROOT = Path(__file__).resolve().parents[1]
NONE = 0xffffffff


def image(revision, records, export=NONE, count=None, byte_pool=False, texts=()):
    # Name, numeric and boolean spellings; one signature, module/global/export
    # and capture-free initializer. Literal texts are meaningful to consumers.
    body = words(3 + len(texts)) + text('m') + text('1') + text('true')
    body += b''.join(text(value) for value in texts)
    body += words(1, 1) + b'x\0\0\0' if byte_pool else words(0)
    body += words(1, 0, 0, 0)
    if revision == 2:
        body += words(len(records) if count is None else count)
        body += words(*(w for record in records for w in record))
    body += words(0, 1, 0, 0, 0, 1, 8, 1, 0, 0, export)
    body += words(1) + function_record(0, 0, [block([], op(82))])
    body += words(0, 0, NONE, NONE, 0)
    return envelope(revision, body)


def fixtures():
    records = [[0, 1], [1, 0], [2, NONE, 1, 0, 2, 3],
               [3, 1, 2, 0, 0x12, 1], [4, 2, 0, 4], [5, 0],
               [6, 0, 4], [7, 1, 1], [7, 2, 2], [7, 3, 0],
               [8, 0], [8, 34], [8, 4], [8, 10], [0, 15], [8, 42]]
    starts = []
    size = 0
    for record in records:
        starts.append(size)
        size += len(record)
    yield 'revision1-untyped', True, image(1, [])
    yield 'revision1-typed', False, image(1, [], 0)
    yield 'revision2-empty', True, image(2, [])
    yield 'revision2-empty-typed', False, image(2, [], 0)
    yield 'revision2-all-tags-untyped', True, image(2, records)
    for revision, data in ((1, image(2, records)), (2, image(1, []))):
        changed = bytearray(data)
        struct.pack_into('<I', changed, 4, revision)
        yield f'revision-table-mismatch-{revision}', False, changed
    # Runtime strings also store byte blobs; descriptor names and literals
    # must use the wire text pool rather than that combined runtime pool.
    for record, field in ((2, 1), (2, 3), (5, 1), (6, 1), (7, 2)):
        changed = [row[:] for row in records]
        changed[record][field] = 3
        yield f'bytes-as-text-{record}-{field}', False, image(2, changed, byte_pool=True)
    for start in starts:
        yield f'export-start-{start}', True, image(2, records, start)
    for offset in range(size + 1):
        if offset not in starts:
            yield f'export-interior-{offset}', False, image(2, records, offset)
    # Every child-bearing shape must reject interior, self, forward and none.
    for record, field in ((1, 1), (2, 4), (3, 2), (3, 3), (4, 2), (6, 2),
                          (10, 1), (11, 1)):
        for ref in (1, starts[record], size, NONE):
            changed = [row[:] for row in records]
            changed[record][field] = ref
            yield f'reference-{record}-{field}-{ref}', False, image(2, changed)
    for record, field, value in ((0, 0, 0x10000), (0, 0, 12), (0, 1, 20),
                                  (2, 1, 3), (2, 3, 3), (2, 5, 4),
                                  (3, 1, NONE), (3, 4, 4), (3, 5, 2),
                                  (4, 1, NONE), (5, 1, 3), (6, 1, NONE),
                                  (7, 1, 0), (7, 1, 4), (7, 2, 3)):
        changed = [row[:] for row in records]
        changed[record][field] = value
        yield f'bad-word-{record}-{field}-{value}', False, image(2, changed)
    yield 'count-overflow', False, image(2, [], count=NONE)
    for arity in (0, 1, 31, 32, 33):
        for mask in (0, 1, 0x80000000, NONE):
            function = [3, arity] + [0] * (arity + 1) + [0x10, mask]
            valid = arity >= 32 or mask < 2 ** arity
            yield f'mask-{arity}-{mask}', valid, image(2, [[0, 0], function], 2)
    # Truncate every byte of every tag, preserving container length. A huge
    # count or missing optional mask must fail before an out-of-bounds read.
    full = image(2, records)
    begin = 64  # descriptor table count follows text/bytes/signatures
    end = begin + 4 + size * 4
    for stop in range(begin, end):
        truncated = bytearray(full[:stop])
        struct.pack_into('<I', truncated, 8, len(truncated))
        yield f'truncated-{stop}', False, truncated
    yield from callable_properties()
    yield from rest_parameters()
    yield from named_generics()
    yield from public_types()
    yield from type_guards()
    yield from type_notes()
    yield from type_limits()
    yield from type_names()
    yield from type_members()
    yield from promise_types()
    yield from newer_values()
    yield from generic_types()
    yield from overload_types()


def overload_types():
    records = [[0, 1], [9, 0], [3, 1, 0, 0, 0],
               [3, 1, 2, 2, 0], [11, 1, 2, 9]]
    start = sum(map(len, records))
    assert start == 18
    for members in ([4], [14], [4, 14], [14, 4]):
        yield 'overload-order-' + '-'.join(map(str, members)), True, image(
            2, records + [[12, len(members), *members]], start)
    for members in ([], [0], [2], [9, 9], [4, 4], [14, 14],
                    [1], [18], [22], [NONE]):
        yield 'overload-invalid-' + '-'.join(map(str, members)), False, image(
            2, records + [[12, len(members), *members]], start)
    yield 'overload-huge-count', False, image(
        2, records + [[12, NONE, 4]], start)
    yield 'overload-nested', False, image(
        2, records + [[12, 1, 4], [12, 1, start]], start + 3)
    for offset in range(start + 1, start + 4):
        yield f'overload-export-interior-{offset}', False, image(
            2, records + [[12, 2, 4, 14]], offset)
    full = image(2, records + [[12, 2, 4, 14]], start)
    for stop in range(72 + start * 4, 72 + (start + 4) * 4):
        truncated = bytearray(full[:stop])
        struct.pack_into('<I', truncated, 8, len(truncated))
        yield f'overload-truncated-{stop}', False, truncated


def generic_types():
    records = [[0, 1], [9, 0], [3, 1, 2, 2, 0], [10, 2, 2, 4],
               [3, 1, 2, 9, 0], [11, 1, 2, 13]]
    yield 'generic-callback-tuple', True, image(2, records, 18)
    yield 'empty-tuple', True, image(2, [[10, 0]], 0)
    for record, field, value in ((1, 1, 3), (3, 1, NONE), (3, 2, 3),
                                  (5, 1, 0), (5, 1, NONE), (5, 2, 0),
                                  (5, 2, 3), (5, 2, 18), (5, 3, 9),
                                  (5, 3, NONE)):
        changed = [row[:] for row in records]
        changed[record][field] = value
        yield f'generic-bad-{record}-{field}-{value}', False, image(2, changed, 18)
    yield 'generic-duplicate-variable', False, image(
        2, records[:-1] + [[11, 2, 2, 2, 13]], 18)
    for offset in range(19, 22):
        yield f'generic-export-interior-{offset}', False, image(2, records, offset)


def promise_types():
    # Typed results and legacy unspecified promises remain distinct records.
    for kind in (0, 1, 2, 3, 11, 13, 15):
        yield f'promise-scalar-{kind}', True, image(2, [[0, kind], [8, 0]], 2)
    records = [[0, 3], [0, 2], [4, 2, 0, 2], [1, 4], [8, 8],
               [8, 10], [1, 12], [2, NONE, 1, 0, 14, 0], [8, 16]]
    yield 'promise-nested-union-array-object', True, image(2, records, 22)
    # A following array also needs to recognize the promise record's length.
    yield 'promise-followed-by-array', True, image(2, [[0, 3], [8, 0], [1, 2]], 4)


def rest_parameters():
    # The last parameter collects further arguments, so it must be an array.
    # Bit 1 already accepts any count and cannot accompany it.
    records = [[0, 1], [1, 0], [2, NONE, 0], [6, 0, 2]]
    start = sum(map(len, records))
    assert start == 10
    for name, valid, params, tail in (
            ('only', True, [2], [1]), ('last', True, [0, 2], [1]),
            ('optional-before', True, [0, 2], [0x11, 1]),
            ('properties', True, [0, 2], [0x31, 1, 4]),
            ('after-array', True, [2, 2], [1]),
            ('no-parameters', False, [], [1]), ('scalar', False, [0], [1]),
            ('object', False, [4], [1]), ('alias', False, [7], [1]),
            ('not-last', False, [2, 0], [1]), ('packed', False, [2], [3])):
        yield f'rest-{name}', valid, image(
            2, records + [[3, len(params), *params, 0, *tail]], start)


def named_generics():
    # Offsets: number 0, a parameter 2, its array 4, another parameter 6.
    base = [[0, 1], [9, 2], [1, 2], [9, 0]]
    start = sum(map(len, base))

    def case(name, valid, *records, export=None):
        table = base + [list(record) for record in records]
        last = sum(map(len, table[:-1]))
        return f'named-generic-{name}', valid, image(
            2, table, last if export is None else export)

    yield case('declaration', True, [13, 0, 1, 2, 4], export=NONE)
    yield case('two-parameters', True, [13, 0, 2, 2, 6, 4], export=NONE)
    yield case('applied', True, [13, 0, 1, 2, 4], [14, 0, 1, 0])
    yield case('applied-to-itself', True, [14, 0, 1, 2], [2, NONE, 1, 1, start, 0],
               [13, 0, 1, 2, start + 4], [14, 0, 1, 0])
    yield case('without-arguments', True, [14, 0, 0])
    yield case('undeclared-name', True, [14, 2, 1, 0])
    yield case('no-parameters', False, [13, 0, 0, 4], export=NONE)
    yield case('repeated-parameter', False, [13, 0, 2, 2, 2, 4], export=NONE)
    yield case('parameter-is-scalar', False, [13, 0, 1, 0, 4], export=NONE)
    yield case('name-out-of-range', False, [13, 99, 1, 2, 4], export=NONE)
    yield case('body-is-later', False, [13, 0, 1, 2, start + 5], [0, 1], export=NONE)
    yield case('declaration-exported', False, [13, 0, 1, 2, 4])
    yield case('declaration-as-element', False, [13, 0, 1, 2, 4], [1, start])
    yield case('too-many-arguments', False, [14, 0, 65, *[0] * 65])
    yield case('argument-out-of-range', False, [14, 0, 1, 1])
    for flags, words, valid in ((1, 1, True), (2, 1, True), (3, 2, True), (0, 0, False),
                                (4, 1, False), (7, 2, False), (1, 0, False),
                                (3, 1, False)):
        yield case(f'variable-{flags}-{words}', valid, [15, 2, flags, *[0] * words],
                   [13, 0, 1, start, 4], export=NONE)
    yield case('variable-of-scalar', False, [15, 0, 1, 0], export=NONE)
    yield case('variable-as-element', False, [15, 2, 1, 0], [1, start])
    yield case('variable-exported', False, [15, 2, 1, 0])
    yield case('variable-repeats-parameter', False, [15, 2, 1, 0],
               [13, 0, 2, 2, start, 4], export=NONE)
    yield case('variable-in-signature', True, [15, 2, 1, 4], [3, 1, 2, 2, 0],
               [11, 1, start, start + 4])
    yield case('rest-of-parameter', True, [3, 1, 2, 2, 1], [11, 1, 2, start])
    yield case('intersection', True, [16, 2, 0, 4])
    for count in (0, 1):
        yield case(f'intersection-{count}', False, [16, count, *[0] * count])
    yield case('intersection-later', False, [16, 2, 0, start])


def public_types():
    # An unnamed object at 0, a named one at 3, an alias at 6.
    base = [[2, NONE, 0], [2, 0, 0], [6, 2, 0]]
    for name, valid, tail in (
            ('one', True, [[17, 1, 3]]), ('two', True, [[17, 2, 3, 6]]),
            ('none', False, [[17, 0]]), ('unnamed', False, [[17, 1, 0]]),
            ('repeated', False, [[17, 2, 3, 3]]), ('unordered', False, [[17, 2, 6, 3]]),
            ('not-last', False, [[17, 1, 3], [0, 1]]),
            ('itself', False, [[17, 1, 9]]), ('inside', False, [[17, 1, 4]])):
        yield f'public-{name}', valid, image(2, base + tail, 0)
    yield 'public-exported', False, image(2, base + [[17, 1, 3]], 9)


def type_notes():
    # number 0, its array 2, a pair 4.
    base = [[0, 1], [1, 0], [10, 2, 0, 0]]
    for name, valid, note in (
            ('readonly-array', True, [18, 2, 0, NONE]),
            ('readonly-tuple', True, [18, 4, 0, NONE]),
            ('readonly-scalar', False, [18, 0, 0, NONE]),
            ('label', True, [18, 0, 1, 0]), ('later-kind', True, [18, 0, 99, NONE]),
            ('text-out-of-range', False, [18, 0, 1, 99]),
            ('itself', False, [18, 8, 1, 0]), ('short', False, [18, 2, 0])):
        yield f'note-{name}', valid, image(2, base + [note], 8)
    yield 'note-as-element', True, image(2, base + [[18, 2, 0, NONE], [1, 8]], 12)


def type_guards():
    # number 0, boolean 2, void 4.
    base = [[0, 1], [0, 2], [0, 0]]
    for name, valid, function in (
            ('is', True, [3, 1, 0, 2, 0x40, 0, 0, 0]),
            ('asserts', True, [3, 1, 0, 4, 0x40, 0, 1, 0]),
            ('asserts-truthy', True, [3, 1, 0, 4, 0x40, 0, 1, NONE]),
            ('after-mask', True, [3, 2, 0, 0, 2, 0x50, 2, 1, 0, 0]),
            ('is-without-type', False, [3, 1, 0, 2, 0x40, 0, 0, NONE]),
            ('no-such-parameter', False, [3, 1, 0, 2, 0x40, 1, 0, 0]),
            ('unknown-kind', False, [3, 1, 0, 2, 0x40, 0, 2, 0]),
            ('later-type', False, [3, 1, 0, 2, 0x40, 0, 0, 6]),
            ('short', False, [3, 1, 0, 2, 0x40, 0, 0])):
        yield f'guard-{name}', valid, image(2, base + [function], 6)


def type_limits():
    # Every record nests once in the next, or twice so that its size doubles.
    for depth, valid in ((1024, True), (1025, False)):
        records = [[0, 1]] + [[1, 2 * i] for i in range(depth - 1)]
        yield f'depth-{depth}', valid, image(2, records, 2 * depth - 2)
    for steps, valid in ((19, True), (20, False)):
        records, at = [[0, 1]], 0
        for i in range(steps):
            records.append([10, 2, at, at])
            at = 2 + 4 * i
        yield f'size-{steps}', valid, image(2, records, at)
        # A name stops the doubling: a named type inside another counts once.
        records, at = [[0, 1]], 0
        for i in range(steps):
            records.append([2, 0, 2, 0, at, 0, 1, at, 0])
            at = 2 + 9 * i
        yield f'size-named-{steps}', True, image(2, records, at)
    for count, valid in ((1024, True), (1025, False)):
        records, offsets, at = [[0, 1]], [], 2
        for _ in range(count):
            records.append([3, 0, 0, 0])
            offsets.append(at)
            at += 4
        yield f'overloads-{count}', valid, image(
            2, records + [[12, count, *offsets]], at)


def type_names():
    # Names are printed into other languages, so each has to be one. Text 3 is tried
    # as the name of everything that has one, and at last as a member's name.
    names = {'plain': 'Name', 'dotted': 'Space.Name', 'dollar': '$a_1', 'greek': 'Πι',
             'han': '名', 'wide': '\U00020000x', 'longest': 'a' * 1024,
             'empty': '', 'digit': '1a', 'too-long': 'a' * 1025, 'space': 'a b',
             'quote': 'a"', 'newline': 'a\nb', 'comment': '/*', 'comment-end': 'a*/b',
             'zero': 'a\0b', 'parentheses': '(' * 190000 + ')' * 190000,
             'injected': 'm = 1; export declare const x', 'dot-first': '.a',
             'dot-last': 'a.', 'dots': 'a..b', 'digit-after-dot': 'a.1',
             'line-separator': 'a\u2028b', 'byte-order-mark': '\ufeffa',
             'no-break-space': 'a\u00a0b', 'joiner-first': '\u200da',
             'high-alone': 'a\ud800', 'low-alone': '\udc00a', 'swapped': '\udc00\ud800'}
    valid = set(list(names)[:7])
    for name, value in names.items():
        for kind, records, export in (
                ('object', [[2, 3, 0]], 0), ('named', [[5, 3]], 0),
                ('alias', [[0, 1], [6, 3, 0]], 2),
                ('parameter', [[0, 1], [9, 3], [3, 1, 2, 2, 0], [11, 1, 2, 4]], 9),
                ('generic', [[9, 0], [13, 3, 1, 0, 0]], NONE),
                ('application', [[14, 3, 0]], 0),
                ('member', [[0, 1], [2, NONE, 1, 3, 0, 0]], 2),
                ('text-literal', [[7, 3, 3]], 0)):
            good = name in valid and not (kind == 'parameter' and name == 'dotted')
            yield f'name-{name}-{kind}', good or kind in ('member', 'text-literal'), image(
                2, records, export, texts=[value])
    for kind, values in ((1, {'0': 1, '-1': 1, '1.5': 1, '1e+21': 1, '5e-324': 1, '': 0,
                              '-': 0, '1.': 0, '.5': 0, '1e': 0, '0x10': 0, 'NaN': 0,
                              'inf': 0, '1 ': 0, '1;x': 0, '--1': 0}),
                         (2, {'true': 1, 'false': 1, 'True': 0, 'truex': 0, '': 0,
                              '1': 0})):
        for index, (value, valid) in enumerate(values.items()):
            yield f'literal-{kind}-{index}', bool(valid), image(
                2, [[7, kind, 3]], 0, texts=[value])
    # The same name twice, from one text or from two.
    for name, other, valid in (('same', 'm', False), ('different', 'n', True)):
        yield f'parameters-{name}-name', valid, image(
            2, [[9, 0], [9, 3], [13, 2, 2, 0, 2, 0]], texts=[other])


def type_members():
    limit = 4096
    for tag in (4, 16):
        for steps, valid in ((12, True), (13, False), (15, False)):
            # Each holds the one before twice: written out, 2 ** steps members.
            records, at = [[0, 1]], 0
            for i in range(steps):
                records.append([tag, 2, at, at])
                at = 2 + 4 * i
            yield f'members-doubled-{tag}-{steps}', valid, image(2, records, at)
        # One of the other tag, or a list, is a single member.
        records, at = [[0, 1]], 0
        for i in range(13):
            records.append([(tag, 20 - tag)[i % 2], 2, at, at])
            at = 2 + 4 * i
        yield f'members-mixed-{tag}', True, image(2, records, at)
    for count, valid in ((limit, True), (limit + 1, False)):
        for tag in (4, 10, 16):
            yield f'members-{tag}-{count}', valid, image(
                2, [[0, 1], [tag, count, *[0] * count]], 2)
        yield f'parameters-{count}', valid, image(
            2, [[0, 1], [3, count, *[0] * (count + 1), 0]], 2)
    for count, valid in ((16384, True), (16385, False)):
        yield f'fields-{count}', valid, image(
            2, [[0, 1], [2, NONE, count, *[0] * (3 * count)]], 2)
    for depth, valid in ((126, True), (127, False)):
        # The signature is one deeper than its result.
        records = [[9, 0]] + [[1, 2 * i] for i in range(depth - 1)]
        end = 2 * depth
        records += [[3, 0, end - 2, 0], [11, 1, 0, end]]
        yield f'generic-depth-{depth}', valid, image(2, records, end + 4)
    for steps, valid in ((14, True), (15, False)):
        records, at = [[9, 0]], 0
        for i in range(steps):
            records.append([10, 2, at, at])
            at = 2 + 4 * i
        end = at + 4
        yield f'generic-size-{steps}', valid, image(
            2, records + [[3, 0, at, 0], [11, 1, 0, end]], end + 4)


def callable_properties():
    # Every descriptor kind precedes the callable. Only direct OBJECT starts
    # qualify; aliases and words that happen to contain tag 2 are not objects.
    records = [[0, 2], [1, 0], [2, NONE, 0], [5, 0], [6, 0, 4],
               [7, 1, 1], [4, 1, 4], [3, 0, 0, 0], [2, NONE, 1, 0, 18, 3]]
    start = sum(map(len, records))
    assert start == 28

    def function(arity, flags, mask=0, properties=4):
        result = [3, arity, *([0] * (arity + 1)), flags]
        if flags & 0x10:
            result.append(mask)
        if flags & 0x20:
            result.append(properties)
        return result

    for arity in (0, 1, 31, 32, 33):
        for flags in (0x20, 0x21, 0x22, 0x23, 0x30, 0x31, 0x32, 0x33):
            masks = (0, 1, 0x80000000, NONE) if flags & 0x10 else (0,)
            for mask in masks:
                for properties in (4, 22):
                    # Bit 0 needs a last parameter of array type.
                    valid = not flags & 1 and (
                        not flags & 0x10 or arity >= 32 or mask < 2 ** arity)
                    yield f'callable-properties-{arity}-{flags}-{mask}-{properties}', valid, image(
                        2, records + [function(arity, flags, mask, properties)], start)

    for ref in (*range(start + 1), start + 5, NONE - 1, NONE):
        if ref in (4, 22):
            continue
        yield f'callable-properties-reference-{ref}', False, image(
            2, records + [function(0, 0x20, properties=ref)], start)
    # Even a real OBJECT record later in the table is forbidden.
    yield 'callable-properties-forward-object', False, image(
        2, records + [function(0, 0x20, properties=start + 5), [2, NONE, 0]], start)
    for flags in (4, 8, 0x80, 0x100, 0x10000, NONE):
        yield f'callable-properties-reserved-flags-{flags}', False, image(
            2, records + [function(0, flags | 0x20)], start)
    for flags in (0, 0x10):
        # A trailing properties word requires its flag; it cannot be silently
        # consumed as a second optional word or an extra descriptor field.
        yield f'callable-properties-without-flag-{flags}', False, image(
            2, records + [function(0, flags) + [4]], start)
    yield 'callable-properties-reversed-trailers', False, image(
        2, records + [[3, 0, 0, 0x30, 4, 0]], start)
    yield 'callable-properties-missing-mask', False, image(
        2, records + [[3, 0, 0, 0x30, 4]], start)
    yield 'callable-properties-missing-reference', False, image(
        2, records + [[3, 0, 0, 0x20]], start)
    # A following record may reference the new function's actual start.
    chained = records + [function(0, 0x20), [2, NONE, 1, 0, start, 0],
                         function(1, 0x30, 1, start + 5)]
    yield 'callable-properties-nested-callable', True, image(2, chained, start + 11)
    for flags in (0x20, 0x30):
        record = function(1, flags, 1)
        full = image(2, records + [record], start)
        begin = 72 + 4 * start
        for stop in range(begin, begin + 4 * len(record)):
            truncated = bytearray(full[:stop])
            struct.pack_into('<I', truncated, 8, len(truncated))
            yield f'callable-properties-truncated-{flags}-{stop}', False, truncated
        for offset in range(start + 1, start + len(record)):
            yield f'callable-properties-export-interior-{flags}-{offset}', False, image(
                2, records + [record], offset)


# Values this format does not define come from a newer version or a damaged file;
# readers say so and read no further. Note kinds alone may be skipped.
NEWER = {'guard-unknown-kind', 'named-generic-variable-4-1', 'named-generic-variable-7-2'}


def newer_values():
    number = [0, 1]
    for name, record in (
            ('tag-19', [19, 0]), ('tag-high-bit', [0x10000, 1]),
            ('tag-top-bit', [0x80000000, 1]), ('scalar-20', [0, 20]),
            ('literal-kind-0', [7, 0, 0]), ('literal-kind-4', [7, 4, 0])):
        yield f'newer-{name}', False, image(2, [number, record], 2)
    for flags in (0x4, 0x8, 0x80, 0x80000000):
        yield f'newer-function-flags-{flags:x}', False, image(2, [number, [3, 0, 0, flags]], 2)
    for flags in (0x4, 0x80000000):
        yield f'newer-field-flags-{flags:x}', False, image(
            2, [number, [2, NONE, 1, 0, 0, flags]], 2)
    yield 'newer-guard-kind-3', False, image(
        2, [[0, 1], [0, 2], [0, 0], [3, 1, 0, 2, 0x40, 0, 3, 0]], 6)


def check(executable, work, production=None):
    if production is not None and (not isinstance(production, Path) or not production.is_absolute()):
        raise ValueError('production must be an explicit absolute Path to the compiler executable')
    total = 0
    for name, valid, data in fixtures():
        saved = work / (name + '.zx')
        saved.write_bytes(data)
        readers = [[str(executable), str(saved)]]
        if production is not None:
            readers.append([str(production), 'inspect', str(saved), '--graph'])
        for reader in readers:
            result = subprocess.run(reader, cwd=ROOT, capture_output=True,
                                    text=True, timeout=30)
            assert result.returncode == (0 if valid else 1), (name, reader, result.stderr)
            assert 'Sanitizer' not in result.stderr, (name, result.stderr)
            if name.startswith('newer-') or name in NEWER:
                assert 'made by a newer version, or damaged' in result.stderr, (
                    name, reader, result.stderr)
            if valid and '--graph' in reader:
                graph = json.loads(result.stdout)['graph']
                assert graph['imports'] == [], (name, graph['imports'])
                assert len(graph['modules']) == len(graph['functions']) == 1, name
        total += 1
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--production', type=lambda value: Path(value).resolve(),
                        metavar='COMPILER', help='explicit compiler executable to check the same fixtures')
    args = parser.parse_args()
    cache = Path.home() / '.cache/ziran/tests'
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='descriptors-', dir=cache) as temporary:
        work = Path(temporary)
        executable = work / 'wire-framing'
        subprocess.run([os.environ.get('CC', 'cc'), '-std=c99', '-pedantic-errors',
                        '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                        '-fno-pie', '-no-pie', '-Isrc',
                        'tests/wire-framing.c', '-o', str(executable)],
                       cwd=ROOT, check=True)
        dependencies = subprocess.check_output(
            [os.environ.get('CC', 'cc'), '-std=c99', '-Isrc', '-MM',
             'tests/wire-framing.c'], cwd=ROOT, text=True)
        headers = set(re.findall(r'src/[^\s\\]+', dependencies))
        assert headers == {'src/wire.h', 'src/descriptors.h', 'src/ssa.h',
                           'src/capabilities.h', 'src/signatures.h',
                           'src/intrinsics01.h', 'src/builtin_ids.h'}, dependencies
        undefined = subprocess.check_output(['nm', '-u', str(executable)], text=True)
        assert not re.search(r'\b(?:zx_|ziran_)\w+', undefined), undefined
        count = check(executable, work, args.production)
    print(f'PASS {count} descriptor fixtures; ASan/UBSan; ' +
          ('standalone and production readers' if args.production else 'standalone reader'))


if __name__ == '__main__':
    main()
