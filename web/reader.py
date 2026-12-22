"""Render the public ZX reader with Python-Markdown and Beautiful Soup 4."""

import hashlib
import json
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import markdown
from bs4 import BeautifulSoup

WEB = Path(__file__).resolve().parent
SOURCE = WEB.parent
DOCS = SOURCE / 'docs'
REPO = 'https://git.waozi.xyz/ziran/zx-spec'



# The same chapter groups drive navigation, deep links and the print menu.
CHAPTERS = {
    'explore': ('Explore', ['walk']),
    'guide': ('Guide', ['guide']),
    'compare': ('Compare', ['compare']),
    'rules': ('Rules', ['image', 'execution', 'builtins', 'host', 'encoding']),
    'reference': ('Reference', ['reference']),
    'appendix': ('Appendix', ['audit', 'integration', 'library-layout']),
}
# Every anchor is a route named after the tab that shows it, such as
# #rules/encoding or #explore/hello-world/lua/byte-196.
ROUTES = {'walk': 'explore', 'guide': 'guide', 'compare': 'compare', 'image': 'rules',
          'execution': 'rules/execution', 'builtins': 'rules/builtins',
          'host': 'rules/host', 'encoding': 'rules/canonical',
          'reference': 'reference', 'audit': 'appendix', 'integration': 'appendix/integration',
          'library-layout': 'appendix/library-layout'}
LIBRARY = 'explore/library'
EXAMPLES = SOURCE / 'examples'
# Two source files fit side by side when no line is longer than this.
SOURCE_COLUMNS = 52


def listing(names):
    """Join names as prose: A, B and C."""
    return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]


def example_asset(path):
    """Downloads keep their place below examples/, so each example is one folder."""
    return 'assets/zx-spec/' + (path.relative_to(EXAMPLES).as_posix()
                                if path.is_relative_to(EXAMPLES) else path.name)


def comparison_chart(table, block):
    """Link each byte count to the corresponding worked example."""
    rows = [(row.a, int(row.find_all('td')[1].text), row.find_all('td')[2].text)
            for row in table.select('tbody tr')]
    length = len(block[4:8])
    if rows[0][1] != length or any(n <= 0 for _, n, _ in rows):
        raise ValueError('Comparison length does not fit the checked addition')
    links = []
    for anchor, n, note in rows:
        cells = '<i></i>' * n
        links.append(f'<a href="{escape(anchor["href"])}"><b>{escape(anchor.text)}</b>'
                     f'<span class="zx-meter" aria-hidden="true">{cells}</span>'
                     f'<strong>{n} {"byte" if n == 1 else "bytes"}</strong>'
                     f'<span class="zx-inputs">{escape(note)}</span></a>')
    figure = BeautifulSoup('<figure class="zx-comparison"><figcaption>One square per byte of the add instruction'
                           '<span class="zx-pick"> · Choose a machine to compare</span></figcaption>'
                           + ''.join(links) + '</figure>', 'html.parser')
    return figure, {anchor.text: n for anchor, n, _ in rows}


def check_storage_tables(doc):
    """Check the printed numbers before using them in the interactive chart."""
    def amounts(row):
        return tuple(int(cell.get_text(strip=True).replace(',', '')) for cell in row.find_all('td')[1:])

    names = ('Four apps', 'Explorer', 'Kanban', 'Terminal', 'Workbook', 'Library', 'Hello', 'Guest')
    tables = doc.select('table.zx-storage')
    if [table['data-unit'] for table in tables] != ['stored', 'gzip']:
        raise ValueError('Expected both storage measurements')
    for table in tables:
        rows = table.select('tbody tr')
        if tuple(row.td.text for row in rows) != names:
            raise ValueError('Mismatched storage inputs')
        data = [amounts(row) for row in rows]
        if any(len(row) != 1 or min(row) <= 0 for row in data):
            raise ValueError('Each image needs one current ZX01 byte count')
        if data[0] != tuple(map(sum, zip(*data[1:5]))):
            raise ValueError('Application sizes disagree with their total')
    parts = [int(row.find_all('td')[1].text.replace(',', ''))
             for row in doc.select('table.zx-breakdown tbody tr')]
    if sum(parts) != amounts(tables[0].select_one('tbody tr'))[0]:
        raise ValueError('Instruction breakdown disagrees with stored bytes')


def pair_diagram(table, sizes):
    """Keep the input and destination model of each machine visible side by side."""
    lanes = []
    for row in table.select('tbody tr'):
        name, inputs, operation, output = (cell.get_text(strip=True) for cell in row.select('td'))
        size = sizes[name]
        labels = {'ZX01': ('v0', 'v1', 'v2'), 'Dis': ('slot 1', 'slot 2', 'slot 3'),
                  'Lua 5.4': ('B', 'C', 'A')}.get(name)
        if labels:
            values = [f'<span><small>{label}</small><b>{value}</b></span>'
                      for label, value in zip(labels, (2, 3, 5))]
            left, right = ''.join(values[:2]), values[2]
        else:
            left = '<span class="zx-stack"><b>3</b><b>2</b></span>'
            right = '<span class="zx-stack"><b>5</b></span>'
        label = escape(f'{name} reads {inputs}, applies {operation} and writes 5 to {output}.')
        lanes.append(f'<div class="zx-lane"><strong>{escape(name)}<small>{size} '
                     f'{"byte" if size == 1 else "bytes"} for add</small></strong>'
                     f'<div class="zx-sum" role="img" aria-label="{label}"><div>{left}</div>'
                     f'<code>{escape(operation)}</code><div>{right}</div></div></div>')
    return BeautifulSoup('<figure class="zx-pair">' + ''.join(lanes) + '</figure>', 'html.parser')


# JVM instructions used on the compare page: name, operand bytes and stack
# effect in values. Each figure is decoded with this table before it is drawn.
JVM_OPS = {0x02: ('iconst_m1', 0, 1), 0x03: ('iconst_0', 0, 1), 0x04: ('iconst_1', 0, 1),
           0x05: ('iconst_2', 0, 1), 0x06: ('iconst_3', 0, 1), 0x07: ('iconst_4', 0, 1),
           0x08: ('iconst_5', 0, 1), 0x10: ('bipush', 1, 1), 0x11: ('sipush', 2, 1),
           0x12: ('ldc', 1, 1), 0x15: ('iload', 1, 1), 0x1a: ('iload_0', 0, 1),
           0x1b: ('iload_1', 0, 1), 0x1c: ('iload_2', 0, 1), 0x1d: ('iload_3', 0, 1),
           0x1e: ('lload_0', 0, 1), 0x3b: ('istore_0', 0, -1), 0x22: ('fload_0', 0, 1), 0x26: ('dload_0', 0, 1),
           0x59: ('dup', 0, 1), 0x60: ('iadd', 0, -1), 0x61: ('ladd', 0, -1),
           0x62: ('fadd', 0, -1), 0x63: ('dadd', 0, -1), 0x64: ('isub', 0, -1),
           0x68: ('imul', 0, -1), 0x84: ('iinc', 2, 0), 0x9e: ('ifle', 2, -1),
           0xac: ('ireturn', 0, -1), 0xb8: ('invokestatic', 2, None)}
ZX_TYPES = {'i32': 4, 'i64': 5, 'f32': 6, 'f64': 7}


def jvm_decode(code):
    """Splits bytecode into (name, operand, bytes, stack effect) instructions."""
    out, at = [], 0
    while at < len(code):
        if code[at] == 0xc4:
            if at + 1 >= len(code) or code[at + 1] != 0x15:
                raise ValueError('Only wide iload is described')
            out.append(('iload', int.from_bytes(code[at + 2:at + 4], 'big'), code[at:at + 4], 1))
            at += 4
            continue
        if code[at] not in JVM_OPS:
            raise ValueError(f'Undescribed JVM opcode {code[at]:02x}')
        name, size, effect = JVM_OPS[code[at]]
        raw = code[at + 1:at + 1 + size]
        if len(raw) != size:
            raise ValueError(f'Truncated JVM {name}')
        signed = name in ('bipush', 'sipush', 'ifle')
        operand = int.from_bytes(raw, 'big', signed=signed) if size else None
        if name == 'iinc':
            operand = (raw[0], int.from_bytes(raw[1:], 'big', signed=True))
        out.append((name, operand, code[at:at + 1 + size], effect))
        at += 1 + size
    return out


def zx_encode(op, kind, operands):
    """One ZX01 instruction: header, then every operand at the smallest common width."""
    width = 0 if max(operands, default=0) < 256 else 1 if max(operands) < 65536 else 2
    if len(operands) > 2:
        raise ValueError('Compare examples use at most two operands')
    header = op | kind << 7 | width << 12 | len(operands) << 14
    return header.to_bytes(2, 'little') + b''.join(v.to_bytes(1 << width, 'little') for v in operands)


def hex_bytes(text):
    return bytes.fromhex(text.replace('`', ''))


def byte_boxes(data, kind=''):
    cells = ''.join(f'<b>{b:02x}</b>' for b in data)
    return f'<span class="zx-bytes{" " + kind if kind else ""}" aria-label="{len(data)} bytes: {data.hex(" ")}">{cells}</span>'


def jvm_trace(table):
    """Draws a checked JVM run: the bytes of each instruction and the stack after it."""
    depth, steps, total = 0, [], 0
    for row in table.select('tbody tr'):
        raw, instruction, after = (cell.get_text(strip=True) for cell in row.select('td'))
        code = hex_bytes(raw)
        decoded = jvm_decode(code)
        if len(decoded) != 1 or decoded[0][0] != instruction.split()[0].removeprefix('wide'):
            if not (instruction.startswith('wide ') and decoded[0][0] == instruction.split()[1]):
                raise ValueError(f'{raw} is not {instruction}')
        effect = decoded[0][3]
        values = [] if after in ('—', '') else after.split()
        if effect is None:
            depth = len(values)
        else:
            depth += effect
        if depth != len(values) or depth < 0:
            raise ValueError(f'Stack after {instruction} should hold {depth} values')
        total += len(code)
        stack = ''.join(f'<b>{escape(v)}</b>' for v in values) or '<i>empty</i>'
        steps.append(f'<li>{byte_boxes(code)}<code>{escape(instruction)}</code>'
                     f'<span class="zx-stack-row" aria-label="Stack after: {escape(after)}">{stack}</span></li>')
    caption = f'{total} {"byte" if total == 1 else "bytes"} of bytecode · the stack after each instruction, top on the right'
    return BeautifulSoup(f'<figure class="zx-trace"><figcaption>{caption}</figcaption><ol>{"".join(steps)}</ol></figure>',
                         'html.parser')


def bit_figure(table, block):
    """Draws the bits of one JVM opcode byte or of the ZX01 add header, field by field."""
    rows = [[cell.get_text(strip=True) for cell in row.select('td')] for row in table.select('tbody tr')]
    headers = [cell.get_text(strip=True) for cell in table.select('thead th')]
    if headers[0] == 'JVM byte':
        (raw, bits, holds), = rows
        value = int(raw, 16)
        if bits.replace(' ', '') != f'{value:08b}' or JVM_OPS[value][0] != holds.split()[0]:
            raise ValueError(f'JVM byte {raw} is not {bits} {holds}')
        fields, width = [(7, 0, holds)], 8
    else:
        value, fields = 0, []
        for span, field, holds in rows:
            low, high = (int(n) for n in span.replace('–', '-').split('-'))
            number = int(holds.split()[0])
            if number >= 1 << (high - low + 1):
                raise ValueError(f'{field} does not fit bits {span}')
            value |= number << low
            fields.append((high, low, f'{field}: {holds}'))
        if value.to_bytes(2, 'little') != block[4:6]:
            raise ValueError('Header bits differ from the checked add instruction')
        fields.reverse()
        width = 16
    parts = []
    for n, (high, low, label) in enumerate(sorted(fields, reverse=True)):
        bits = ''.join(f'<i>{value >> b & 1}</i>' for b in range(high, low - 1, -1))
        parts.append(f'<span class="zx-field zx-field-{n}"><span>{bits}</span><small>{escape(label)}</small></span>')
    shown = value.to_bytes(width // 8, 'little')
    caption = (f'{escape(headers[0])} {shown.hex(" ")} · {width} bits, highest bit on the left'
               if width == 8 else f'Header bytes {shown.hex(" ")} read as 0x{value:04x} · highest bit on the left')
    return BeautifulSoup(f'<figure class="zx-bits" role="img" aria-label="{caption}"><figcaption>{caption}</figcaption>'
                         f'<div>{"".join(parts)}</div></figure>', 'html.parser')


def byte_table(table, headers, block):
    """Checks each JVM and ZX01 byte cell of a comparison table and draws it as boxes."""
    for row in table.select('tbody tr'):
        cells = row.select('td')
        text = [cell.get_text(strip=True) for cell in cells]
        if headers == ['Type', 'JVM add', 'ZX01 add']:
            kind = text[0].split()[0]
            jvm = jvm_decode(hex_bytes(text[1]))
            if len(jvm) != 1 or jvm[0][0][0] != {'i32': 'i', 'i64': 'l', 'f32': 'f', 'f64': 'd'}[kind]:
                raise ValueError(f'{text[1]} is not the {kind} add')
            if hex_bytes(text[2]) != zx_encode(12, ZX_TYPES[kind], [1, 0]):
                raise ValueError(f'{text[2]} is not the ZX01 {kind} add')
        elif headers == ['Constant', 'JVM code', 'JVM constant pool', 'ZX01']:
            value = int(text[0].replace(',', ''))
            (name, operand, _, _), = jvm_decode(hex_bytes(text[1]))
            if name == 'ldc':
                pool = hex_bytes(text[2])
                if pool[0] != 3 or int.from_bytes(pool[1:], 'big', signed=True) != value:
                    raise ValueError(f'Pool entry for {value} is wrong')
            elif text[2] != '—' or (value != (operand if operand is not None else int(name.split('_')[1].replace('m1', '-1')))):
                raise ValueError(f'{text[1]} does not push {value}')
            if hex_bytes(text[3]) != zx_encode(1, 4, [value & 0xffffffff]):
                raise ValueError(f'{text[3]} is not the ZX01 constant {value}')
        elif headers == ['Local', 'JVM bytes', 'Instruction']:
            (name, operand, _, _), = jvm_decode(hex_bytes(text[1]))
            local = operand if operand is not None else int(name.split('_')[1])
            if local != int(text[0].replace(',', '')) or not text[2].startswith(('wide iload', name)):
                raise ValueError(f'{text[1]} does not read local {text[0]}')
        elif headers == ['Pool entry', 'Bytes', 'Holds']:
            raw = hex_bytes(text[1])
            sizes = {1: 3 + int.from_bytes(raw[1:3], 'big') if len(raw) > 2 else 0, 7: 3, 10: 5, 12: 5}
            if raw[0] not in sizes or len(raw) != sizes[raw[0]]:
                raise ValueError(f'Malformed pool entry {text[1]}')
            if raw[0] == 1 and raw[3:].decode() != text[2].split('“')[1].split('”')[0]:
                raise ValueError(f'Pool text {text[1]} differs from {text[2]}')
        elif headers == ['Method part', 'Bytes', 'Holds'] and text[0] == 'Total':
            parts = [hex_bytes(r.select('td')[1].get_text(strip=True)) for r in table.select('tbody tr')[:-1]]
            named = {r.td.get_text(strip=True): hex_bytes(r.select('td')[1].get_text(strip=True))
                     for r in table.select('tbody tr')[:-1]}
            after = list(named)[list(named).index('Attribute length') + 1:]
            if (int(text[1].split()[0]) != sum(map(len, parts))
                    or int.from_bytes(named['Attribute length'], 'big') != sum(len(named[k]) for k in after)
                    or int.from_bytes(named['Code length'], 'big') != len(named['Code'])
                    or jvm_decode(named['Code'])[-1][0] != 'ireturn'):
                raise ValueError('Method layout does not add up')
            continue
        elif headers == ['ZX01 block part', 'Bytes', 'Holds'] and text[0] == 'Total':
            parts = b''.join(hex_bytes(r.select('td')[1].get_text(strip=True)) for r in table.select('tbody tr')[:-1])
            if parts != block or int(text[1].split()[0]) != len(block):
                raise ValueError('Block parts differ from the checked add block')
            continue
        for cell in cells[1:]:
            words = cell.get_text(strip=True)
            if cell.code and re.fullmatch(r'(?:[0-9a-f]{2} ?)+', words.replace('`', '')):
                cell.clear()
                cell.append(BeautifulSoup(byte_boxes(hex_bytes(words)), 'html.parser'))
    table['class'] = 'zx-bytes-table'


# Reflow the guide figures as linked text in the reader and its PDFs.
FIGURES = {
    'journey': ("What to check before loading", [
        (0, "Identify", "Read ZX01 and check the revision."),
        (8, "Measure", "Compare the declared size with the file length."),
        (56, "Resolve", "Look up text 0 to find the name m."),
        (104, "Decode", "Check the return against the function’s void result.")]),
    'execution': ("How the runtime finds the instruction", [
        (112, "Entry", "The root is module 0."),
        (60, "Module 0", "Its initializer is function 0."),
        (100, "Function 0", "Start at block 0."),
        (104, "Block 0", "Return without a value.")]),
    'layout': ("File order · library.zx", [
        (0, "Header", "ZX01 · revision 1 · 128 bytes · compact instructions, blocks and text"),
        (16, "Text", "One name, m"), (28, "Bytes", "No byte strings"),
        (32, "Signatures", "No parameters or result"),
        (None, "Descriptors", "Revision 2 only. This file skips the entire table."),
        (48, "Imports", "No host functions"), (52, "Modules", "Module 0 owns function 0"),
        (76, "Functions", "One block with one instruction"), (108, "Resources", "None"),
        (112, "Entry", "Root module 0, no program or view"), (124, "Locations", "None")]),
}


# These are teaching groups in the example, not new sections of the wire format.
# Each stripe is one checked word. The anchors come from the file layout above.
FILE_GROUPS = (
    ('Header', 'Header', 'How does the reader recognize this file?'),
    ('Text', 'Tables', 'Where are the names and function types?'),
    ('Modules', 'Module', 'Which function runs first?'),
    ('Functions', 'Code', 'What does the function do?'),
    ('Resources', 'End', 'Where does execution start?'),
)


def file_map(fields, size):
    layout = {name: offset for offset, name, _ in FIGURES['layout'][1]}
    starts = [layout[name] for name, _, _ in FILE_GROUPS] + [size]
    if [f['offset'] for f in fields] != list(range(0, size, 4)) or size % 4:
        raise ValueError('The illustrated file map requires four-byte fields')
    groups = []
    for i, (_, label, question) in enumerate(FILE_GROUPS):
        first, end = starts[i:i + 2]
        if first >= end or first % 4 or end % 4:
            raise ValueError('The illustrated group does not cover whole words')
        stripes = ''.join(f'<i data-offset="{n}"></i>' for n in range(first, end, 4))
        groups.append(f'<a href="#{LIBRARY}/byte-{first}" style="--words:{(end-first)//4}" '
                      f'aria-label="{label}, bytes {first} to {end-1}. {question}" title="{question}">'
                      f'<span>{label}</span><span class="zx-stripes" aria-hidden="true">{stripes}</span>'
                      f'<small>{first}–{end-1}</small></a>')
    return '<nav class="zx-map" aria-label="File map in byte order">' + ''.join(groups) + '</nav>'


def figure(name, vector):
    if name in FIGURES:
        title, fields = FIGURES[name]
        parts = []
        for offset, label, note in fields:
            marker = '—' if offset is None else f'<a href="#{LIBRARY}/byte-{offset}">Byte {offset}</a>'
            parts.append(f'<li>{marker}<b>{label}</b><span>{note}</span></li>')
        body = '<ol>' + ''.join(parts) + '</ol>'
    else:
        offset, labels = {
            'word': (8, ['× 1', '× 256', '× 65,536', '× 16,777,216']),
            'instruction': (104, ['Prefix · 0 parameters, 1 instruction', 'Return · no operands'])
        }[name]
        title = f'File size · {len(vector)} bytes' if name == 'word' else 'Two prefix bytes, two bytes to return'
        cells = ''.join(f'<code>{byte:02x}</code>' for byte in vector[offset:offset + 4])
        meanings = ''.join(f'<span>{label}</span>' for label in labels)
        body = f'<a href="#{LIBRARY}/byte-{offset}">Byte {offset}</a><div>{cells}{meanings}</div>'
    return f'<figure class="zx-figure zx-{name}"><figcaption>{title}</figcaption>{body}</figure>'


def revision(preview=False):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=SOURCE, text=True).strip()

    paths = ['--', '.', ':(exclude)web'] if preview else []
    if Path(git('rev-parse', '--show-toplevel')) != SOURCE or git('status', '--porcelain', *paths):
        raise SystemExit('Expected a clean spec/zx-spec checkout. Commit the public reader first.')
    return git('rev-parse', 'HEAD')


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Reader:
    def __init__(self, commit):
        self.commit = commit
        self.assets = {}
        self.contract = json.loads((DOCS / 'reader-contract.json').read_text())
        if self.contract['format'] != 1:
            raise ValueError('Unsupported public reader contract')
        examples = self.contract['examples']
        for asset in [*self.contract['assets'], *examples.values()]:
            path = SOURCE / asset
            self.assets[example_asset(path)] = path.read_bytes()
        self.explored = {}
        for key, asset in examples.items():
            if asset.endswith('/example.json'):
                path = SOURCE / asset
                self.explored[key] = json.loads(path.read_text())
                for variant in self.explored[key]['variants']:
                    image = path.parent / variant['file']
                    self.assets[example_asset(image)] = image.read_bytes()
        self.books = {}
        self.contents = [(1, 'explore', 'Inside library.zx'),
                         (2, f'{LIBRARY}/execution', 'How the library loads')]
        self.documents = {Path(name).stem: SOURCE / name for name in self.contract['documents'].values()}
        for book in self.documents:
            self.books[book] = self.render(book)

    def link(self, book, href):
        url = urlsplit(href)
        if url.scheme:
            return href
        path = (DOCS / (url.path or f'{book}.md')).resolve()
        relative = path.relative_to(SOURCE)
        if not path.is_file():
            raise ValueError(f'Missing public reader link: {href}')
        if path.parent == DOCS and path.stem in self.documents and path.suffix == '.md':
            return '#' + ROUTES[path.stem] + ('/' + url.fragment if url.fragment else '')
        if path.suffix == '.h':
            return '#reference/' + path.name.replace('.', '')
        if path.suffix in ('.zx', '.bin', '.svg', '.json'):
            target = example_asset(path)
            self.assets[target] = path.read_bytes()
            return target
        return f'{REPO}/src/commit/{self.commit}/{relative}' + ('#' + url.fragment if url.fragment else '')

    def render(self, book):
        path = self.documents[book]
        if path != DOCS / f'{book}.md':
            raise ValueError(f'Unexpected public document: {path}')
        source = path.read_text()
        markup = markdown.markdown(source, extensions=['tables', 'fenced_code', 'toc', 'attr_list'])
        doc = BeautifulSoup(markup, 'html.parser')
        for tag, key in [('a', 'href'), ('img', 'src')]:
            for node in doc.find_all(tag, attrs={key: True}):
                node[key] = self.link(book, node[key])
        if book == 'guide':
            vector = (SOURCE / self.contract['examples']['library']).read_bytes()
            for image in doc.select('p > img:only-child'):
                name = Path(image['src']).stem
                image.parent.replace_with(BeautifulSoup(figure(name, vector), 'html.parser'))
        route = ROUTES[book]
        for node in doc.select('[id]'):
            node['id'] = route + '/' + node['id']
        for heading in doc.find_all(re.compile('^h[1-6]$')):
            level = int(heading.name[1])
            heading.name = f'h{min(6, level + 1)}'
            title = heading.get_text(' ', strip=True)
            self.contents.append((level, heading['id'], title))
            anchor = doc.new_tag('a', href='#' + heading['id'], attrs={'aria-label': f'Link to {title}'})
            anchor.string = '#'
            heading.append(anchor)
        sizes = {}
        if book == 'compare':
            block = (SOURCE / self.contract['examples']['add_block']).read_bytes()
        for table in doc.select('table'):
            headers = [cell.get_text(strip=True) for cell in table.select('thead th')]
            if book == 'compare':
                if headers == ['Machine', 'Add bytes', 'Where are the numbers?']:
                    chart, sizes = comparison_chart(table, block)
                    table.replace_with(chart)
                    continue
                if headers == ['Machine', 'Sum squared', 'Steps with inputs ready']:
                    names = [row.td.get_text(strip=True) for row in table.select('tbody tr')]
                    if names != list(sizes) or int(table.select_one('tbody tr td:nth-child(2)').text) != 2 * sizes['ZX01']:
                        raise ValueError('Mismatched machines in the worked examples')
                    table['class'] = 'zx-reuse'
                elif headers == ['Latest value', 'Inputs', 'ZX01 bytes']:
                    table['class'] = 'zx-pairs'
                    for row in table.select('tbody tr'):
                        cells = [cell.get_text(strip=True) for cell in row.select('td')]
                        newest = int(cells[0][1:])
                        left, right = (int(value[1:]) for value in cells[1].split(' + '))
                        if not 0 <= min(left, right) <= max(left, right) <= newest < 2**32 - 1:
                            raise ValueError('Unrepresentable pair of input values')
                        encoded = bytes.fromhex(cells[2])
                        if len(encoded) not in (4, 6, 10):
                            raise ValueError('Invalid compact addition example')
                        row['data-bytes'] = encoded.hex(' ')
                        row['data-values'] = f'{newest} {left} {right}'
                elif headers[0] in ('Stored bytes', 'Gzip bytes'):
                    table['class'] = 'zx-storage'
                    table['data-unit'] = headers[0].split()[0].lower()
                elif headers == ['Part', 'Bytes', 'What it pays for']:
                    table['class'] = 'zx-breakdown'
                elif headers == ['Machine', 'Read', 'Add', 'End', 'Total']:
                    for row in table.select('tbody tr'):
                        name, read, add, end, total = (cell.get_text(strip=True) for cell in row.select('td'))
                        if int(add) != sizes[name] or int(total) != int(read) + int(add) + int(end):
                            raise ValueError(f'Inconsistent calculation size for {name}')
                        if name == 'ZX01' and int(total) != len(block) - 5:
                            raise ValueError('Calculation differs from checked block')
                    table['class'] = 'zx-cost'
                    table['aria-label'] = 'Instruction bytes from two integer arguments to the returned sum'
                elif headers == ['Header', 'First input', 'Second input']:
                    raw = bytes.fromhex(' '.join(c.text for c in table.select('tbody td')))
                    if raw != block[4:8]:
                        raise ValueError('Comparison differs from checked add instruction')
                    table['class'] = 'zx-encoding'
                elif headers == ['Bytes', 'JVM instruction', 'Stack after']:
                    table.replace_with(jvm_trace(table))
                    continue
                elif headers in (['JVM byte', 'Bits', 'Holds'], ['Header bits', 'Field', 'Holds']):
                    table.replace_with(bit_figure(table, block))
                    continue
                elif headers in (['Type', 'JVM add', 'ZX01 add'], ['Constant', 'JVM code', 'JVM constant pool', 'ZX01'],
                                 ['Local', 'JVM bytes', 'Instruction'], ['Pool entry', 'Bytes', 'Holds'],
                                 ['Method part', 'Bytes', 'Holds'], ['ZX01 block part', 'Bytes', 'Holds']):
                    byte_table(table, headers, block)
                elif headers == ['Machine', 'Read', 'Do', 'Write']:
                    table.replace_with(pair_diagram(table, sizes))
                    continue
            if book in ('guide', 'library-layout') and headers[0] == 'Offset':
                table['class'] = 'zx-offsets'
                for cell in table.select('tbody tr td:first-child'):
                    cell.string.wrap(doc.new_tag('a', href=f'#{LIBRARY}/byte-' + cell.get_text(strip=True)))
            if book == 'guide' and headers == ['Word', 'Meaning']:
                for row in table.select('tbody tr'):
                    row['id'] = 'guide/term-' + row.td.get_text(strip=True).lower().replace(' ', '-')
                    row.td.string.wrap(doc.new_tag('a', href='#' + row['id']))
            if book == 'reference' and headers[:2] == ['Decimal', 'Operation']:
                table['class'] = 'zx01-ops'
                for row in table.select('tbody tr'):
                    row['data-k'] = row.get_text(' ', strip=True).lower()
                    row['id'] = 'reference/opcode-' + row.td.get_text(strip=True)
                    link = doc.new_tag('a', href='#' + row['id'])
                    link.string = row.td.get_text(strip=True)
                    row.td.clear()
                    row.td.append(link)
                controls = BeautifulSoup('<div class="zx01-ops-wrap"><input id="zx01-ops-q" type="search" '
                                         'aria-label="Filter operations" placeholder="Filter operations">'
                                         '<p class="zx01-ops-count" role="status"></p></div>', 'html.parser')
                table.insert_before(controls)
            table.wrap(doc.new_tag('div', attrs={'class': 'zx-scroll', 'tabindex': '0'}))
        if book == 'compare':
            check_storage_tables(doc)
        if book == 'reference' and len(doc.select('.zx01-ops')) != 1:
            raise ValueError('Expected one opcode table in the public reference')
        return f'<article class="zx-book" id="{route}">{doc}</article>'

    def navigation(self, printing, appendix=False):
        links = ''.join(f'<a class="level-{level}" href="#{key}">{escape(title)}</a>'
                        for level, key, title in self.contents if not printing or level <= 2)
        if printing:
            return f'<nav class="zx-contents">{links}</nav>'
        examples = '<a href="#appendix/sdk-layout">SDK examples</a>' if appendix else ''
        tabs = ''.join(f'<a id="tab-{key}" href="#{key}" aria-controls="panel-{key}">{title}</a>'
                       for key, (title, _) in CHAPTERS.items())
        return ('<div class="zx-tools"><nav class="zx-route" aria-label="Specification tabs">'
                + tabs + '</nav>'
                '<details class="zx-index"><summary aria-label="Contents and search">'
                '<svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" '
                'fill="none" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>'
                '<span>Contents and search</span></summary>'
                '<input type="search" aria-label="Search the specification" placeholder="Try padding or signature">'
                '<p role="status"></p><nav class="zx-contents" aria-label="Specification sections">'
                + examples + links + '</nav></details><!-- print-control --></div>')

    def walkthrough(self, vector):
        paths = self.contract['examples']
        library = (SOURCE / paths['library']).read_bytes()
        layout = json.loads((SOURCE / paths['layout']).read_text())
        if library != vector or layout['bytes'] != len(vector) or layout['format'] != 1:
            raise ValueError('Public library, layout and specification vector disagree')
        items = []
        start = 0
        for field in layout['fields']:
            end = start + field['bytes']
            data = library[start:end]
            if field['offset'] != start or not data or bytes.fromhex(field['hex']) != data:
                raise ValueError(f'Incorrect public annotation at byte {start}')
            label = escape(field['field'])
            meaning = escape(field['meaning'])
            items.append(f'<li id="{LIBRARY}/byte-{start}" data-offset="{start}"><a href="#{LIBRARY}/byte-{start}">'
                         f'<small>{start} · {label}</small><code>{data.hex(" ")}</code></a><p>{meaning}</p></li>')
            start = end
        if start != len(library):
            raise ValueError('The public walkthrough omits bytes')
        library_walk = f'''<div id="{LIBRARY}" data-example="library"><div class="zx-file-title"><h2>Inside library.zx</h2>
          <span>{len(library)} bytes · {len(items)} words</span></div>
          <p>This file has no source code. Its bytes are written by hand, as the smallest valid library.</p>
          {file_map(layout['fields'], len(library))}
          <p class="zx-map-note">Each stripe holds four bytes. Choose a stripe or use the left and right arrows.</p>
          <p class="zx-paper-note">Read from byte zero. Each pair of hex digits is one byte. Four bytes make a word.</p>
          <div class="zx-lab"><ol>{''.join(items)}</ol>
          <div class="zx-step" hidden><div aria-live="polite" aria-atomic="true">
          <small></small><h3></h3><div class="zx-digits"></div><small class="zx-key"></small><p></p></div>
          <div class="zx-controls"><button type="button">← Back</button><button type="button">Next →</button></div>
          <a href="#{LIBRARY}/execution">Follow execution ↓</a> · <a href="#rules/encoding">Encoding rules</a></div></div>
          <div id="{LIBRARY}/execution" class="zx-loads"><h3>What happens when the library loads?</h3>
          <p>The checker reads the whole file and stops. A runtime that initializes the library
          follows these references. Each reference selects an item in a table. Item zero is the first one.</p>
          {figure('execution', vector)}
          <p>At <a href="#{LIBRARY}/byte-116">116</a> and <a href="#{LIBRARY}/byte-120">120</a>,
          <code>ff ff ff ff</code> means there is no program or view to launch.
          The library prints nothing and opens no window.</p></div>
          <p class="zx-interactive"><a href="assets/zx-spec/library.zx">Download library.zx · {len(library)} bytes</a> ·
          <a href="#rules/reference-vector">Check the original bytes</a> · <a href="#guide">Continue to the guide →</a></p></div>'''
        examples = [(LIBRARY, 'Minimal library', library_walk)]
        for key, manifest in self.explored.items():
            examples.append((f'explore/{key}', manifest['title'], self.example_walk(key, manifest)))
        # Open the first example that has source code.
        options = ''.join(f'<option value="{key}"{" selected" if index == 1 else ""}>{escape(title)}</option>'
                          for index, (key, title, _) in enumerate(examples))
        return ('<div id="explore"><div class="zx-example-picker zx-interactive" hidden>'
                '<label for="zx-example">Example</label><select id="zx-example">' + options + '</select></div>'
                + ''.join(body for _, _, body in examples) + '</div>')

    def example_walk(self, key, manifest):
        """One example: its source in every language, how the images compare, then each image."""
        variants = manifest['variants']
        route = f'explore/{key}'
        rows, links, views, sources, tabs = [], [], [], [], []
        for index, variant in enumerate(variants):
            data = (EXAMPLES / key / variant['file']).read_bytes()
            if len(data) != variant['bytes'] or digest(data) != variant['sha256']:
                raise ValueError(f'{key}/{variant["file"]} differs from its manifest')
            at = f'{route}/{variant["key"]}'
            differs = variant.get('differs')
            tables = dict.fromkeys(t['table'] for t in [*variants[0]['tables'], *variant['tables']])
            same = [table for table in tables if table not in (differs or [])]
            if differs is None:
                compared = '—'
            elif not differs:
                compared = 'Identical'
            elif not same:
                compared = 'Every table differs'
            elif len(differs) <= len(same):
                compared = 'Differs in ' + listing(differs)
            else:
                compared = 'Only ' + listing(same) + (' matches' if len(same) == 1 else ' match')
            rows.append(f'<tr><th scope="row"><a href="#{at}">{escape(variant["language"])}</a></th>'
                        f'<td><code>{escape(variant["source"]["name"])}</code></td>'
                        f'<td>{variant["bytes"]:,}</td><td>{len(variant["modules"])}</td>'
                        f'<td>{variant["functions"]}</td><td>{escape(compared)}</td></tr>')
            links.append(f'<a href="#{at}">{escape(variant["language"])}</a>')
            views.append(self.variant_walk(at, key, variant, data, index > 0))
            source = variant['source']
            tab = f'{route}/source-{variant["key"]}'
            tabs.append(f'<button type="button" role="tab" id="{tab}-tab" aria-controls="{tab}" '
                        f'aria-selected="{"true" if index == 0 else "false"}" '
                        f'tabindex="{0 if index == 0 else -1}" data-language="{escape(variant["key"])}">'
                        f'{escape(variant["language"])}</button>')
            sources.append(f'<div role="tabpanel" id="{tab}" aria-labelledby="{tab}-tab" '
                           f'class="zx-code"{"" if index == 0 else " hidden"}>'
                           f'<p class="zx-code-file"><a href="{escape(source["url"])}">'
                           f'{escape(source["name"])}</a></p>'
                           f'<pre tabindex="0"><code>{escape(source["text"])}</code></pre></div>')
        summary = ''
        if len(variants) > 1:
            first = escape(variants[0]['language'])
            summary = ('<div class="zx-scroll" tabindex="0"><table class="zx-languages-table">'
                       '<thead><tr><th>Language</th><th>Source</th><th>Image bytes</th><th>Modules</th>'
                       f'<th>Functions</th><th>Tables compared with {first}</th></tr></thead>'
                       f'<tbody>{"".join(rows)}</tbody></table></div>'
                       '<nav class="zx-languages zx-interactive" aria-label="Languages">'
                       + ''.join(links) + '</nav>')
        count = f'{len(variants)} languages' if len(variants) > 1 else f'{variants[0]["bytes"]} bytes'
        return f'''<div id="{route}" data-example="{key}">
          <div class="zx-file-title"><h2>{escape(manifest['title'])}</h2><span>{count}</span></div>
          <p>{escape(manifest['description'])}</p>
          <div class="zx-sources"><div class="zx-code-tabs" role="tablist" aria-label="Language">{''.join(tabs)}</div>{''.join(sources)}</div>
          <h3>Compiled {'images' if len(variants) > 1 else 'image'}</h3>{summary}{''.join(views)}</div>'''

    def variant_walk(self, route, key, variant, data, secondary):
        """A language's image: its table map and, when small, every field."""
        source = variant['source']
        name = escape(variant['file'])
        at = 0
        for table in variant['tables']:
            if table['offset'] != at or table['bytes'] <= 0:
                raise ValueError(f'{route} tables leave a gap at byte {at}')
            at += table['bytes']
        if at != len(data):
            raise ValueError(f'{route} tables omit bytes')
        modules = ''
        if len(variant['modules']) > 1:
            modules = ('<p class="zx-modules">Modules: '
                       + ', '.join(f'<code>{escape(module)}</code>' for module in variant['modules'])
                       + '</p>')
        head = f'''<section id="{route}" class="zx-variant" data-variant="{escape(variant['key'])}"
          aria-label="{escape(variant['language'])}"><h3>{escape(variant['language'])} · <code>{escape(source['name'])}</code></h3>
          <p><a href="assets/zx-spec/{escape(key)}/{name}">Download {name} · {len(data):,} bytes</a></p>{modules}'''
        if 'fields' not in variant:
            bars = ''.join(f'<span style="--words:{max(1, table["bytes"] // 4)}"><span>{escape(table["table"])}</span>'
                           f'<span class="zx-stripes" aria-hidden="true"><i></i></span>'
                           f'<small>{table["bytes"]:,} B</small></span>' for table in variant['tables'])
            return (head + f'<div class="zx-map zx-example-map" role="img" aria-label="Table sizes in byte order">'
                    f'{bars}</div><p class="zx-map-note">{len(data):,} bytes in '
                    f'{len(variant["tables"])} tables. Check every field with '
                    f'<code>zx01-check {name}</code>.</p></section>')
        items, groups = [], []
        start = 0
        for field in variant['fields']:
            end = start + field['bytes']
            raw = data[start:end]
            if field['offset'] != start or not raw or raw.hex() != field['hex']:
                raise ValueError(f'Incorrect {route} annotation at {start}')
            anchor = f'{route}/byte-{start}'
            items.append(f'<li id="{anchor}" data-offset="{start}"><a href="#{anchor}">'
                         f'<small>{start} · {escape(field["field"])}</small><code>{raw.hex(" ")}</code></a>'
                         f'<p>{escape(field["meaning"])}</p></li>')
            if not groups or groups[-1][0] != field['table']:
                groups.append((field['table'], []))
            groups[-1][1].append((start, end, anchor))
            start = end
        if start != len(data):
            raise ValueError(f'{route} walkthrough omits bytes')
        bars = []
        for table, fields in groups:
            stripes = ''.join(f'<i data-offset="{offset}"></i>' for offset, _, _ in fields)
            dense = ' zx-dense' if len(fields) > 40 else ''
            bars.append(f'<a href="#{fields[0][2]}" style="--words:{len(fields)}">'
                        f'<span>{escape(table)}</span><span class="zx-stripes{dense}" aria-hidden="true">{stripes}</span>'
                        f'<small>{fields[0][0]}–{fields[-1][1]-1}</small></a>')
        lab = 'zx-lab zx-secondary' if secondary else 'zx-lab'
        return head + f'''<nav class="zx-map zx-example-map" aria-label="File map in byte order">{''.join(bars)}</nav>
          <p class="zx-map-note">{len(items)} fields. Each stripe is one decoded field. Use the left and right arrows to step through every field.</p>
          <div class="{lab}"><ol>{''.join(items)}</ol>
          <div class="zx-step" hidden><div aria-live="polite" aria-atomic="true"><small></small><h3></h3>
          <div class="zx-digits"></div><small class="zx-key"></small><p></p></div>
          <div class="zx-controls"><button type="button">← Back</button><button type="button">Next →</button></div>
          <a href="#rules/encoding">Encoding rules</a></div></div></section>'''
