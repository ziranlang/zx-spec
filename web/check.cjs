const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { pathToFileURL, fileURLToPath } = require("node:url");
const fs = require("node:fs");
const url = pathToFileURL(
  require("node:path").resolve(__dirname, "../build/web/zx.html")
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
            count: document.querySelectorAll(".zx-lab li").length,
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
        assert.equal(state.count, 33);
        assert(state.ops > 30);

        await page.locator("#zx-print").press("Enter");
        const dialog = page.locator("#zx-print-dialog");
        assert(await dialog.isVisible());
        assert(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
        await page.keyboard.press("ArrowDown");
        await page.keyboard.press("ArrowDown");
        assert.equal(
          await dialog.locator("input:checked").getAttribute("value"),
          "booklet"
        );
        for (const name of ["specification", "a5", "booklet"]) {
          await dialog.locator(`input[value=${name}]`).check();
          assert(
            (await dialog.locator(".zx-controls a").getAttribute("href")).endsWith(
              `zx01-${name}.pdf`
            )
          );
          assert.equal(await dialog.locator("#zx-booklet-parts").isVisible(), name === "booklet");
          assert(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
          await dialog.locator(".zx-preview button").last().press("Enter");
          await dialog.locator("img").evaluate((i) => i.decode());
          assert(
            (await dialog.locator("img").getAttribute("src")).endsWith(`${name}-2.jpg`)
          );
          await dialog.locator(".zx-preview button").first().click();
          await dialog.locator("img").evaluate((i) => i.decode());
        }

        const parts = dialog.locator("#zx-booklet-parts a[download]");
        assert.equal(await parts.count(), 3);
        const sheetMap = JSON.parse(await dialog.locator("input[value=booklet]").getAttribute("data-map"));
        for (const [i, name] of ["cover", "fronts", "backs"].entries()) {
          const link = parts.nth(i);
          assert.equal(await link.getAttribute("href"), `zx01-booklet-${name}.pdf`);
          assert.equal(await link.locator("small").innerText(),
            i === 0 ? "Both sides" : `${sheetMap.sheets - 1} inside sheets`);
          const file = fileURLToPath(await link.evaluate((a) => a.href));
          assert.equal(fs.readFileSync(file).subarray(0, 5).toString(), "%PDF-");
        }

        await page.keyboard.press("Escape");
        assert(!(await dialog.isVisible()));
        assert.equal(await page.evaluate(() => document.activeElement.id), "zx-print");
        await page.locator("#zx-print").click();
        await dialog.locator("form button").click();
        assert(!(await dialog.isVisible()));
        await page.locator("#byte-0 a").focus();
        await page.keyboard.press("ArrowRight");
        assert.equal(
          await page.locator("[aria-current=step]").getAttribute("href"),
          "#byte-4"
        );
        await page.keyboard.press("End");
        assert.equal(
          await page.locator("[aria-current=step]").getAttribute("href"),
          "#byte-128"
        );
        await page.keyboard.press("Home");
        await page.locator(".zx-controls button").last().click();
        assert.equal(
          await page.locator("[aria-current=step]").getAttribute("href"),
          "#byte-4"
        );
        await page.goto(url + "#byte-108");
        await page.waitForSelector("#byte-108 [aria-current=step]");
        assert.match(await page.locator(".zx-step p").textContent(), /82/);
        const path = page.locator(".zx-execution a");
        assert.deepEqual(
          await path.evaluateAll((links) => links.map((link) => link.hash)),
          ["#byte-116", "#byte-60", "#byte-96", "#byte-108"]
        );
        for (const link of await path.all()) {
          const href = await link.getAttribute("href");
          await link.click();
          await page.waitForSelector(`${href} a[aria-current=step]:focus`);
        }
        const instruction = await page.locator(".zx-instruction code").allTextContents();
        assert.equal(instruction.join(" "), "52 00 00 00");
        assert(await page.locator(".zx-figure, .zx-lab li small").evaluateAll(
          (nodes) => nodes.every((node) => node.scrollWidth <= node.clientWidth + 1)
        ));
        await page.locator(".zx-index summary").press("Enter");
        await page.locator(".zx-index input").fill("padding");
        await page.locator('.zx-index a[href="#image-encoding"]').click();
        assert(page.url().endsWith("#image-encoding"));
        await page.locator("#zx01-ops-q").fill("return");
        assert(await page.locator("#opcode-82").isVisible());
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
