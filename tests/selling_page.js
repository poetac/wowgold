// The Bags page's selling record as a reader sees it (tests/test_selling.py runs it when Playwright is installed).
// usage: node tests/selling_page.js <base url>
// Prints one JSON line: at phone and desk width, whether the section is there, its text, its table's rows, script
// errors, and whether the page scrolls sideways.
const { chromium } = require("playwright");
const [base] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [kind, viewport] of [["phone", { width: 390, height: 844 }], ["desk", { width: 1280, height: 900 }]]) {
    const ctx = await browser.newContext({ viewport, locale: "en-US", timezoneId: "America/Phoenix" });
    await ctx.route(/^https?:\/\/(?!127\.0\.0\.1|localhost)/, r => r.abort());    // fonts and links stay out
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
    await page.goto(`${base}/#holdings`, { waitUntil: "networkidle" });
    await page.waitForTimeout(150);
    const seen = await page.evaluate(() => {
      const h2 = [...document.querySelectorAll("#view h2")].find(x => x.textContent === "Your selling record");
      const text = [], rows = [];
      for (let el = h2 && h2.nextElementSibling; el && el.tagName !== "H2"; el = el.nextElementSibling) {
        if (el.tagName === "P") text.push(el.innerText.trim());
        for (const tr of el.querySelectorAll("tbody tr")) rows.push([...tr.cells].map(td => td.innerText.trim()));
      }
      return { shown: !!h2, text, rows, h1: (document.querySelector("main h1") || {}).textContent || "",
        sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth };
    });
    out[kind] = { ...seen, errors };
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(2); });
