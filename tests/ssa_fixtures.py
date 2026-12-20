#!/usr/bin/env python3
"""Independent SSA/dominance fixtures; add --production in a compiler slot."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import tempfile

# Keep the invoking SDK root when this fixture is linked into its test suite.
ROOT = Path(__file__).resolve().parents[1]
NONE = 0xffffffff


def words(*values):
    return struct.pack('<' + 'I' * len(values), *values)


def envelope(revision, body):
    return b'ZX01' + words(revision, len(body) + 16, 7) + body


def unsigned(value):
    data = bytearray()
    while value >= 128:
        data.append(128 | (value & 127))
        value >>= 7
    data.append(value)
    return data


def text(value):
    wide = value.encode('utf-16le', errors='surrogatepass')
    units = struct.unpack('<' + 'H' * (len(wide) // 2), wide)
    nonascii = any(unit > 127 for unit in units)
    payload = wide if nonascii else bytes(units)
    data = words(len(units) * 2 + nonascii) + payload
    return data + bytes(-len(data) % 4)


def op(code, result=0, *args):
    return code, result, args


def block(parameters, *instructions):
    return parameters, instructions


def encode(instruction, next_id):
    code, result, args = instruction
    if isinstance(args, bytes):
        return args  # Explicit malformed wire fixture, not a second producer.
    if 12 <= code <= 26:
        args = tuple((next_id - 1 - value) & NONE for value in args)
    largest = max(args, default=0)
    width_code = int(largest > 255) + int(largest > 65535)
    count = len(args)
    header = code | result << 7 | width_code << 12 | min(count, 3) << 14
    data = bytearray(struct.pack('<H', header))
    if count >= 3:
        while count >= 128:
            data.append(128 | (count & 127))
            count >>= 7
        data.append(count)
    for value in args:
        data.extend(value.to_bytes(1 << width_code, 'little'))
    return data


def function_record(signature, captures, blocks):
    body = bytearray(words(0, 0, signature, captures, len(blocks)))
    next_id = 0
    for parameters, instructions in blocks:
        body.extend(unsigned(len(parameters)))
        body.extend(bytes(parameters))
        body.extend(unsigned(len(instructions)))
        next_id += len(parameters)
        for instruction in instructions:
            body.extend(encode(instruction, next_id))
            next_id += instruction[1] != 0
        body.extend(bytes(-len(body) % 4))
    return words(len(body)) + body


def image(blocks, parameters=(), result=4):
    body = words(1) + text('m') + words(0, 2, 0, 0, 0)
    body += words(len(parameters), *parameters, result, 0)
    body += words(0, 1, 0, 0, 0, 0, 0)  # imports, module table
    body += words(2) + function_record(0, 0, [block([], op(82))])
    body += function_record(1, 0, blocks)
    body += words(0, 0, NONE, NONE, 0)
    return envelope(1, body)


def encoding_cases():
    example = image([block([4, 4], op(12, 4, 0, 1), op(82, 0, 2))], [4, 4])
    assert example[-28:-20] == bytes.fromhex('0c820100 52400200')
    yield 'distance-example', True, example
    for code in range(12, 27):
        assert encode(op(code, 4, 1, 1), 0)[2:] == bytes.fromhex('feffffff feffffff')
    for value in (255, 256, 65535, 65536, NONE):
        yield f'constant-{value}', True, image([
            block([], op(1, 4, value), op(82, 0, 0))])
    for count in (3, 127, 128, 255, 256):
        args = count - 2
        data = image([block([4], op(80, 0, 1, args, *([0] * args))),
                      block([4] * args, op(82, 0, 1))], [4])
        yield f'jump-count-{count}', True, data
        if count == 3:
            for case, raw in [('overlong', '50c08300010100'),
                              ('overflow', '50c08380808010'),
                              ('unterminated', '50c08080808080'),
                              ('maximum', '50c0ffffffff0f00')]:
                yield case, False, image([
                    block([4], (80, 0, bytes.fromhex(raw))),
                    block([4], op(82, 0, 1))], [4])
    # These encodings would otherwise return the same value successfully.
    yield 'wide-return', False, image([
        block([4], (82, 0, bytes.fromhex('52500000')))], [4])
    # A one-byte constant and a void return normally occupy five bytes plus
    # padding. Keep the frame intact while testing noncanonical alternatives.
    for case, raw in [('wide-constant', '016207000000'),
                      ('short-count', '01c20107'),
                      ('truncated-operands', '016207')]:
        yield case, False, image([
            block([], (1, 4, bytes.fromhex(raw)), op(82))], result=0)
    for n in (0, 1, 3):
        yield f'distance-arity-{n}', False, image([
            block([4], op(12, 4, *([0] * n)), op(82, 0, 1))], [4])


def fixtures():
    yield from encoding_cases()
    for value, valid in ((0, True), (1, False), (NONE, False)):
        yield f'same-block-{value}', valid, image([
            block([4], op(12, 4, value, 0), op(82, 0, 1))], [4])
    # Block 2 dominates block 1 despite being serialized after the use.
    later = [block([], op(80, 0, 2, 0)),
             block([], op(12, 4, 1, 1), op(82, 0, 0)),
             block([], op(1, 4, 7), op(80, 0, 1, 0))]
    yield 'later-dominating-block', True, image(later)
    yield 'later-scope-exit', True, image(later[:2] + [
        block([], op(1, 4, 7), op(87, 0, 1, 0))])
    # Entry bool id 0; definitions on each branch are ids 1 and 2.
    diamond = [block([1], op(81, 0, 0, 1, 0, 2, 0)),
               block([], op(1, 4, 7), op(80, 0, 3, 0)),
               block([], op(1, 4, 8), op(80, 0, 3, 0)),
               block([], op(12, 4, 1, 2), op(82, 0, 3))]
    yield 'non-dominating-diamond', False, image(diamond, [1])
    phi = diamond[:1] + [block([], op(1, 4, 7), op(80, 0, 3, 1, 1)),
                         block([], op(1, 4, 8), op(80, 0, 3, 1, 2)),
                         block([4], op(82, 0, 3))]
    yield 'diamond-parameters', True, image(phi, [1])
    # A sibling's parameter cannot be used by an edge on another branch.
    yield 'edge-sibling-use', False, image(phi[:1] + [
        block([], op(1, 4, 7), op(80, 0, 3, 1, 2)), *phi[2:]], [1])
    yield 'wrong-edge-arity', False, image(diamond[:3] + [
        block([4], op(82, 0, 3))], [1])
    yield 'loop-parameter', True, image([
        block([1], op(1, 4, 7), op(80, 0, 1, 1, 1)),
        block([4], op(81, 0, 0, 1, 1, 2, 2, 1, 2)),
        block([4], op(82, 0, 3))], [1])
    yield 'entry-dominates', True, image([
        block([4], op(80, 0, 1, 0)), block([], op(82, 0, 0))], [4])
    yield 'edge-uses-source', False, image([
        block([], op(1, 4, 7), op(80, 0, 1, 1, 1)),
        block([4], op(82, 0, 1))])
    for returned, valid in ((1, True), (2, False)):
        yield f'void-defines-no-id-{returned}', valid, image([
            block([4], op(61, 0, 77), op(12, 4, 0, 0), op(82, 0, returned))], [4])
    yield 'undefined-branch-condition', False, image([
        block([1], op(81, 0, NONE, 1, 0, 1, 0)),
        block([], op(82))], [1], 0)
    for target in (0, 2, NONE):
        yield f'bad-target-{target}', False, image([
            block([], op(80, 0, target, 0)), block([], op(82))], result=0)
    yield 'unreachable', False, image([block([], op(82)), block([], op(82))], result=0)
    yield 'no-blocks', False, image([], result=0)
    yield 'empty-block', False, image([block([])], result=0)
    yield 'early-return', False, image([block([], op(82), op(82))], result=0)
    yield 'missing-terminator', False, image([block([], op(1, 4, 7))])
    yield 'entry-scope-exit', False, image([
        block([], op(87, 0, 1, 0)), block([], op(82))], result=0)
    yield 'branch-count-overflow', False, image([
        block([1], op(81, 0, 0, 1, NONE, 1, 0)), block([], op(82))], [1], 0)


def check(executable, work, production=None):
    if production is not None and (not isinstance(production, Path) or not production.is_absolute()):
        raise ValueError('production must be an explicit absolute Path to the compiler executable')
    total = 0
    for name, valid, data in fixtures():
        saved = work / ('ssa-' + name + '.zx')
        saved.write_bytes(data)
        readers = [[str(executable), str(saved)]]
        if production is not None:
            readers.append([str(production), 'inspect', str(saved), '--graph'])
        for reader in readers:
            result = subprocess.run(reader, cwd=ROOT, capture_output=True,
                                    text=True, timeout=30)
            assert (result.returncode == 0) == valid, (name, reader, result.stderr)
            assert 'Sanitizer' not in result.stderr, (name, result.stderr)
        total += 1
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--production', type=lambda value: Path(value).resolve(),
                        metavar='COMPILER', help='explicit compiler executable to check the same fixtures')
    args = parser.parse_args()
    cache = Path.home() / '.cache/ziran/tests'
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ssa-', dir=cache) as temporary:
        work = Path(temporary)
        cc = os.environ.get('CC', 'cc')
        flags = [cc, '-std=c99', '-pedantic-errors', '-O1', '-g', '-Wall', '-Wextra',
                 '-Werror', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                 '-fno-pie', '-no-pie', '-Isrc']
        for source in ('ssa', 'wire-framing'):
            subprocess.run([*flags, f'tests/{source}.c', '-o', str(work / source)],
                           cwd=ROOT, check=True)
        subprocess.run([str(work / 'ssa')], check=True)
        count = check(work / 'wire-framing', work, args.production)
    print(f'PASS {count} SSA image fixtures; ASan/UBSan; ' +
          ('standalone and production readers' if args.production else 'standalone reader'))


if __name__ == '__main__':
    main()
