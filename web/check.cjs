const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { pathToFileURL, fileURLToPath } = require("node:url");
const fs = require("node:fs");
const url = pathToFileURL(
  require("node:path").resolve(
    process.env.ZX_READER ||
      require("node:path").join(__dirname, "../build/web/zx.html")
  )
).href;
(async () => {
  const browser = await chromium.launch({
    executablePath: "/usr/bin/chromium",
    headless: true
  });
  try {
    for (const width of [1280, 375, 320])
      for (const colorScheme of ["light", "dark"]) {
        const context = await browser.newContext({
          colorScheme,
          viewport: { width, height: width > 700 ? 900 : 812 },
          isMobile: width < 700,
          hasTouch: width < 700
        });
        const page = await context.newPage();
        page.setDefaultTimeout(3500);
        const errors = [];
        page.on("pageerror", (e) => errors.push(e.message));
        page.on("requestfailed", (r) => errors.push(r.url()));
        await page.goto(url);
        await page.addStyleTag({ content: "html{scroll-behavior:auto!important}" });
        const state = await page.evaluate(() => {
          const links = [...document.querySelectorAll("[href],[src]")].map(
            (el) =>
              new URL(
                el.getAttribute("href") || el.getAttribute("src"),
                document.baseURI
              )
          );
          return {
            width: document.documentElement.scrollWidth,
            theme: matchMedia("(prefers-color-scheme: dark)").matches
              ? "dark"
              : "light",
            missing: links
              .filter(
                (u) =>
                  u.hash &&
                  u.pathname === location.pathname &&
                  !document.getElementById(u.hash.slice(1))
              )
              .map((u) => u.hash),
            local: [
              ...new Set(
                links.filter((u) => u.protocol === "file:").map((u) => u.pathname)
              )
            ],
            broken: [...document.images]
              .filter((i) => i.src && !i.naturalWidth)
              .map((i) => i.src),
            count: document.querySelectorAll('[id="explore/library"] .zx-lab li').length,
            ops: document.querySelectorAll(".zx01-ops tbody tr").length
          };
        });
        console.log(
          width,
          colorScheme,
          state.width,
          state.count,
          state.ops,
          state.local.length,
          state.missing,
          state.broken,
          errors
        );
        assert.equal(state.theme, colorScheme);
        assert(state.width <= width);
        assert.deepEqual(state.missing, []);
        assert.deepEqual(state.broken, []);
        for (const filename of state.local) assert(fs.existsSync(filename), filename);
        assert.equal(state.count, 32);
        assert(state.ops > 30);

        await page.locator("#zx-print").press("Enter");
        const dialog = page.locator("#zx-print-dialog");
        const waitForPreview = () =>
          dialog.locator("img").evaluate((img) => img.decode());
        assert(await dialog.isVisible());
        await waitForPreview();
        assert(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
        const editions = dialog.locator("#zx-edition");
        assert.equal(await editions.inputValue(), "explore");
        assert.equal(await editions.locator("option").count(), 13);
        await editions.selectOption("all");
        await waitForPreview();
        await dialog.locator("input:checked").focus();
        await page.keyboard.press("ArrowDown");
        await waitForPreview();
        await page.keyboard.press("ArrowDown");
        await waitForPreview();
        assert.equal(
          await dialog.locator("input:checked").getAttribute("value"),
          "booklet"
        );
        for (const name of ["specification", "a5", "booklet"]) {
          await dialog.locator(`input[value=${name}]`).check();
          await waitForPreview();
          assert(
            (await dialog.locator(".zx-controls a").getAttribute("href")).endsWith(
              `zx01-${name}.pdf`
            )
          );
          assert.equal(
            await dialog.locator("#zx-booklet-parts").isVisible(),
            name === "booklet"
          );
          assert(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
          await dialog.locator(".zx-preview button").last().press("Enter");
          await waitForPreview();
          assert(
            (await dialog.locator("img").getAttribute("src")).endsWith(`${name}-2.jpg`)
          );
          await dialog.locator(".zx-preview button").first().click();
          await waitForPreview();
        }

        const parts = dialog.locator("#zx-booklet-parts a[download]");
        assert.equal(await parts.count(), 3);
        const sheetMap = JSON.parse(
          await editions.locator("option:checked").getAttribute("data-edition")
        ).map;
        for (const [i, name] of ["cover", "fronts", "backs"].entries()) {
          const link = parts.nth(i);
          assert.equal(await link.getAttribute("href"), `zx01-booklet-${name}.pdf`);
          assert.equal(
            await link.locator("small").innerText(),
            i === 0 ? "Both sides" : `${sheetMap.sheets - 1} inside sheets`
          );
          const file = fileURLToPath(await link.evaluate((a) => a.href));
          assert.equal(fs.readFileSync(file).subarray(0, 5).toString(), "%PDF-");
        }

        await page.keyboard.press("Escape");
        assert(!(await dialog.isVisible()));
        assert.equal(await page.evaluate(() => document.activeElement.id), "zx-print");
        await page.locator("#zx-print").click();
        await waitForPreview();
        await dialog.locator("form button").click();
        assert(!(await dialog.isVisible()));
        const tabs = page.locator('.zx-route [role="tab"]');
        assert.equal(await tabs.count(), 6);
        for (const id of ["explore", "guide", "compare", "rules", "reference", "appendix"]) {
          await page.locator(`#tab-${id}`).click();
          await page.waitForSelector(`#panel-${id}:visible`);
          assert.equal(await page.locator(".zx-panel:visible").count(), 1);
          assert.equal(
            await page.locator(".zx-route [aria-selected=true]").getAttribute("id"),
            `tab-${id}`
          );
          assert(
            await page.evaluate(
              () => document.documentElement.scrollWidth <= innerWidth
            )
          );
          await page.locator("#zx-print").click();
          assert.equal(await editions.inputValue(), id);
          await waitForPreview();
          for (const name of ["specification", "a5", "booklet"]) {
            await dialog.locator(`input[value=${name}]`).check();
            await waitForPreview();
            assert.equal(
              await dialog.locator(".zx-controls a").getAttribute("href"),
              `assets/zx-spec/print/${id}/zx01-${name}.pdf`
            );
            assert(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
          }
          await page.keyboard.press("Escape");
        }
        await page.locator("#tab-appendix").press("Home");
        await page.waitForSelector("#panel-explore:visible");
        await page.locator("#tab-explore").press("ArrowRight");
        await page.waitForSelector("#panel-guide:visible");
        await page.locator("#tab-compare").click();
        const chart = page.locator(".zx-comparison a");
        await chart.first().waitFor({ state: "visible" });
        assert.deepEqual(
          await chart.evaluateAll((rows) =>
            rows.map((row) => row.querySelectorAll("i").length)
          ),
          [4, 5, 1, 1, 1, 4]
        );
        const choose = page.locator("#compare .zx-choices").first().locator("button");
        await choose.last().press("Enter");
        assert.deepEqual(
          await chart.evaluateAll((rows) =>
            rows.map((row) => row.querySelectorAll("i").length)
          ),
          [8, 10, 3, 6, 3, 16]
        );
        assert.equal(await choose.last().getAttribute("aria-pressed"), "true");
        await choose.first().click();
        const packing = page.locator(".zx-packing");
        const input = packing.locator("select");
        const strips = packing.locator(".zx-blocks");
        assert(
          await input.evaluate((select) => {
            const context = document.createElement("canvas").getContext("2d");
            const style = getComputedStyle(select);
            context.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
            const room =
              select.clientWidth -
              parseFloat(style.paddingLeft) -
              parseFloat(style.paddingRight) -
              20;
            return Array.from(select.options).every(
              (option) => context.measureText(option.text).width <= room
            );
          }),
          "Every input pair and its latest value must be readable"
        );
        const encodings = [
          "0c820100",
          "0c820100",
          "0c92e7030000",
          "0ca200000100ffff0000"
        ];
        for (const [index, hex] of encodings.entries()) {
          await input.selectOption({ index });
          assert.equal(await strips.count(), 1);
          assert.equal(await strips.textContent(), hex);
          assert.equal(await strips.locator("code").count(), hex.length / 2);
          assert(await packing.evaluate((e) => e.scrollWidth <= e.clientWidth + 1));
        }
        const cost = page.locator("#compare .zx-cost");
        await cost.waitFor({ state: "visible" });
        assert.deepEqual(
          await cost
            .locator("tbody tr")
            .evaluateAll((rows) =>
              rows.map((row) =>
                Array.from(row.cells, (cell) => cell.textContent.trim())
              )
            ),
          [
            ["ZX01", "0", "4", "3", "7"],
            ["Wasm", "4", "1", "1", "6"],
            ["JVM", "2", "1", "1", "4"]
          ]
        );
        assert(
          await cost.evaluate(
            (table) => table.scrollWidth <= table.parentElement.clientWidth + 1
          )
        );
        for (const row of (await chart.all()).slice(1)) {
          const route = (await row.getAttribute("href")).slice(1);
          const key = route.replaceAll("/", "-");
          await row.click();
          await page.waitForSelector(`[id="${route}"]:visible`);
          assert.equal(await page.locator(".zx-match:visible").count(), 1);
          assert.equal(await page.locator(".zx-match:visible .zx-lane").count(), 2);
          assert(
            await page
              .locator(".zx-match:visible .zx-lane")
              .evaluateAll((nodes) =>
                nodes.every((node) => node.scrollWidth <= node.clientWidth + 1)
              )
          );
          assert(
            await page.locator("#zx-print").evaluate((button) => {
              const rect = button.getBoundingClientRect();
              return rect.top >= -1 && rect.bottom <= innerHeight;
            })
          );
          await page.locator("#zx-print").click();
          assert.equal(await editions.inputValue(), key);
          const bookletPath = new URL(`assets/zx-spec/print/${key}/zx01-booklet-fronts.pdf`, url);
          assert.equal(await dialog.locator("#zx-booklet-parts").isVisible(), fs.existsSync(bookletPath));
          await waitForPreview();
          assert.equal(
            await dialog.locator(".zx-controls a").getAttribute("href"),
            `assets/zx-spec/print/${key}/zx01-booklet.pdf`
          );
          await page.keyboard.press("Escape");
        }
        await page.goBack();
        await page.waitForSelector('[id="compare/zx01-and-the-jvm"]:visible');
        // A fragment change reuses the previous document's networkidle state.
        // Load the deep link in a fresh document so reload waits for its assets.
        await page.goto("about:blank");
        await page.goto(url + "#compare/zx01-and-uxn");
        await page.waitForSelector('[id="compare/zx01-and-uxn"]:visible');
        await page.waitForLoadState("networkidle");
        await page.reload();
        await page.waitForSelector('[id="compare/zx01-and-uxn"]:visible');
        const studies = page.locator(".zx-study-links a");
        await studies.nth(1).click();
        const storage = page.locator(".zx-storage-chart");
        await storage.waitFor({ state: "visible" });
        const sizes = storage.locator(".zx-size-row b");
        assert.deepEqual(await sizes.allTextContents(), ["3,596,540", "1,575,151"]);
        assert.doesNotMatch(
          await storage.textContent(),
          /Previous layout|Design study|Baseline|% (?:larger|smaller)/
        );
        for (const option of await storage.locator("option").all()) {
          await storage.locator("select").selectOption(await option.textContent());
          assert.equal(await sizes.count(), 2);
          assert(await storage.evaluate((e) => e.scrollWidth <= e.clientWidth + 1));
        }
        await storage.locator("select").selectOption("Library");
        assert.deepEqual(await sizes.allTextContents(), ["128", "59"]);
        assert.equal(
          await storage.locator(".zx-size-row small").last().textContent(),
          "gzip level 9"
        );
        const measurements = page.locator(".zx-all-sizes summary");
        assert(
          await measurements.evaluate(
            (bar) =>
              bar.clientHeight >= 48 &&
              parseFloat(getComputedStyle(bar).paddingLeft) >= 16 &&
              getComputedStyle(bar, "::after").content !== "none"
          )
        );
        await measurements.click();
        assert.equal(await page.locator(".zx-storage:visible").count(), 2);
        for (const [i, route] of [[1, "compare/real-apps"]]) {
          const key = route.replaceAll("/", "-");
          await studies.nth(i).click();
          await page.waitForSelector(`[id="${route}"]:visible`);
          assert.equal(await page.locator(".zx-study:visible").count(), 1);
          assert(
            await page.evaluate(
              () => document.documentElement.scrollWidth <= innerWidth
            )
          );
          await page.locator("#zx-print").click();
          assert.equal(await editions.inputValue(), key);
          await waitForPreview();
          await page.keyboard.press("Escape");
        }
        await page.goto(url + "#compare/how-does-a-reader-check-branches");
        await page.waitForSelector('[id="compare/zx01-and-webassembly"]:visible');
        await page.locator("#zx-print").click();
        assert.equal(await editions.inputValue(), "compare-zx01-and-webassembly");
        await waitForPreview();
        await page.keyboard.press("Escape");
        await page.locator("#tab-explore").click();
        await page.waitForSelector("#panel-explore:visible");
        const chooser = page.getByLabel("Example", { exact: true });
        assert.deepEqual(await chooser.locator("option").allTextContents(), [
          "Minimal library",
          "Hello World · console",
          "Hello World · window"
        ]);
        await chooser.focus();
        await chooser.press("End");
        await chooser.press("Enter");
        assert.equal(await chooser.inputValue(), "explore/hello-window");
        assert.doesNotMatch(
          await page.locator("#panel-compare").textContent(),
          /What to simplify first|What should ZX01 borrow|What should we measure next/
        );
        // On a host page, the open site menu covers the reader's sticky tabs.
        const menu = page.locator(".site-header .menu-button");
        if ((await menu.count()) && (await menu.isVisible())) {
          await page.evaluate(() => scrollTo(0, 0));
          await menu.click();
          assert(
            await page.evaluate(() => {
              const nav = document.querySelector(".header-nav").getBoundingClientRect();
              const tabs = document.querySelector(".zx-tools").getBoundingClientRect();
              const y =
                (Math.max(nav.top, tabs.top) + Math.min(nav.bottom, tabs.bottom)) / 2;
              return (
                tabs.top < nav.bottom &&
                !!document.elementFromPoint(nav.width / 2, y).closest(".header-nav")
              );
            }),
            "The site menu must open above the reader's tabs"
          );
          await menu.click();
        }
        const languages = {
          "hello-world": ["main.ts", "main.tsx", "main.js", "main.lua", "main.py", "main.java", "main.c"],
          "hello-window": ["main.tsx", "main.jsx", "main.lua", "main.py", "Main.java", "main.c"]
        };
        for (const [key, entries] of Object.entries(languages)) {
          await chooser.selectOption(`explore/${key}`);
          const view = page.locator(`[id="explore/${key}"]`);
          assert.equal(await page.locator("[data-example]:visible").count(), 1);
          assert(await view.isVisible());
          const routes = await view
            .locator("[data-variant]")
            .evaluateAll((nodes) => nodes.map((node) => node.id));
          assert.equal(routes.length, entries.length);
          // One tab per language shows that file, byte for byte as compiled.
          const manifest = JSON.parse(
            fs.readFileSync(`${__dirname}/../examples/${key}/example.json`)
          );
          assert.deepEqual(
            manifest.variants.map((variant) => variant.source.name),
            entries
          );
          assert.equal(await view.locator(".zx-languages, .zx-languages-table").count(), 0);
          assert.equal(await view.getByRole("tablist").count(), 1);
          const tabs = view.locator('.zx-code-tabs [role="tab"]');
          assert.deepEqual(
            await tabs.allTextContents(),
            manifest.variants.map((variant) => variant.language)
          );
          for (const [index, variant] of manifest.variants.entries()) {
            await tabs.nth(index).click();
            assert.equal(await tabs.nth(index).getAttribute("aria-selected"), "true");
            assert.deepEqual(await view.locator("[data-variant]:visible").evaluateAll(
              nodes => nodes.map(node => node.dataset.variant)), [variant.key]);
            assert.equal(new URL(page.url()).hash, "#" + routes[index]);
            assert.deepEqual(await view.locator(".zx-code:visible pre").allTextContents(), [
              variant.source.text,
            ]);
          }
          await tabs.first().click();
          for (const route of routes) {
            await page.goto(url + "#" + route);
            const variant = page.locator(`[id="${route}"]`);
            await variant.waitFor({ state: "visible" });
            assert.equal(await view.locator("[data-variant]:visible").count(), 1);
            assert.equal(await chooser.inputValue(), `explore/${key}`);
            assert.equal(await view.locator('[role="tab"][aria-selected="true"]').getAttribute("data-language"),
              await variant.getAttribute("data-variant"));
            const download = variant.getByRole("link", { name: /^Download/ });
            const image = fs.readFileSync(new URL(await download.getAttribute("href"), url));
            assert.equal(image.subarray(0, 4).toString(), "ZX01");
            // Every table stays in one row; a narrow map scrolls on its own.
            assert.equal(
              await variant
                .locator(".zx-map > *")
                .evaluateAll(
                  (nodes) =>
                    new Set(nodes.map((node) => Math.round(node.getBoundingClientRect().top)))
                      .size
                ),
              1
            );
            if (await variant.locator(".zx-lab").count()) {
              const bytes = await variant.locator(".zx-lab li code").allTextContents();
              assert.deepEqual(Buffer.from(bytes.join(" ").replaceAll(" ", ""), "hex"), image);
              await variant.locator(".zx-lab li a").first().focus();
              await page.keyboard.press("ArrowRight");
              assert.match(
                await variant.locator(".zx-step small").first().textContent(),
                /Step 2/
              );
              await page.keyboard.press("End");
              assert(await variant.locator(".zx-controls button").last().isDisabled());
              await page.keyboard.press("Home");
              assert(await variant.locator(".zx-controls button").first().isDisabled());
              await variant.locator(".zx-controls button").last().click();
              assert.match(await variant.locator(".zx-step p").textContent(), /revision/);
              assert(page.url().endsWith(`#${route}/byte-4`));
            }
            assert(
              await page.evaluate(
                () => document.documentElement.scrollWidth <= innerWidth
              )
            );
          }
        }
        await chooser.selectOption("explore/library");
        const map = page.locator('[id="explore/library"] .zx-map');
        const selected = map.locator(".is-selected");
        const stripes = map.locator("[data-offset]");
        assert.deepEqual(
          await stripes.evaluateAll((cells) =>
            cells.map((cell) => Number(cell.dataset.offset))
          ),
          Array.from({ length: state.count }, (_, i) => 4 * i)
        );
        assert.equal(await selected.getAttribute("data-offset"), "0");
        assert(
          await map
            .locator("a > span, a > small")
            .evaluateAll((labels) =>
              labels.every((node) => node.scrollWidth <= node.clientWidth + 1)
            )
        );
        assert.equal(
          await stripes.evaluateAll(
            (nodes) => new Set(nodes.map((el) => el.getBoundingClientRect().top)).size
          ),
          1
        );
        await map.locator('[href="#explore/library/byte-76"]').press("Enter");
        assert.equal(await selected.getAttribute("data-offset"), "76");
        await page.keyboard.press("ArrowLeft");
        assert.equal(await selected.getAttribute("data-offset"), "72");
        assert(await map.locator('[href="#explore/library/byte-52"]:focus').count());
        await map.locator('[data-offset="104"]').click();
        assert.equal(await selected.getAttribute("data-offset"), "104");
        assert.match(
          await page.locator('[id="explore/library"] .zx-step p').textContent(),
          /52 00/
        );
        assert.equal(
          await map.locator("[aria-current]").getAttribute("href"),
          "#explore/library/byte-76"
        );
        await map.locator('[href="#explore/library/byte-0"]').press("Enter");
        await page.locator('[id="explore/library/byte-0"] a').focus();
        await page.keyboard.press("ArrowRight");
        assert.equal(
          await page
            .locator('[id="explore/library"] [aria-current=step]')
            .getAttribute("href"),
          "#explore/library/byte-4"
        );
        assert.equal(await selected.getAttribute("data-offset"), "4");
        await page.keyboard.press("End");
        assert.equal(
          await page
            .locator('[id="explore/library"] [aria-current=step]')
            .getAttribute("href"),
          "#explore/library/byte-124"
        );
        assert.equal(await selected.getAttribute("data-offset"), "124");
        await page.keyboard.press("Home");
        await page.locator('[id="explore/library"] .zx-controls button').last().click();
        assert.equal(
          await page
            .locator('[id="explore/library"] [aria-current=step]')
            .getAttribute("href"),
          "#explore/library/byte-4"
        );
        await page.goto(url + "#explore/library/byte-104");
        await page.waitForSelector('[id="explore/library/byte-104"] [aria-current=step]');
        assert.match(
          await page.locator('[id="explore/library"] .zx-step p').textContent(),
          /52 00/
        );
        const path = page.locator(".zx-execution a");
        assert.deepEqual(
          await path.evaluateAll((links) => links.map((link) => link.hash)),
          ["#explore/library/byte-112", "#explore/library/byte-60", "#explore/library/byte-100", "#explore/library/byte-104"]
        );
        for (const link of await path.all()) {
          const href = await link.getAttribute("href");
          await link.click();
          await page.waitForSelector(`[id="${href.slice(1)}"] a[aria-current=step]:focus`);
        }
        await page.locator("#tab-guide").click();
        await page.waitForSelector("#panel-guide:visible");
        const instruction = await page
          .locator(".zx-instruction code")
          .allTextContents();
        assert.equal(instruction.join(" "), "00 01 52 00");
        assert(
          await page
            .locator(".zx-figure, .zx-lab li small")
            .evaluateAll((nodes) =>
              nodes.every((node) => node.scrollWidth <= node.clientWidth + 1)
            )
        );
        await page.locator(".zx-index summary").press("Enter");
        await page.locator(".zx-index input").fill("padding");
        await page.locator('.zx-index a[href="#rules/encoding"]').click();
        assert(page.url().endsWith("#rules/encoding"));
        await page.waitForSelector('[id="rules/encoding"]:visible');
        const encoding = page.locator('.zx-topic:has([id="rules/encoding"])');
        const summary = encoding.locator("summary");
        assert(await encoding.evaluate((topic) => topic.open));
        await page.waitForFunction(() => {
          const top = document
            .querySelector('[id="rules/encoding"]')
            .closest("summary")
            .getBoundingClientRect().top;
          const bottom = document
            .querySelector(".zx-tools")
            .getBoundingClientRect().bottom;
          return top >= bottom && top <= bottom + 24;
        });
        assert(
          await encoding.evaluate((topic) => {
            const outer = topic.getBoundingClientRect();
            const heading = topic.querySelector("h3").getBoundingClientRect();
            const bar = topic.querySelector("summary").getBoundingClientRect();
            const body = topic.querySelector(".zx-topic-body");
            const first = body.firstElementChild.getBoundingClientRect();
            const last = body.lastElementChild.getBoundingClientRect();
            return (
              bar.height >= 48 &&
              heading.left - outer.left >= 15 &&
              Math.abs(heading.left - first.left) <= 1 &&
              first.top - bar.bottom >= 14 &&
              outer.bottom - last.bottom >= 15 &&
              topic.scrollWidth <= topic.clientWidth + 1
            );
          }),
          "Encoding needs aligned, inset text and space above and below its content"
        );
        await summary.press("Space");
        assert(!(await encoding.locator(".zx-topic-body").isVisible()));
        await summary.press("Enter");
        assert(await encoding.locator(".zx-topic-body").isVisible());
        for (const id of ["rules", "reference", "appendix"]) {
          await page.locator(`#tab-${id}`).click();
          await page.waitForSelector(`#panel-${id}:visible`);
          const topics = page.locator(`#panel-${id} .zx-topic`);
          assert(await topics.count());
          assert(
            await topics.evaluateAll((items) =>
              items.every((topic) => {
                const bar = topic.querySelector("summary");
                return (
                  bar.clientHeight >= 48 &&
                  bar.scrollWidth <= bar.clientWidth + 1 &&
                  getComputedStyle(bar, "::after").content !== "none"
                );
              })
            )
          );
        }
        await page.goto(url + "#reference/opcode-index");
        await page.locator("#zx01-ops-q").fill("return");
        assert(await page.locator('[id="reference/opcode-82"]').isVisible());
        assert.deepEqual(errors, []);
        await context.close();
      }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
