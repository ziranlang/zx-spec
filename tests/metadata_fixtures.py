"""Independent canonical block/text records in complete current images."""
from signature_fixtures import image
from ssa_fixtures import block, envelope, op, text, words


def extra_text(record):
    base = image()
    # Keep module m at text 0; the extra literal is deliberately unused.
    body = words(2) + base[20:28] + record + base[28:]
    return envelope(1, body)


def replace_block(record):
    base = image()
    assert len(base) == 128 and base[104:108] == bytes.fromhex('00015200')
    record += bytes(-len(record) % 4)
    body = base[16:80] + words(20 + len(record)) + base[84:104] + record + base[108:]
    return envelope(1, body)


def fixtures():
    for value in ('', 'ascii', ''.join(map(chr, range(128))), '\0', '\x7f', '\x80',
                  '\xff', '\u0100', '\uffff', '\ufeff', '\ud800', '\udc00',
                  '\ud800\0\udc00', '\ud800\udc00', 'a\u0100b'):
        yield f'text-{value!r}', True, extra_text(text(value))
    for name, record in (
            ('wide-empty', words(1)),
            ('wide-ascii', words(3) + b'a\0\0\0'),
            ('ascii-high-bit', words(2) + b'\x80\0\0\0'),
            ('ascii-padding', words(2) + b'a\0\0\1'),
            ('wide-padding', words(3) + b'\x80\0\0\1'),
            ('text-overflow', words(0xffffffff))):
        yield name, False, extra_text(record)
    for name, record in (
            ('parameter-overlong', '8000015200'),
            ('operations-overlong', '0081005200'),
            ('parameter-overflow', 'ffffffff105200'),
            ('operations-overflow', '00ffffffff105200'),
            ('parameter-unterminated', '80808080805200'),
            ('operations-unterminated', '0080808080805200'),
            ('zero-operations', '0000'),
            ('operations-truncated', '0002' + '5200')):
        yield name, False, replace_block(bytes.fromhex(record))
    for count in (127, 128, 255, 256):
        yield f'operation-count-{count}', True, image(functions=[
            (0, 0, [block([], *([op(4, 8)] * (count - 1)), op(82))])])
        types = [4] * count
        yield f'parameter-count-{count}', True, image(
            signatures=[([], 0, 0), (types, 0, 0)],
            functions=[(0, 0, [block([], op(82))]),
                       (1, 0, [block(types, op(82))])])
    yield from lazy_fixtures()


def lazy(members, signature=([8], 8, 0), captures=0, feature=15):
    """An image with a lazy members table; function 1 is the initializer."""
    parameters = signature[0]
    base = image(signatures=[([], 0, 0), signature],
                 functions=[(0, 0, [block([], op(82))]),
                            (1, captures, [block(parameters, op(82, 0, 0) if parameters else op(82))])])
    body = base[16:]
    if members is not None:
        body += words(len(members))
        for member in members:
            body += words(*member)
    data = bytearray(envelope(1, body))
    data[12:16] = words(feature)
    return bytes(data)


def lazy_fixtures():
    yield 'lazy-one', True, lazy([(0, 0, 1, 1)])
    yield 'lazy-every-flag', True, lazy([(0, 0, 1, 7)])
    yield 'lazy-two-records', True, lazy([(0, 0, 1, 0), (1, 0, 1, 5)])
    yield 'lazy-unknown-flag', False, lazy([(0, 0, 1, 8)])
    yield 'lazy-empty-table', False, lazy([])
    yield 'lazy-missing-table', False, lazy(None)
    yield 'lazy-table-without-bit', False, lazy([(0, 0, 1, 1)], feature=7)
    yield 'lazy-same-record-twice', False, lazy([(0, 0, 1, 0), (0, 0, 1, 1)])
    yield 'lazy-unsorted', False, lazy([(1, 0, 1, 0), (0, 0, 1, 0)])
    yield 'lazy-record-out-of-range', False, lazy([(2, 0, 1, 0)])
    yield 'lazy-key-out-of-range', False, lazy([(0, 9, 1, 0)])
    yield 'lazy-initializer-out-of-range', False, lazy([(0, 0, 2, 0)])
    yield 'lazy-initializer-takes-nothing', False, lazy([(0, 0, 0, 0)])
    yield 'lazy-initializer-returns-number', False, lazy([(0, 0, 1, 0)], signature=([8], 7, 0))
    yield 'lazy-initializer-packed', False, lazy([(0, 0, 1, 0)], signature=([8], 8, 1))
    yield 'lazy-initializer-captures', False, lazy([(0, 0, 1, 0)], captures=1)
