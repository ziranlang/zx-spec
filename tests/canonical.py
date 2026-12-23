#!/usr/bin/env python3
"""Check that a valid ZX01 image is written in canonical form.

Usage: canonical.py IMAGE.zx...
       canonical.py --same A.zx B.zx

docs/encoding.md defines the rules; every problem line starts with the rule's
name. With --same, tell whether two images hold the same program, and if not,
the first difference. Check the images with build/zx01-check first: this reader
assumes valid ones. It shares no code with the C reader.
Exit: 0 canonical or the same, 1 not, 2 usage.
"""
import struct
import sys
from itertools import zip_longest
from pathlib import Path

DISTANCES = range(12, 27)
JUMP, BRANCH, SCOPE_EXIT, INTRINSIC = 80, 81, 87, 41
CALL, CLOSURE = 37, 36
# These have no effect and make no new value of the dynamic kind.
PURE = {1, 2, 4, 5, 10, 11, 12, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
        66, 67, 68, 69}
INTERFACES = ('zx.native', 'zx.service', 'zx.value-service')
ROLES = {17: 'v*', 20: 'v*', 21: 'sv', 22: 'vv', 23: 'vvv', 24: 'i',
         25: 'vsv*', 44: 'i', 66: 'vvv', 67: 'v', 70: 'v*', 71: 'v*', 72: 'v*',
         73: 'vsv*', 74: 'ivv*', 78: 'ivvfv*', 79: 'ivfv*'}
MEMORY_COUNTS = (1, 1, 2, 3, 3, 3, 2, 1, 1, 1, 1, 2, 1, 2, 2, 2, 2, 3)


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def word(self):
        self.at += 4
        return struct.unpack_from('<I', self.data, self.at - 4)[0]

    def words(self, count):
        self.at += 4 * count
        return list(struct.unpack_from(f'<{count}I', self.data, self.at - 4 * count))

    def vector(self, read):
        return [read() for _ in range(self.word())]

    def leb(self):
        value = shift = 0
        while True:
            byte = self.data[self.at]
            self.at += 1
            value |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return value

    def align(self):
        self.at = (self.at + 3) & ~3

    def text(self):
        tag = self.word()
        size = (tag >> 1) << (tag & 1)
        raw = self.data[self.at:self.at + size]
        self.at += size
        self.align()
        return raw.decode('utf-16-le' if tag & 1 else 'ascii', 'surrogatepass')

    def blob(self):
        size = self.word()
        raw = self.data[self.at:self.at + size]
        self.at += size
        self.align()
        return raw

    def instruction(self, next_value):
        head = self.data[self.at] | self.data[self.at + 1] << 8
        self.at += 2
        count = head >> 14
        if count == 3:
            count = self.leb()
        code = head >> 12 & 3
        args = struct.unpack_from(f'<{count}{"BHI"[code]}', self.data, self.at)
        self.at += count << code
        op = head & 127
        if op in DISTANCES:
            args = tuple((next_value - 1 - a) & 0xffffffff for a in args)
        return op, head >> 7 & 31, args


def value_uses(op, args):
    """Values an instruction reads, without the arguments of its edges."""
    if op in (1, 2, 4, 5, 30, 35, 40, 52, 54, 55, 61, 62, 64, JUMP, SCOPE_EXIT):
        return ()
    if op in (9, 27, CLOSURE, CALL, 47, 48, 65):
        return args[1:]
    if op == 31:
        return args[2:]
    if op == 63:
        return args[3::2]
    if op == BRANCH:
        return args[:1]
    if op == INTRINSIC:
        roles = ROLES[args[0]]
        pick = lambda i: roles[i % 2] if args[0] == 21 else \
            'v' if roles[-1] == '*' and i >= len(roles) - 1 else roles[i]
        return tuple(a for i, a in enumerate(args[1:]) if pick(i) == 'v')
    return args


def functions(op, args):
    """The functions that an instruction names."""
    if op in (CALL, CLOSURE):
        return args[:1]
    at = {78: 4, 79: 3}.get(args[0]) if op == INTRINSIC else None
    return args[at:at + 1] if at else ()


def edges(op, args):
    """Each edge as (target, arguments)."""
    if op in (JUMP, SCOPE_EXIT):
        return [(args[0], args[2:])]
    if op == BRANCH:
        cut = 3 + args[2]
        return [(args[1], args[3:cut]), (args[cut], args[cut + 2:])]
    return []


class Function:
    def __init__(self, r):
        end = r.word()
        end += r.at
        self.module, self.name, self.signature, self.captures = r.words(4)
        self.blocks = []
        value = 0
        for _ in range(r.word()):
            count = r.leb()
            first, value = value, value + count
            r.at += count
            code = []
            for _ in range(r.leb()):
                op, result, args = r.instruction(value)
                code.append((op, args, value if result else None))
                value += result != 0
            r.align()
            self.blocks.append((range(first, first + count), code))
        assert r.at == end, 'function length'

    def problems(self):
        """Yield (rule, detail) for each part of the body that a writer would simplify."""
        incoming = [[] for _ in self.blocks]
        used, live = set(), []
        definitions = {}
        debug = False
        for index, (_, code) in enumerate(self.blocks):
            for op, args, result in code:
                debug |= op in (62, 63)
                if result is not None:
                    definitions[result] = (op, args)
                if op not in PURE:
                    live.extend(value_uses(op, args))
            out = edges(*code[-1][:2])
            if len(out) == 2 and out[0] == out[1]:
                yield 'branch', f'block {index} branches to one place'
            for target, given in out:
                incoming[target].append((index, code[-1][0], given))
        parameters = {p: (b, i) for b, (names, _) in enumerate(self.blocks)
                      for i, p in enumerate(names) if b}
        # The arity of a scope exit is part of what it does, so its edge keeps every value.
        pinned = {b for b, sources in enumerate(incoming)
                  if any(op == SCOPE_EXIT for _, op, _ in sources)}
        live.extend(p for p, (b, _) in parameters.items() if b in pinned)
        while live:
            value = live.pop()
            if value in used:
                continue
            used.add(value)
            if value in definitions:
                op, args = definitions[value]
                live.extend(value_uses(op, args) if op in PURE else ())
            elif value in parameters:
                block, position = parameters[value]
                live.extend(given[position] for _, _, given in incoming[block])
        for value, (op, _) in definitions.items():
            if op in PURE and value not in used:
                yield 'unused', f'value {value} from operation {op}'
        for value, (block, position) in parameters.items():
            if value not in used:
                yield 'unused', f'parameter {value} of block {block}'
            given = {g[position] for _, _, g in incoming[block]} - {value}
            if len(given) == 1 and block not in pinned:
                yield 'parameter', f'parameter {value} of block {block} is always {given.pop()}'
        if not debug:
            for index in range(1, len(self.blocks)):
                if len(incoming[index]) == 1 and not self.blocks[index][0]:
                    source, op, _ = incoming[index][0]
                    exits = self.blocks[index][1][-1][0] == SCOPE_EXIT
                    if source == index - 1 and op == JUMP and not (exits and source == 0):
                        yield 'block', f'block {index} only continues block {source}'


class Image:
    def __init__(self, data):
        r = Reader(data)
        _, self.revision, _, features = r.words(4)
        self.texts = r.vector(r.text)
        self.bytes = r.vector(r.blob)
        self.signatures = r.vector(
            lambda: (tuple(r.words(r.word())), r.word(), r.word()))
        self.descriptors = r.vector(lambda: self.descriptor(r)) if self.revision == 2 else []
        self.imports = r.vector(lambda: tuple(r.words(4)))
        self.modules = r.vector(lambda: self.module(r))
        self.functions = r.vector(lambda: Function(r))
        self.resources = r.vector(lambda: tuple(r.words(2)))
        self.root, self.entry, self.view = r.words(3)
        self.locations = r.vector(
            lambda: (tuple(r.words(6)), r.vector(lambda: tuple(r.words(2)))))
        self.lazy = r.vector(lambda: tuple(r.words(4))) if features & 8 else []
        self.parents = r.vector(
            lambda: (*r.words(3), tuple(r.words(r.word())))) if features & 16 else []
        self.lines = self.source_lines(r) if features & 32 else None
        assert r.at == len(data), 'image length'

    def source_lines(self, r):
        """For each function None, or its first line and its (instruction, line) steps."""
        def change():
            word = r.leb()
            return -(word >> 1) - 1 if word & 1 else word >> 1

        end = r.word()
        end += r.at
        result, first = [], 0
        for _ in self.functions:
            stop = r.leb()
            stop += r.at
            if r.at == stop:
                result.append(None)
                continue
            first += change()
            line, after, steps = first, 0, []
            while r.at < stop:
                byte = r.data[r.at]
                r.at += 1
                gap, step = byte & 15, (byte >> 4) - 3
                if gap == 15:
                    gap, step = r.leb(), change()
                line += step
                steps.append((after + gap, line))
                after += gap + 1
            assert r.at == stop, 'line list'
            result.append((first, steps))
        assert r.at == end, 'lines'
        r.align()
        return result

    @staticmethod
    def module(r):
        name, start = r.words(2)
        return name, start, r.words(r.word()), r.words(r.word()), \
            r.vector(lambda: tuple(r.words(3)))

    @staticmethod
    def descriptor(r):
        tag = r.word()
        if tag in (0, 1, 5, 8, 9):  # scalar, array, named, promise, parameter
            return tag, r.word()
        if tag in (6, 7):  # alias, literal
            return tag, *r.words(2)
        if tag == 2:  # object
            name, count = r.words(2)
            return tag, name, *r.words(3 * count)
        if tag == 3:  # function
            count = r.word()
            children = r.words(count + 1)
            flags = r.word()
            return tag, *children, flags, *r.words((flags >> 4 & 1) + (flags >> 5 & 1))
        if tag == 11:  # generic
            return tag, *r.words(r.word() + 1)
        return tag, *r.words(r.word())  # union, tuple, overload

    def imported(self, entry):
        """The interface's place in the list, then the operation's text index."""
        name = self.texts[entry[0]].replace('zx.android-', 'zx.')
        return INTERFACES.index(name), entry[1]

    def reached(self):
        """Functions that an initializer reaches through calls, closures and the
        lazy members of the functions it reaches."""
        pending = [m[1] for m in self.modules] + [parent[1] for parent in self.parents]
        seen = set(pending)
        lazy = {owner: initializer for owner, _, initializer, _ in self.lazy}
        while pending:
            index = pending.pop()
            found = [lazy[index]] if index in lazy else []
            for _, code in self.functions[index].blocks:
                for op, args, _ in code:
                    found += functions(op, args)
            pending.extend(f for f in dict.fromkeys(found) if f not in seen)
            seen.update(found)
        return seen

    def problems(self):
        """Yield (rule, detail) for each part that is not in canonical form."""
        for name, table in (('text', self.texts), ('bytes', self.bytes),
                            ('signature', self.signatures), ('import', self.imports)):
            seen = {}
            for i, entry in enumerate(table):
                if seen.setdefault(entry, i) != i:
                    yield 'repeat', f'{name} {i} repeats {name} {seen[entry]}'
        if self.revision == 2 and not self.descriptors:
            yield 'revision', 'revision 2 without a type descriptor'
        for name, count, order in (
                ('signature', len(self.signatures), [f.signature for f in self.functions]),
                ('bytes', len(self.bytes), [payload for _, payload in self.resources])):
            first = list(dict.fromkeys(order))
            imported = {i[3] for i in self.imports} if name == 'signature' else set()
            for i in sorted(set(range(count)) - set(first) - imported):
                yield 'unused', f'{name} {i}'
            if first != sorted(first):
                yield 'order', f'{name} table is not in the order of first use'
        if self.imports != sorted(self.imports, key=self.imported):
            yield 'order', 'imports are not sorted by interface and operation'
        for i, module in enumerate(self.modules):
            if module[2] != ([i - 1] if i else []):
                yield 'order', f'module {i} does not depend on just the one before it'
        places = [place[:3] for place, _ in self.locations]
        if places != sorted(places):
            yield 'order', 'source positions are not sorted by function and instruction'
        for i in sorted(set(range(len(self.functions))) - self.reached()):
            yield 'unused', f'function {i}'
        for i, function in enumerate(self.functions):
            for rule, detail in function.problems():
                yield rule, f'function {i}: {detail}'
        for i, lines in enumerate(self.lines or ()):
            code = [op for _, block in self.functions[i].blocks for op, _, _ in block]
            for at, line in lines[1] if lines else ():
                if code[at] in PURE:
                    yield 'lines', f'function {i}: line {line} begins at instruction {at}'

    def program(self):
        """Everything that affects a run, by content instead of by table index."""
        texts = self.texts

        def operands(op, args):
            if op == 2:
                return (texts[args[0]],)
            if op == 40:
                mime, payload = self.resources[args[0]]
                return texts[mime], self.bytes[payload]
            if op == 52:
                return tuple(texts[t] for t in self.imports[args[0]][:3])
            if op == INTRINSIC and args[0] in (21, 25, 73):
                named = range(1, len(args), 2) if args[0] == 21 else (2,)
                return tuple(texts[a] if i in named else a for i, a in enumerate(args))
            return args

        yield 'start', (self.root, self.entry, self.view)
        for i, (_, start, needs, types, exports) in enumerate(self.modules):
            yield f'module {i}', (start, needs, types, [(texts[n], g) for n, g, _ in exports])
        for i, f in enumerate(self.functions):
            yield f'function {i}', (f.module, self.signatures[f.signature], f.captures)
            for b, (names, code) in enumerate(f.blocks):
                yield f'function {i}, block {b}', names
                for j, (op, args, result) in enumerate(code):
                    yield (f'function {i}, block {b}, instruction {j}',
                           (op, result, operands(op, args)))
        for owner, key, initializer, flags in self.lazy:
            yield f'lazy member of function {owner}', (texts[key], initializer, flags)
        for kind, initializer, base, names in self.parents:
            yield f'parent of kind {kind}', (initializer, base, sorted(texts[n] for n in names))


def same(paths):
    """Print the first difference between two programs."""
    first, second = (Image(Path(path).read_bytes()).program() for path in paths)
    for a, b in zip_longest(first, second, fillvalue=('the end', None)):
        if a != b:
            print(f'{paths[0]}: {a[0]}: {a[1]}\n{paths[1]}: {b[0]}: {b[1]}')
            return 1
    return 0


def main(paths):
    if len(paths) == 3 and paths[0] == '--same':
        return same(paths[1:])
    if not paths or paths[0].startswith('-'):
        print(__doc__, file=sys.stderr)
        return 2
    failed = False
    for path in paths:
        for rule, detail in Image(Path(path).read_bytes()).problems():
            failed = True
            print(f'{path}: {rule}: {detail}')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
