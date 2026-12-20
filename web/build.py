"""Generate the standalone public reader or embed it in the SDK site shell."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from reader import DOCS, REPO, SOURCE, WEB, Reader, digest, revision

TITLE = 'ZX01 specification'
SPEC = DOCS / 'image.md'

def reference_vector() -> bytes:
    """The 132-byte library from the specification's own reference vector."""
    spec = SPEC.read_text(encoding='utf-8')
    match = re.search(r'^## Reference vector\n.*?^```hex\n(.*?)^```', spec, re.MULTILINE | re.DOTALL)
    if not match:
        raise SystemExit('The specification has no reference vector')
    return bytes.fromhex(''.join(match.group(1).split()))


HEADER = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="The ZX01 portable image: file layout, table references, execution model, instruction set and targets, generated from the compiler's own output.">
  <title>{title} · Ziran</title>{head}
  <link rel="stylesheet" href="assets/zx01.css"><script defer src="assets/zx01.js"></script>
</head>
<body><a class="skip-link" href="#main">Skip to content</a>{header}
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><marker
  id="zx01-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
  orient="auto-start-reverse"><path class="zx01-arrow-head" d="M 0 0 L 10 5 L 0 10 z"
  /></marker></defs></svg>
<main id="main" class="zx01">
  <div class="zx01-intro">
    {dialog}<h1>{title}</h1>
    <p>How does a computer read a file? Open a tiny <code>.zx</code> program and follow
    the numbers from its first letter to its last instruction.</p>
    <nav class="zx-route" aria-label="Explore ZX"><a href="#walk">Read the bytes</a>
    <a href="#guide">Picture guide</a><a href="#image">Format rules</a>
    <a href="#reference">Reference</a>{extra_link}</nav>
    <p class="zx01-pdf-hint">{source}</p>
  </div>
'''

FOOTER = '''</main>
  <footer><nav aria-label="Related pages">
    <a href="#main">Back to top ↑</a>
  </nav></footer>
</body>
</html>
'''


PRINT_HEADER = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ZX01 specification</title>
<link rel="stylesheet" href="assets/zx01.css">

<style>
/* The site palette, pinned to its light values: zx01.css and the diagrams
 * read these variables, and the PDF must not follow a dark scheme. */
:root {
  --site-bg: #f8faf7; --site-surface: #fff; --site-soft: #eaf1eb;
  --site-ink: #182f29; --site-muted: #50655e; --site-line: #d8e3dc;
  --site-accent: #12684f;
  --bg: var(--site-bg); --surface: var(--site-surface); --surface-muted: var(--site-soft);
  --ink: var(--site-ink); --muted: var(--site-muted); --line: var(--site-line);
  --accent: var(--site-accent); --code: var(--site-soft); --card: var(--site-surface);
  --accent-ink: #fff; --rust: #a64e32;
}
body { margin: 0; font: 10pt/1.45 Georgia, "Times New Roman", serif; color: var(--ink); background: #fff; }
h1, h2, h3 { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #101815; }
h1 { font-size: 26pt; margin: 0 0 10pt; }
h2 { font-size: 15pt; margin: 22pt 0 8pt; page-break-after: avoid; }
h3 { font-size: 12pt; margin: 16pt 0 6pt; page-break-after: avoid; }
p { margin: 6pt 0; }
a { color: inherit; text-decoration: none; }
code, pre { font: 8.5pt/1.45 "SFMono-Regular", Menlo, Consolas, monospace; }
pre { white-space: pre-wrap; word-break: break-all; }
.zx01-title-page { page-break-after: always; padding-top: 32mm; }
.zx01-eyebrow { font: 10pt "Helvetica Neue", Helvetica, Arial, sans-serif;
  letter-spacing: 0.18em; text-transform: uppercase; color: #46584e; }
.zx01-title-facts { margin-top: 18mm; }
.zx01-title-facts dt { font: bold 9pt "Helvetica Neue", Helvetica, Arial, sans-serif;
  text-transform: uppercase; letter-spacing: 0.08em; color: #46584e; margin-top: 5mm; }
.zx01-title-facts dd { margin: 1mm 0 0; font-size: 10.5pt; }
section { page-break-inside: auto; }
.zx01-ops-wrap { margin-top: 6pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; }
th, td { border-bottom: 0.5pt solid #ccd6d0; padding: 3pt 5pt; text-align: left;
  vertical-align: top; }
thead th { border-bottom: 1pt solid #17211c; font-size: 8pt;
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; text-transform: uppercase;
  letter-spacing: 0.05em; }
tr { page-break-inside: avoid; }
svg { max-width: 100%; height: auto; }
.zx01-vector, .zx01-hex { white-space: pre-wrap; }
.zx01-open > h3 { margin-top: 14pt; }
.zx01-fact, .zx01-chip { border: 0.5pt solid #ccd6d0; border-radius: 3pt;
  padding: 1pt 4pt; font: 8pt "Helvetica Neue", Helvetica, Arial, sans-serif; }
</style>
</head>
<body>
'''


FORMATS = ('specification', 'a5', 'booklet')
PARTS = ('booklet-cover', 'booklet-fronts', 'booklet-backs')


def render(directory, module):
    subprocess.run(['node', WEB / 'pdf.cjs', directory], check=True)
    subprocess.run([sys.executable, module / 'tools/booklet.py', directory / 'zx01-a5.pdf',
                    directory / 'zx01-booklet.pdf', '--parts', '--map', directory / 'map.json'], check=True)
    mapping = json.loads((directory / 'map.json').read_text())
    artifacts = {'assets/zx-spec/sheets.json': (directory / 'map.json').read_bytes()}
    for name in FORMATS + PARTS:
        pdf = directory / f'zx01-{name}.pdf'
        artifacts[pdf.name] = pdf.read_bytes()
        if name in PARTS:
            continue  # The booklet preview already includes every side of these files.
        subprocess.run(['pdftoppm', '-scale-to', '680', '-jpeg', '-jpegopt', 'quality=82',
                        pdf, directory / name], check=True)
        for image in directory.glob(f'{name}-*.jpg'):
            number = int(image.stem.split('-')[-1])
            artifacts[f'assets/zx-spec/{name}-{number}.jpg'] = image.read_bytes()
    if counts(artifacts)['booklet'] != len(mapping['sides']) or counts(artifacts)['a5'] != mapping['pages']:
        raise ValueError('Print module page map differs from rendered previews')
    return artifacts


def counts(artifacts):
    return {name: sum(key.startswith(f'assets/zx-spec/{name}-') for key in artifacts) for name in FORMATS}


def bundle():
    glue = subprocess.check_output(['node', '-e', '''const esbuild = require(require.resolve('esbuild', {paths:[require('node:path').dirname(process.argv[1])]}));
        process.stdout.write(esbuild.buildSync({entryPoints:[process.argv[1]],absWorkingDir:require('node:path').dirname(process.argv[1]),bundle:true,
          write:false,format:'iife',target:'es2020'}).outputFiles[0].contents)''', WEB / 'print.ts'])
    return (WEB / 'zx01.js').read_bytes() + glue


def publish(output, module, head='', header='', appendix=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--print-module', type=Path, default=module)
    parser.add_argument('--preview', action='store_true', help='Standalone only. Allow uncommitted web styling.')
    args = parser.parse_args()
    if appendix and args.preview:
        parser.error('SDK output requires a committed web reader')
    if not args.print_module:
        parser.error('Supply --print-module /path/to/print')
    reader = Reader(revision(args.preview))
    vector = reference_vector()
    walk = reader.walkthrough(vector)
    extra, assets = appendix(vector) if appendix else (lambda printing: '', {})
    outputs = {**reader.assets, **assets, 'assets/zx01.css': (WEB / 'zx01.css').read_bytes(),
               'assets/zx01.js': bundle()}
    source = f'<a href="{REPO}/src/commit/{reader.commit}">ziran/zx-spec · {reader.commit[:12]}</a>'

    if args.preview:
        source += ' · Uncommitted web preview'
    if not head:
        head = '<style>' + (WEB / 'standalone.css').read_text() + '</style>'

    def body(printing):
        return reader.navigation(printing) + walk + ''.join(reader.books.values()) + extra(printing)

    tiles = ''.join(f'<span>{chr(byte)}<small>{byte:02x}</small></span>' for byte in vector[:4])
    title = f'''<article class="zx01-title-page">
      <p class="zx01-eyebrow">Ziran · portable image format</p>
      <h1>{TITLE}</h1>
      <p class="zx-tagline">How four bytes tell a computer what it’s opening</p>
      <div class="zx-cover-tiles">{tiles}</div>
      <p>Read the letters above each pair of digits. Together they spell the name of the file format.</p>
      <p class="zx-credit">Illustrated guide and technical reference · {source}<br><code>{reader.commit}</code></p>
    </article>'''
    printable = body(True).replace('href="assets/', 'href="https://ziran-lang.org/assets/')
    document = PRINT_HEADER + title + printable + '</body></html>'
    # Chromium embeds timestamps. Bind every PDF and preview to reproducible inputs.
    inputs = digest(document.encode() + outputs['assets/zx01.css'] + (WEB / 'pdf.cjs').read_bytes()
                    + (args.print_module / 'tools/booklet.py').read_bytes()
                    + (args.print_module / 'booklet.ts').read_bytes())
    if args.check:
        artifacts = {f'zx01-{name}.pdf': (output / f'zx01-{name}.pdf').read_bytes()
                     for name in FORMATS + PARTS}
        artifacts['assets/zx-spec/sheets.json'] = (output / 'assets/zx-spec/sheets.json').read_bytes()
        for image in (output / 'assets/zx-spec').glob('*.jpg'):
            artifacts[image.relative_to(output).as_posix()] = image.read_bytes()
    else:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for name, data in outputs.items():
                path = directory / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (directory / 'print.html').write_text(document)
            artifacts = render(directory, args.print_module)
    dialog = (WEB / 'print.html').read_text()
    mapping = json.loads(artifacts['assets/zx-spec/sheets.json'])
    dialog = dialog.replace('value="booklet"', f"value=\"booklet\" data-map='{json.dumps(mapping)}'")
    for name, count in counts(artifacts).items():
        dialog = dialog.replace(f'value="{name}"', f'value="{name}" data-pages="{count}"')
    extra_link = '<a href="#layout">SDK examples</a>' if appendix else ''
    page = (HEADER.format(title=TITLE, head=head, header=header, dialog=dialog, source=source,
                          extra_link=extra_link) + body(False) + FOOTER)
    ids = re.findall(r' id="([^"]+)"', page)
    missing = set(re.findall(r'href="#([^"]+)"', page)) - set(ids)
    if missing or len(ids) != len(set(ids)):
        raise ValueError(f'Duplicate anchors or missing section links: {missing}')
    hashes = {name: digest(data) for name, data in artifacts.items()}
    page += f'<!-- print-input {inputs} outputs {digest(json.dumps(hashes, sort_keys=True).encode())} -->\n'
    outputs['zx.html'] = page.encode()
    if revision(args.preview) != reader.commit:
        raise SystemExit('Public specification changed during generation')
    if args.check:
        for name, expected in outputs.items():
            path = output / name
            actual = path.read_bytes() if path.exists() else None
            if name == 'zx.html' and actual:
                actual = re.sub(rb'(\.(?:js|css))\?v=[0-9a-f]{12}"', rb'\1"', actual)
            if actual != expected:
                raise SystemExit(f'Stale {name} or print artifacts for {reader.commit}. Regenerate the reader.')
    else:
        for name, content in {**outputs, **artifacts}.items():
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        for path in (output / 'assets/zx-spec').glob('*.jpg'):
            if path.relative_to(output).as_posix() not in artifacts and path.stem.split('-')[0] in FORMATS:
                path.unlink()
    print(f'ziran/zx-spec {reader.commit} · PDF pages {counts(artifacts)}')


if __name__ == '__main__':
    publish(SOURCE / 'build/web', None)
