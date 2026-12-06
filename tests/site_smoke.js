// Headless smoke test of the dashboard (tests/test_site.py runs it when Playwright is installed).
// usage: node tests/site_smoke.js <base url> <pages, comma separated>
//        node tests/site_smoke.js <base url> --offline <site dir> [screenshot.png]
//        node tests/site_smoke.js <base url> --say <cases.json>
// Prints one JSON line: per page, its h1, script errors, and whether the page scrolls sideways on a phone.
// --offline: an online visit, then no signal (the service worker's saved copy under the blue bar), then a newer
// plan.json and the signal back (the newest data, no bar), then ?sw=off (no worker and no store left).
// --say: what the page's own functions write for hand-made data. cases.json is a list of [function name, argument];
// the line printed has, per case, the text of what the function returned (a string, or an element's summary and its
// first paragraph), so a test can read the sentences for each state without a data set that puts the page in it.
const { chromium, devices } = require("playwright");
const fs = require("fs");
const path = require("path");
const [base, pagesArg, siteDir, shot] = process.argv.slice(2);
const OUTSIDE = /^https?:\/\/(?!127\.0\.0\.1|localhost)/;    // offline: fonts and links stay out

function watch(page) {
  const errs = [];
  page.on("pageerror", e => errs.push(e.message));
  page.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errs.push(m.text()); });
  return errs;
}

async function smoke() {
  const pages = pagesArg.split(",");
  const browser = await chromium.launch();
  const out = {};
  for (const kind of ["phone", "desk"]) {
    const ctx = await browser.newContext(kind === "phone" ? { ...devices["iPhone 13"] } : { viewport: { width: 1280, height: 900 } });
    await ctx.route(OUTSIDE, r => r.abort());
    const page = await ctx.newPage();
    const errs = watch(page);
    for (const p of pages) {
      errs.length = 0;
      await page.goto(`${base}/#${p}`, { waitUntil: "networkidle" });
      await page.waitForTimeout(150);
      const r = await page.evaluate(() => ({
        h1: (document.querySelector("main h1") || {}).textContent || "",
        text: document.getElementById("view").innerText.length,
        sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        stale: !document.getElementById("stale").hidden,
        offline: !document.getElementById("offline").hidden,
        fresh: document.getElementById("fresh").textContent,
        // text a formatter let through: a missing field or a non-finite number shown as words (the fuzz checks it)
        bad: (document.getElementById("view").innerText.match(/\bundefined\b|\bNaN\b|-?Infinity|\[object Object\]|\bnull\b/g) || []).slice(0, 5),
      }));
      out[`${kind}:${p}`] = { ...r, errors: errs.slice() };
    }
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
}

async function offline() {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ ...devices["iPhone 13"], colorScheme: "dark", timezoneId: "America/Phoenix" });
  await ctx.route(OUTSIDE, r => r.abort());
  const page = await ctx.newPage();
  const errs = watch(page);
  const look = async () => ({
    ...(await page.evaluate(() => ({
      h1: (document.querySelector("main h1") || {}).textContent || "",
      text: document.getElementById("view").innerText,
      offline: !document.getElementById("offline").hidden,
      offlineText: document.getElementById("offline").textContent,
      stale: !document.getElementById("stale").hidden,
      sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    }))),
    errors: errs.splice(0),
  });
  const out = {};
  await page.goto(`${base}/#today`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => navigator.serviceWorker && navigator.serviceWorker.controller, null, { timeout: 15000 });
  out.first = await look();
  for (const p of ["bets", "status", "today"]) await page.goto(`${base}/#${p}`, { waitUntil: "networkidle" });
  await page.reload({ waitUntil: "networkidle" });                 // read once under the worker: it keeps a copy
  out.online = await look();

  await ctx.setOffline(true);
  await page.reload({ waitUntil: "load" });
  await page.waitForSelector("#offline:not([hidden])", { timeout: 15000 });
  out.offline = await look();
  if (shot) { fs.mkdirSync(path.dirname(shot), { recursive: true }); await page.screenshot({ path: shot }); }
  await page.goto(`${base}/#bets`, { waitUntil: "load" });
  await page.waitForFunction(() => /wager/.test((document.querySelector("main h1") || {}).textContent || ""), null, { timeout: 15000 });
  out.offlineBets = await look();
  await page.goto(`${base}/#today`, { waitUntil: "load" });
  await page.waitForSelector("#offline:not([hidden])", { timeout: 15000 });
  errs.splice(0);

  // a newer run while he walked; then the signal comes back
  const planPath = path.join(siteDir, "data", "plan.json");
  const plan = JSON.parse(fs.readFileSync(planPath, "utf8"));
  plan.next10.steps[0].title = "Newer step from the next run";
  fs.writeFileSync(planPath, JSON.stringify(plan));
  await ctx.setOffline(false);
  await page.waitForFunction(() => /Newer step/.test(document.getElementById("view").innerText)
    && document.getElementById("offline").hidden, null, { timeout: 15000 });
  out.back = await look();
  await page.reload({ waitUntil: "networkidle" });
  out.backReload = await look();

  // the switch: ?sw=off unregisters the worker, clears its store, and is remembered
  await page.goto(`${base}/?sw=off#today`, { waitUntil: "networkidle" });
  await page.waitForFunction(async () => (await navigator.serviceWorker.getRegistrations()).length === 0
    && !(await caches.keys()).some(k => k.startsWith("goblin-ledger-")), null, { timeout: 15000 });
  await page.reload({ waitUntil: "networkidle" });
  await page.waitForTimeout(300);
  out.off = await page.evaluate(async () => ({
    regs: (await navigator.serviceWorker.getRegistrations()).length,
    caches: (await caches.keys()).filter(k => k.startsWith("goblin-ledger-")),
    url: location.href,
    remembered: localStorage.getItem("sw"),
  }));
  out.off.errors = errs.splice(0);
  await browser.close();
  console.log(JSON.stringify(out));
}

async function say() {
  const cases = JSON.parse(fs.readFileSync(siteDir, "utf8"));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.route(OUTSIDE, r => r.abort());
  const page = await ctx.newPage();
  const errs = watch(page);
  await page.goto(`${base}/#bets`, { waitUntil: "networkidle" });
  const said = [];
  for (const c of cases) {
    said.push(await page.evaluate(([fn, arg]) => {
      const r = window[fn](arg);
      if (r == null || typeof r === "string") return { text: r };
      const s = r.querySelector("summary"), p = r.querySelector("p");
      return { tag: r.tagName.toLowerCase(), summary: s ? s.textContent : null, text: (p || r).textContent };
    }, c));
  }
  await browser.close();
  console.log(JSON.stringify({ said, errors: errs }));
}

(pagesArg === "--offline" ? offline() : pagesArg === "--say" ? say() : smoke()).catch(e => { console.error(e); process.exit(2); });
