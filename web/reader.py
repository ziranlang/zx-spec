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
        self.contents = []
        self.documents = {Path(name).stem: SOURCE / name for name in self.contract['documents'].values()}
        for book in dict.fromkeys(['guide', 'image', 'reference', *self.documents]):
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
        for table in doc.select('table'):
            headers = [cell.get_text(strip=True) for cell in table.select('thead th')]
            if book == 'guide' and headers[:2] == ['Offset', 'Bytes on disk']:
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
        if book == 'reference' and len(doc.select('.zx01-ops')) != 1:
            raise ValueError('Expected one opcode table in the public reference')
        return f'<article class="zx-book" id="{book}">{doc}</article>'

    def navigation(self, printing):
        links = ''.join(f'<a class="level-{level}" href="#{key}">{escape(title)}</a>'
                        for level, key, title in self.contents if not printing or level <= 2)
        if printing:
            return f'<nav class="zx-contents">{links}</nav>'
        return ('<details class="zx-index"><summary>Find a definition</summary>'
                '<input type="search" aria-label="Search the specification" placeholder="Try padding or signature">'
                '<p role="status"></p><nav class="zx-contents" aria-label="Specification sections">'
                + links + '</nav></details>')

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
            items.append(f'<li id="byte-{start}"><a href="#byte-{start}"><small>{start} · {label}</small>'
                         f'<code>{data.hex(" ")}</code></a><p>{meaning}</p></li>')
            start = end
        if start != len(library):
            raise ValueError('The public walkthrough omits bytes')
        return f'''<div id="walk"><h2>Read a tiny program</h2>
          <p>Each pair of digits is one byte. Start at zero. Pick a box to see what the computer finds.</p>
          <div class="zx-lab"><ol>{''.join(items)}</ol>
          <div class="zx-step" hidden><div aria-live="polite" aria-atomic="true">
          <small></small><h3></h3><div class="zx-digits"></div><p></p></div>
          <div class="zx-controls"><button type="button">← Back</button><button type="button">Next →</button></div>
          <a href="#image-encoding">How bytes fit together</a></div></div>
          <p><a href="assets/zx-spec/library.zx">Download library.zx · {len(library)} bytes</a> ·
          <a href="#image-reference-vector">Check the original bytes</a> · <a href="#guide">Continue to the guide →</a></p></div>'''
