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
