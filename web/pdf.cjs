const { chromium } = require(
  require.resolve("playwright-core", { paths: [process.cwd(), __dirname] })
);
const { pathToFileURL } = require("node:url");
const path = require("node:path");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME || "/usr/bin/chromium"
  });
  try {
    const page = await browser.newPage();
    const dir = process.argv[2];
    for (const key of process.argv.slice(3)) {
      const dest = key === "all" ? dir : path.join(dir, "assets/zx-spec/print", key);
      await page.goto(pathToFileURL(path.join(dir, `print-${key}.html`)).href);
      if (
        !(await page.evaluate(() =>
          [...document.images].every((image) => image.naturalWidth)
        ))
      )
        throw Error("Missing diagram in print");
      for (const [format, name] of [
        ["A4", "specification"],
        ["A5", "a5"]
      ]) {
        await page.pdf({
          path: path.join(dest, `zx01-${name}.pdf`),
          format,
          printBackground: true,
          displayHeaderFooter: true,
          outline: true,
          headerTemplate: "<div></div>",
          footerTemplate:
            '<div style="width:100%;text-align:center;font:8px sans-serif"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
          margin: { top: "12mm", bottom: "14mm", left: "11mm", right: "11mm" }
        });
      }
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
