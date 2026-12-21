"""Build full, per-tab and one-to-one comparison editions from the reader."""
from html import escape
import json
import re
import subprocess
import sys

from bs4 import BeautifulSoup
from reader import CHAPTERS, WEB

FORMATS = ('specification', 'a5', 'booklet')
PARTS = ('booklet-cover', 'booklet-fronts', 'booklet-backs')
ROOT = 'assets/zx-spec/'


def chapters(reader, walk, extra):
    books = {'walk': walk, **reader.books}
    if sorted(books) != sorted(name for _, names in CHAPTERS.values() for name in names):
        raise ValueError('Each document must appear in exactly one tab')
    sections = {}
    for key, (title, names) in CHAPTERS.items():
        content = ''.join(books[name] for name in names)
        if key == 'appendix':
            content += extra
        sections[key] = (title, content)
    return sections


def screen(sections):
    return ''.join(f'<div id="panel-{key}" class="zx-panel" aria-labelledby="tab-{key}">{content}</div>'
                   for key, (_, content) in sections.items())


def comparisons(html):
    """Keep each machine, the measurements printable on their own."""
    doc = BeautifulSoup(html, 'html.parser')
    def topic(heading):
        body = [str(heading)]
        for element in heading.next_siblings:
            if element.name == 'h3':
                break
            body.append(str(element))
        return ''.join(body)
    for anchor in doc.select('a[aria-label^="Link to "]'):
        anchor.decompose()
    inside = topic(doc.find(id='compare/inside-the-zx01-add'))
    # Print file names flatten the route: compare/zx01-and-dis prints as compare-zx01-and-dis.
    for heading in doc.select('h3[id^="compare/zx01-and-"]'):
        title = heading.get_text(strip=True)
        intro = '<p>Start with 2 and 3. Both machines give 5. Count the addition once the inputs are ready.</p>'
        yield heading['id'].replace('/', '-'), (title, intro + topic(heading) + inside)
    heading = doc.find(id='compare/real-apps')
    yield 'compare-real-apps', (heading.get_text(strip=True), topic(heading))


def print_documents(sections, contents, cover, header, source):
    all_text = ''.join(html for _, html in sections.values())
    editions = {'all': ('Complete specification', cover + contents + all_text), **sections,
                **dict(comparisons(sections['compare'][1]))}
    for key, (title, html) in editions.items():
        if key != 'all':
            # Use web deep links for citations whose targets belong to another chapter.
            ids = set(re.findall(r' id="([^"]+)"', html))
            html = re.sub(r'href="#([^"]+)"', lambda m: m[0] if m[1] in ids else
                          f'href="https://ziran-lang.org/zx#{m[1]}"', html)
            html = (f'<div class="zx-edition"><header>ZX01 · {escape(title)} · {source}</header>'
                    + html + '</div>')
        html = html.replace('href="assets/', 'href="https://ziran-lang.org/assets/')
        yield key, (title, header + html + '</body></html>')


def prefix(key):
    return '' if key == 'all' else f'{ROOT}print/{key}/'


def previews(key):
    return prefix(key) or ROOT


def render(directory, module, editions):
    for key, (_, document) in editions.items():
        (directory / f'print-{key}.html').write_text(document)
        (directory / prefix(key)).mkdir(parents=True, exist_ok=True)
    subprocess.run(['node', WEB / 'pdf.cjs', directory, *editions], check=True)
    artifacts = {}
    for key in editions:
        dest = directory / prefix(key)
        mapping = directory / previews(key) / 'sheets.json'
        subprocess.run([sys.executable, module / 'tools/booklet.py', dest / 'zx01-a5.pdf',
                        dest / 'zx01-booklet.pdf', '--parts', '--map', mapping], check=True)
        artifacts[previews(key) + 'sheets.json'] = mapping.read_bytes()
        for name in FORMATS + PARTS:
            pdf = dest / f'zx01-{name}.pdf'
            if name in PARTS[1:] and not pdf.exists():
                continue  # One physical sheet has no inside sheets.
            artifacts[prefix(key) + pdf.name] = pdf.read_bytes()
            if name in PARTS:
                continue
            subprocess.run(['pdftoppm', '-scale-to', '680', '-jpeg', '-jpegopt', 'quality=82',
                            pdf, dest / name], check=True)
            for image in dest.glob(f'{name}-*.jpg'):
                number = int(image.stem.split('-')[-1])
                artifacts[f'{previews(key)}{name}-{number}.jpg'] = image.read_bytes()
    return artifacts


def existing(output):
    paths = [output / f'zx01-{name}.pdf' for name in FORMATS + PARTS]
    paths += [output / ROOT / 'sheets.json', *(output / ROOT).glob('*.jpg')]
    paths += [p for p in (output / ROOT / 'print').rglob('*') if p.is_file()]
    return {p.relative_to(output).as_posix(): p.read_bytes() for p in paths}


def print_dialog(editions, artifacts):
    options = []
    for key, (title, _) in editions.items():
        mapping = json.loads(artifacts[previews(key) + 'sheets.json'])
        counts = {}
        for name in FORMATS:
            start = previews(key) + name + '-'
            frames = {p for p in artifacts if p.startswith(start) and p.endswith('.jpg')}
            counts[name] = len(frames)
            if not frames or frames != {f'{start}{i}.jpg' for i in range(1, len(frames) + 1)}:
                raise ValueError(f'Missing pages in {key} {name}')
        if counts['booklet'] != len(mapping['sides']) or counts['a5'] != mapping['pages']:
            raise ValueError(f'Incorrect sheet map for {key}')
        for name in FORMATS + PARTS:
            needed = name not in PARTS[1:] or mapping['sheets'] > 1
            if (prefix(key) + f'zx01-{name}.pdf' in artifacts) != needed:
                raise ValueError(f'Incorrect print files for {key} {name}')
        data = json.dumps(dict(pages=counts, map=mapping, path=prefix(key), previews=previews(key)),
                          separators=(',', ':'))
        options.append(f'<option value="{key}" data-edition=\'{data}\'>{escape(title)}</option>')
    return (WEB / 'print.html').read_text().replace('<!-- editions -->', ''.join(options))
