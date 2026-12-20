# ZX01 web reader

The shared print dependency for this reader is
[ziran/print at 016e4289702b7ca77e78268922d8a3fec875961a](https://git.waozi.xyz/ziran/print/src/commit/016e4289702b7ca77e78268922d8a3fec875961a).
Supply that checkout with `--print-module`. The build binds generated PDFs and
previews to the exact bytes of its booklet.ts planner and tools/booklet.py CLI.

Run from a clean checkout with Python 3.10+, Markdown, beautifulsoup4, Node supporting --experimental-strip-types with esbuild and playwright-core, Chromium (`CHROME` overrides `/usr/bin/chromium`), Poppler `pdftoppm` and a checkout of `ziran/print` with `tools/booklet.py` and its pypdf dependency. Keep that checkout at the same revision when checking outputs. These dependencies are build tools only.

Pinned Python and Node build dependencies are recorded in requirements.txt and
package-lock.json. Install them in this checkout (a Python virtual environment
is recommended):

```sh
python3 -m pip install -r web/requirements.txt
npm ci --prefix web
```

Then build from the repository root:

```sh
make -j1 check-reader
python3 web/build.py --print-module /path/to/print
python3 web/build.py --print-module /path/to/print --check
node web/check.cjs
```

Open `build/web/zx.html`. It reads entirely from local assets. The source link records the exact Git commit. `--preview` permits uncommitted changes confined to `web/` and labels this standalone output. The SDK adapter requires a clean source tree. It supplies site navigation and an optional SDK example appendix. It uses the same renderer for both PDFs and the page.

The browser check uses headless Chromium at 1280, 375 and 320 pixels in light
and dark modes. It checks local assets/anchors, page overflow, byte stepping,
opcode filtering, keyboard navigation, dialog focus and all three PDF previews.
The standalone preview contains no SDK appendix or SDK compiler output.

The six tabs share their text with the PDF editions. Open `#compare` and select
a machine to see its worked example beside ZX01. The print icon selects the
current tab or that individual comparison. Choose **Complete specification**
in **Content** to include every chapter. A4, A5 and folded booklets use the
same source. Each machine comparison includes its own ZX01 explanation. **Real apps**
shows current image and gzip transfer sizes for seven checked inputs. **Design choices**
explains which changes to test. Each can be printed independently. The charts
read the same tables used in the standalone Markdown and PDF editions.

Choose **A5 booklet on A4** for a folded copy. Booklets with more than one
sheet also offer three separate PDFs.
**Cover** contains both sides of the outer sheet, so you can use different paper.
**Fronts** and **Backs** contain the inside sheets in matching order. Pair page 1
of each file, then page 2, and continue toward the centre. Test the first pair
on one sheet before feeding a stack through your printer. Turn the sheet on
the short edge and print at actual size.

The reader builds ordinary A4 and A5 pages and asks the shared print module to impose the A5 PDF on landscape A4. The preview shows each actual PDF side rasterized by Poppler. The browser print action requires a PDF viewer with print support. Save PDF works independently. `--check` rebuilds the page in memory and checks every generated asset and the recorded digests of print inputs, PDFs and previews. It tolerates site asset version query strings.
