#!/usr/bin/env python3
"""Images that break one canonical rule each, and images that must pass."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canonical  # noqa: E402
from run_programs import CELL, DYN, I32, Program, fixtures  # noqa: E402

CASES = []


def case(rule=None, modules=1):
    """Register an image and the one rule it breaks, if any."""
    def register(build):
        p = Program(modules)
        image = build(p) or p.image()
        CASES.append((build.__name__.replace('_', '-'), rule, image))
        return build
    return register


def function_records(data):
    """Offsets of the function records of a valid image."""
    offsets = []

    class Spy(canonical.Function):
        def __init__(self, r):
            offsets.append(r.at)
            super().__init__(r)

    original, canonical.Function = canonical.Function, Spy
    try:
        canonical.Image(bytes(data))
    finally:
        canonical.Function = original
    return offsets


def choose(f):
    """A condition that no writer can decide in advance."""
    return f.unbox(1, f.builtin('PROTECT', f.undefined()))


@case()
def smallest_program(p):
    p.main.ret()


@case('repeat')
def repeated_text(p):
    p.texts += ['m']
    p.main.ret()


@case('revision')
def revision_without_descriptors(p):
    p.main.ret()
    image = p.image()
    after_signatures = 16 + 4 + 8 + 4 + 4 + 12
    longer = image[:after_signatures] + bytes(4) + image[after_signatures:]
    return longer[:4] + struct.pack('<II', 2, len(longer)) + longer[12:]


@case('order', modules=2)
def modules_without_order(p):
    for module in p.modules:
        module['main'].ret()


@case('order')
def signatures_out_of_order(p):
    p.function([DYN], DYN).ret(0)
    p.main.closure(p.functions[1])
    p.main.ret()
    data = bytearray(p.image())
    # Swap the two signature records () -> void and (dyn) -> dyn, and their users.
    first, second = struct.pack('<III', 0, 0, 0), struct.pack('<IIII', 1, DYN, DYN, 0)
    at = data.index(first + second)
    data[at:at + 28] = second + first
    for start, index in zip(function_records(data), (1, 0)):
        struct.pack_into('<I', data, start + 12, index)
    return bytes(data)


@case('unused')
def function_without_a_caller(p):
    p.function().ret()
    p.main.ret()


@case('unused')
def constant_without_a_use(p):
    p.main.i32(7)
    p.main.ret()


@case('unused')
def loop_that_feeds_only_itself(p):
    f = p.main
    f.jump(1, f.i32(0))
    f.block(I32)
    n = f.math(I32, 'add', f.values[0], f.i32(1))
    f.branch(choose(f), 1, 2, (n,))
    f.block()
    f.ret()


@case('branch')
def branch_to_one_place(p):
    f = p.main
    f.branch(choose(f), 1, 1)
    f.block()
    f.ret()


@case('parameter')
def parameter_with_one_value(p):
    f = p.main
    c, x = choose(f), f.string('x')
    f.branch(c, 1, 2)
    f.block()
    f.jump(3, x)
    f.block()
    f.jump(3, x)
    f.block(DYN)
    f.print(f.values[0])
    f.ret()


@case('block')
def block_that_only_continues(p):
    f = p.main
    f.jump(1)
    f.block()
    f.ret()


@case()
def scope_exit_keeps_values_and_blocks(p):
    f = p.main
    x = f.string('x')
    f.jump(1)
    f.block()
    f.emit(87, 0, 2, 1, x)
    f.block(DYN)
    f.ret()


@case()
def debugged_function_keeps_blocks(p):
    f = p.main
    f.emit(62, 0, 1, 2)
    f.jump(1)
    f.block()
    f.ret()


@case()
def failing_operation_without_a_use(p):
    f = p.main
    f.math(I32, 'sdiv', f.i32(1), f.i32(0))
    f.emit(32, CELL, f.undefined())
    f.ret()


def with_tables(p, lazy=(), parents=()):
    """The image of P with the tables that feature bits 3 and 4 announce."""
    data = bytearray(p.image())
    if lazy:
        data += struct.pack('<I', len(lazy)) + b''.join(struct.pack('<4I', *m) for m in lazy)
    if parents:
        data += struct.pack('<I', len(parents))
        for kind, initializer, base, names in parents:
            data += struct.pack(f'<{4 + len(names)}I', kind, initializer, base, len(names), *names)
    struct.pack_into('<II', data, 8, len(data), 7 | 8 * bool(lazy) | 16 * bool(parents))
    return bytes(data)


@case()
def parent_and_lazy_member_keep_their_functions(p):
    maker, member = p.function([DYN], DYN), p.function([DYN], DYN)
    maker.ret(0)
    member.ret(0)
    p.main.ret()
    return with_tables(p, [(p.index(maker), 0, p.index(member), 0)],
                       [(1, p.index(maker), 0, [0]), (128, p.index(maker), 1, [])])


@case('unused')
def lazy_member_of_an_unused_function(p):
    owner, member = p.function([DYN], DYN), p.function([DYN], DYN)
    owner.ret(0)
    member.ret(0)
    p.main.ret()
    return with_tables(p, [(p.index(owner), 0, p.index(member), 0)])


def with_lines(image, *lists):
    data = bytearray(image)
    table = b''.join(bytes([len(steps)]) + steps for steps in lists)
    data += struct.pack('<I', len(table)) + table + bytes(-len(table) % 4)
    struct.pack_into('<II', data, 8, len(data), struct.unpack_from('<I', data, 12)[0] | 32)
    return bytes(data)


@case()
def lines_of_effects(p):
    p.main.say('x')
    p.main.ret()
    code = canonical.Image(p.image()).functions[0].blocks[0][1]
    first = next(i for i, (op, _, _) in enumerate(code) if op not in canonical.PURE)
    return with_lines(p.image(), bytes([20, first | 0x30]))


@case('lines')
def line_of_a_constant(p):
    p.main.say('x')
    p.main.ret()
    return with_lines(p.image(), bytes([20, 0x30]))


def pair(value, name):
    p = Program()
    p.texts[0] = name
    p.main.say(value)
    p.main.ret()
    return p.image()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', help='zx01-check, which must accept every image')
    args = parser.parse_args()
    cases = CASES + [(name, None, image) for name, image, _, _ in fixtures()]
    with tempfile.TemporaryDirectory(prefix='zx01-canonical-') as temporary:
        paths = {}
        for name, rule, image in cases:
            paths[name] = path = Path(temporary) / (name + '.zx')
            path.write_bytes(image)
            broken = {rule for rule, _ in canonical.Image(image).problems()}
            assert broken == ({rule} if rule else set()), (name, rule, broken)
            if args.reader:
                subprocess.run([args.reader, path], check=True, stdout=subprocess.DEVNULL)
        for name, image in (('a', pair('x', 'a.ts')), ('b', pair('x', 'b.lua')),
                            ('c', pair('y', 'a.ts'))):
            paths[name] = Path(temporary) / name
            paths[name].write_bytes(image)
        tool = [sys.executable, canonical.__file__, '--same']
        for other, expected in (('b', 0), ('c', 1)):
            result = subprocess.run([*tool, paths['a'], paths[other]], capture_output=True)
            assert result.returncode == expected, (other, result)
        paths['lines'] = Path(temporary) / 'lines'
        paths['lines'].write_bytes(with_lines(pair('x', 'a.ts'), bytes([20])))
        result = subprocess.run([*tool, paths['a'], paths['lines']], capture_output=True)
        assert result.returncode == 0, result
        made = Program()
        made.function([DYN], DYN).ret(0)
        made.main.ret()
        for name, base in (('d', 1), ('e', 0)):
            paths[name] = Path(temporary) / name
            paths[name].write_bytes(with_tables(
                made, parents=[(1, 1, 0, []), (2, 1, base, [0])]))
        for others, expected in (('dd', 0), ('de', 1)):
            result = subprocess.run([*tool, *(paths[o] for o in others)], capture_output=True)
            assert result.returncode == expected, (others, result)
    print(f'canonical form: {len(cases)} images, 5 comparisons')


if __name__ == '__main__':
    main()
