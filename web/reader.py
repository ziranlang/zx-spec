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
    'walk': ('Explore', ['walk']),
    'guide': ('Guide', ['guide']),
    'compare': ('Compare', ['compare']),
    'image': ('Rules', ['image']),
    'reference': ('Reference', ['reference']),
    'audit': ('Appendix', ['audit', 'integration', 'library-layout']),
}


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
        groups.append(f'<a href="#byte-{first}" style="--words:{(end-first)//4}" '
                      f'aria-label="{label}, bytes {first} to {end-1}. {question}" title="{question}">'
                      f'<span>{label}</span><span class="zx-stripes" aria-hidden="true">{stripes}</span>'
                      f'<small>{first}–{end-1}</small></a>')
    return '<nav class="zx-map" aria-label="File map in byte order">' + ''.join(groups) + '</nav>'


def figure(name, vector):
    if name in FIGURES:
        title, fields = FIGURES[name]
        parts = []
        for offset, label, note in fields:
            marker = '—' if offset is None else f'<a href="#byte-{offset}">Byte {offset}</a>'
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
        body = f'<a href="#byte-{offset}">Byte {offset}</a><div>{cells}{meanings}</div>'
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
            self.assets[f'assets/zx-spec/{path.name}'] = path.read_bytes()
        self.books = {}
        self.contents = [(1, 'walk', 'Inside library.zx'), (2, 'execution', 'How the library loads')]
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
            return '#' + path.stem + ('-' + url.fragment if url.fragment else '')
        if path.suffix == '.h':
            return '#reference-' + path.name.replace('.', '')
        if path.suffix in ('.zx', '.bin', '.svg', '.json'):
            target = f'assets/zx-spec/{path.name}'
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
        for node in doc.select('[id]'):
            node['id'] = book + '-' + node['id']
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
                elif headers == ['Machine', 'Read', 'Do', 'Write']:
                    table.replace_with(pair_diagram(table, sizes))
                    continue
            if book in ('guide', 'library-layout') and headers[0] == 'Offset':
                table['class'] = 'zx-offsets'
                for cell in table.select('tbody tr td:first-child'):
                    cell.string.wrap(doc.new_tag('a', href='#byte-' + cell.get_text(strip=True)))
            if book == 'guide' and headers == ['Word', 'Meaning']:
                for row in table.select('tbody tr'):
                    row['id'] = 'term-' + row.td.get_text(strip=True).lower().replace(' ', '-')
                    row.td.string.wrap(doc.new_tag('a', href='#' + row['id']))
            if book == 'reference' and headers[:2] == ['Decimal', 'Operation']:
                table['class'] = 'zx01-ops'
                for row in table.select('tbody tr'):
                    row['data-k'] = row.get_text(' ', strip=True).lower()
                    row['id'] = 'opcode-' + row.td.get_text(strip=True)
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
        return f'<article class="zx-book" id="{book}">{doc}</article>'

    def navigation(self, printing, appendix=False):
        links = ''.join(f'<a class="level-{level}" href="#{key}">{escape(title)}</a>'
                        for level, key, title in self.contents if not printing or level <= 2)
        if printing:
            return f'<nav class="zx-contents">{links}</nav>'
        examples = '<a href="#layout">SDK examples</a>' if appendix else ''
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
            items.append(f'<li id="byte-{start}" data-offset="{start}"><a href="#byte-{start}"><small>{start} · {label}</small>'
                         f'<code>{data.hex(" ")}</code></a><p>{meaning}</p></li>')
            start = end
        if start != len(library):
            raise ValueError('The public walkthrough omits bytes')
        library_walk = f'''<div id="example-library" data-example="library"><div class="zx-file-title"><h2>Inside library.zx</h2>
          <span>{len(library)} bytes · {len(items)} words</span></div>
          {file_map(layout['fields'], len(library))}
          <p class="zx-map-note">Each stripe holds four bytes. Choose a stripe or use the left and right arrows.</p>
          <p class="zx-paper-note">Read from byte zero. Each pair of hex digits is one byte. Four bytes make a word.</p>
          <div class="zx-lab"><ol>{''.join(items)}</ol>
          <div class="zx-step" hidden><div aria-live="polite" aria-atomic="true">
          <small></small><h3></h3><div class="zx-digits"></div><small class="zx-key"></small><p></p></div>
          <div class="zx-controls"><button type="button">← Back</button><button type="button">Next →</button></div>
          <a href="#execution">Follow execution ↓</a> · <a href="#image-encoding">Encoding rules</a></div></div>
          <div id="execution"><h3>What happens when the library loads?</h3>
          <p>The checker reads the whole file and stops. A runtime that initializes the library
          follows these references. Each reference selects an item in a table. Item zero is the first one.</p>
          {figure('execution', vector)}
          <p>At <a href="#byte-116">116</a> and <a href="#byte-120">120</a>,
          <code>ff ff ff ff</code> means there is no program or view to launch.
          The library prints nothing and opens no window.</p></div>
          <p class="zx-interactive"><a href="assets/zx-spec/library.zx">Download library.zx · {len(library)} bytes</a> ·
          <a href="#image-reference-vector">Check the original bytes</a> · <a href="#guide">Continue to the guide →</a></p></div>'''
        examples = [('example-library', 'Minimal library', library_walk)]
        for key in ('hello-world', 'hello'):
            layout = json.loads((SOURCE / paths[key + '_layout']).read_text())
            data = (SOURCE / paths[key]).read_bytes()
            examples.append((f'example-{key}', layout['title'], self.image_walk(key, data, layout)))
        options = ''.join(f'<option value="{key}">{escape(title)}</option>' for key, title, _ in examples)
        return ('<div id="walk"><div class="zx-example-picker zx-interactive" hidden>'
                '<label for="zx-example">Example</label><select id="zx-example">' + options + '</select></div>'
                + ''.join(body for _, _, body in examples) + '</div>')

    def image_walk(self, key, data, layout):
        items, groups = [], []
        start = 0
        for field in layout['fields']:
            end = start + field['bytes']
            raw = data[start:end]
            if field['offset'] != start or not raw or raw.hex() != field['hex']:
                raise ValueError(f"Incorrect {key} annotation at {start}")
            anchor = f'{key}-byte-{start}'
            items.append(f'<li id="{anchor}" data-offset="{start}"><a href="#{anchor}">'
                         f'<small>{start} · {escape(field["field"])}</small><code>{raw.hex(" ")}</code></a>'
                         f'<p>{escape(field["meaning"])}</p></li>')
            if not groups or groups[-1][0] != field['table']:
                groups.append((field['table'], []))
            groups[-1][1].append((start, end, anchor))
            start = end
        if start != len(data) or layout['bytes'] != len(data):
            raise ValueError(f'{key} walkthrough omits bytes')
        bars = []
        for name, fields in groups:
            stripes = ''.join(f'<i data-offset="{at}"></i>' for at, _, _ in fields)
            bars.append(f'<a href="#{fields[0][2]}" style="--words:{len(fields)}">'
                        f'<span>{escape(name)}</span><span class="zx-stripes" aria-hidden="true">{stripes}</span>'
                        f'<small>{fields[0][0]}–{fields[-1][1]-1}</small></a>')
        return f'''<div id="example-{key}" data-example="{key}">
          <div class="zx-file-title"><h2>Inside {escape(layout['file'])}</h2><span>{len(data)} bytes · {len(items)} fields</span></div>
          <p>{escape(layout['description'])}</p>
          <nav class="zx-map zx-example-map" aria-label="File map in byte order">{''.join(bars)}</nav>
          <p class="zx-map-note">Each stripe is one decoded field. Use the left and right arrows to step through every field.</p>
          <div class="zx-lab"><ol>{''.join(items)}</ol>
          <div class="zx-step" hidden><div aria-live="polite" aria-atomic="true"><small></small><h3></h3>
          <div class="zx-digits"></div><small class="zx-key"></small><p></p></div>
          <div class="zx-controls"><button type="button">← Back</button><button type="button">Next →</button></div>
          <a href="#image-encoding">Encoding rules</a></div></div>
          <p><a href="assets/zx-spec/{escape(layout['file'])}">Download {escape(layout['file'])} · {len(data)} bytes</a></p>
          </div>'''
