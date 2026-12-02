// Headless smoke test of the dashboard (tests/test_site.py runs it when Playwright is installed).
// usage: node tests/site_smoke.js <base url> <pages, comma separated>
// Prints one JSON line: per page, its h1, script errors, and whether the page scrolls sideways on a phone.
const { chromium, devices } = require("playwright");
const [base, pagesArg] = process.argv.slice(2);
const pages = pagesArg.split(",");
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const kind of ["phone", "desk"]) {
    const ctx = await browser.newContext(kind === "phone" ? { ...devices["iPhone 13"] } : { viewport: { width: 1280, height: 900 } });
    await ctx.route(/^https?:\/\/(?!127\.0\.0\.1|localhost)/, r => r.abort());   // offline: fonts and links stay out
    const page = await ctx.newPage();
    let errs = [];
    page.on("pageerror", e => errs.push(e.message));
    page.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errs.push(m.text()); });
    for (const p of pages) {
      errs = [];
      await page.goto(`${base}/#${p}`, { waitUntil: "networkidle" });
      await page.waitForTimeout(150);
      const r = await page.evaluate(() => ({
        h1: (document.querySelector("main h1") || {}).textContent || "",
        text: document.getElementById("view").innerText.length,
        sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        stale: !document.getElementById("stale").hidden,
        fresh: document.getElementById("fresh").textContent,
      }));
      out[`${kind}:${p}`] = { ...r, errors: errs.slice() };
    }
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(2); });
