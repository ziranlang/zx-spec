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
    yield from parent_fixtures()
    yield from line_fixtures()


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


def parents(records, signature=([8], 8, 0), captures=0, feature=23, members=None, texts=1):
    """An image with a parents table; function 1 is the initializer."""
    data = bytearray(lazy(members, signature, captures))
    if texts == 2:
        data[16:] = words(2) + data[20:28] + text('extra') + data[28:]
    if records is not None:
        data += words(len(records))
        for kind, initializer, base, names in records:
            data += words(kind, initializer, base, len(names), *names)
    data[8:16] = words(len(data), feature)
    return bytes(data)


def parent_fixtures():
    yield 'parent-one', True, parents([(1, 1, 0, [0])])
    yield 'parent-no-names', True, parents([(1, 1, 0, [])])
    yield 'parent-two-names', True, parents([(1, 1, 0, [0, 1])], texts=2)
    yield 'parent-after-lazy-members', True, parents([(2, 1, 0, [0])], feature=31, members=[(0, 0, 1, 1)])
    every = [*range(1, 18), *range(20, 24), *range(32, 38), *range(49, 73)]
    yield 'parent-every-kind', True, parents([(kind, 1, 0, [0]) for kind in every])
    for kind in (0, 18, 19, 24, 31, 38, 48, 73, 127, 32768, 0xffffffff):
        yield f'parent-unknown-kind-{kind}', False, parents([(kind, 1, 0, [0])])
    yield 'parent-empty-table', False, parents([])
    yield 'parent-missing-table', False, parents(None)
    yield 'parent-table-without-bit', False, parents([(1, 1, 0, [0])], feature=7)
    yield 'parent-read-as-lazy-members', False, parents([(1, 1, 0, [0])], feature=15)
    yield 'parent-same-kind-twice', False, parents([(1, 1, 0, []), (1, 1, 0, [])])
    yield 'parent-unsorted', False, parents([(2, 1, 0, []), (1, 1, 0, [])])
    yield 'parent-base', True, parents([(1, 1, 0, [0]), (2, 1, 1, [0])])
    yield 'parent-base-chain', True, parents([(1, 1, 0, []), (3, 1, 1, []), (5, 1, 3, [0])])
    yield 'parent-base-without-record', False, parents([(1, 1, 0, []), (3, 1, 2, [])])
    yield 'parent-base-is-itself', False, parents([(1, 1, 1, [])])
    yield 'parent-base-comes-later', False, parents([(1, 1, 2, []), (2, 1, 0, [])])
    yield 'parent-base-unknown', False, parents([(1, 1, 0, []), (2, 1, 0xffffffff, [])])
    yield 'parent-class', True, parents([(1, 1, 0, []), (128, 1, 1, [0]), (32767, 1, 128, [0])])
    yield 'parent-class-base-comes-later', False, parents([(128, 1, 129, []), (129, 1, 0, [])])
    yield 'parent-same-name-twice', False, parents([(1, 1, 0, [0, 0])])
    yield 'parent-names-unsorted', False, parents([(1, 1, 0, [1, 0])], texts=2)
    yield 'parent-name-out-of-range', False, parents([(1, 1, 0, [9])])
    yield 'parent-initializer-out-of-range', False, parents([(1, 2, 0, [0])])
    yield 'parent-initializer-takes-nothing', False, parents([(1, 0, 0, [0])])
    yield 'parent-initializer-returns-number', False, parents([(1, 1, 0, [0])], signature=([8], 7, 0))
    yield 'parent-initializer-packed', False, parents([(1, 1, 0, [0])], signature=([8], 8, 1))
    yield 'parent-initializer-captures', False, parents([(1, 1, 0, [0])], captures=1)
    yield 'feature-bit-5', False, parents([(1, 1, 0, [0])], feature=55)


def lines(*lists, raw=None, feature=39, padding=None):
    """An image with a table of source lines. Both functions have six instructions."""
    data = image(functions=[(0, 0, [block([], *([op(4, 8)] * 5), op(82))])] * 2)
    lists = [bytes.fromhex(steps) for steps in lists]
    table = bytes.fromhex(raw) if raw else b''.join(bytes([len(s)]) + s for s in lists)
    padding = bytes(-len(table) % 4) if padding is None else padding
    data = bytearray(data + words(len(table)) + table + padding)
    data[8:16] = words(len(data), feature)
    return bytes(data)


def line_fixtures():
    # Each wrong list stands beside the nearest right one. 14 is line 10.
    for name, right, wrong in (
            ('first-line', ('02', ''), ('00', '')),
            ('first-line-negative', ('02', ''), ('01', '')),
            ('first-line-highest', ('feffff03', ''), ('80808004', '')),
            ('first-line-unfinished', ('9401', ''), ('94', '')),
            ('second-from-first', ('04', '01'), ('04', '03')),
            ('last-instruction', ('1435', ''), ('1436', '')),
            ('every-instruction', ('14404040404040', ''), ('1440404040404040', '')),
            ('step-back', ('0800', ''), ('0600', '')),
            ('step-far', ('140f02c801', ''), ('14ff02c801', '')),
            ('step-far-back', ('c8010f02c501', ''), ('c8010f02c701', '')),
            ('step-highest', ('f8ffff0360', ''), ('f8ffff0370', '')),
            ('step-without-change', ('143040', ''), ('143030', '')),
            ('long-step-without-change', ('140f001a40', ''), ('140f001a0f051a0f0000', '')),
            ('long-step-that-fits', ('140f001a', ''), ('140f0018', '')),
            ('long-step-back-that-fits', ('140f0007', ''), ('140f0005', '')),
            ('long-step-unfinished', ('140f00c801', ''), ('140f00c8', '')),
            ('long-step-without-line', ('140f00c801', ''), ('140f00', '')),
            ('long-step-empty', ('1400', ''), ('140f', '')),
            ('long-step-gap-overlong', ('140f05c801', ''), ('140f8500c801', '')),
            ('long-step-gap-overflow', ('140f05c801', ''), ('140fffffffff0fc801', '')),
            ('long-step-change-overlong', ('140f05c801', ''), ('140f05c88100', '')),
            ('long-step-change-overflow', ('140f05c801', ''), ('140f05ffffffff0f', ''))):
        yield f'lines-{name}', True, lines(*right)
        yield f'lines-{name}-wrong', False, lines(*wrong)
    yield 'lines-second-function', True, lines('', '14')
    yield 'lines-none', False, lines('', '')
    yield 'lines-list-missing', False, lines('14')
    yield 'lines-list-too-many', False, lines('14', '', '')
    yield 'lines-list-size', True, lines(raw='011400')
    yield 'lines-list-size-behind-the-end', False, lines(raw='051400')
    yield 'lines-list-size-overlong', False, lines(raw='81001400')
    yield 'lines-list-size-overflow', False, lines(raw='ffffffff7f00')
    yield 'lines-without-bit', False, lines('14', '', feature=7)
    yield 'lines-read-as-parents', False, lines('14', '', feature=23)
    yield 'lines-padding', False, lines('14', '', padding=b'\1')
    yield 'lines-padding-missing', False, lines('14', '', padding=b'')
