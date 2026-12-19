/* Goblin Ledger dashboard: plain JS, no build step. Data comes from ./data/*.json written by the pipeline.
   Every name from the data is inserted with textContent (see h()). Charts are hand-built SVG following the
   dataviz method: 2px lines, 10% bands, recessive grid, crosshair + tooltip, direct end labels, table view. */
"use strict";

const GH = "https://github.com/poetac/wowgold";
const cache = {};
const view = document.getElementById("view");
const tip = document.getElementById("tip");

// ------------------------------------------------------------------ helpers
function safeUrl(v) {
  const t = String(v).replace(/[\x00-\x20\x7f]/g, "");   // browsers drop these before reading a scheme
  return /^(https?:|#|\.?\/|data\/|assets\/)/i.test(t) || !/^[a-z][a-z0-9+.-]*:/i.test(t);
}
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  if (props) {
    for (const [k, v] of Object.entries(props)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "style") el.setAttribute("style", v);
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if ((k === "href" || k === "src") && !safeUrl(v)) continue;   // no javascript: or data: links from data
      else el.setAttribute(k, v === true ? "" : v);
    }
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === undefined || kid === null || kid === false) continue;
    el.appendChild(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const svgNS = "http://www.w3.org/2000/svg";
function s(tag, attrs, ...kids) {
  const el = document.createElementNS(svgNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== undefined && v !== null) el.setAttribute(k, v);
  for (const kid of kids.flat(Infinity)) if (kid !== undefined && kid !== null) el.appendChild(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}

// One fetch per file per visit: concurrent asks share the request, a failure is not kept (the next ask retries).
let loadedAt = Date.now();
async function load(name) {
  if (cache[name]) return cache[name];
  const bust = Math.floor(Date.now() / 120000);
  const p = fetch(`data/${name}.json?v=${bust}`).then(async r => {
    if (!r.ok) { const e = new Error(`${name}: HTTP ${r.status}`); e.status = r.status; throw e; }
    let body;
    try { body = await r.json(); } catch (e) { throw new Error(`${name}: not readable (${e.message})`); }
    noteCopy(name, r);
    return body;
  });
  cache[name] = p;
  p.catch(() => { if (cache[name] === p) delete cache[name]; });
  return p;
}

// ------------------------------------------------------------------ offline (site/sw.js)
// The service worker keeps the last good copy of every data file; with no signal it serves that copy and marks it.
// Switch: SW_ENABLED = false stops registering it for everyone; ?sw=off on this phone unregisters it and clears its
// store (remembered), ?sw=on brings it back.
const SW_ENABLED = true;
const SW_PREFIX = "goblin-ledger-";
const copies = new Map();                            // data file -> time its copy was saved, while it shows a copy
function noteCopy(name, r) {
  if (r.headers.get("x-goblin-from-cache")) copies.set(name, r.headers.get("x-goblin-saved-at") || "");
  else copies.delete(name);
  showOffline();
}
function savedWhen(iso) {
  const d = new Date(iso);
  if (!iso || Number.isNaN(d.getTime())) return "";
  const t = d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }).replace(/\s?([AP])M$/i, (_, x) => ` ${x.toLowerCase()}m`);
  return d.toDateString() === new Date().toDateString() ? t : `${d.toLocaleDateString(undefined, { month: "short", day: "numeric" })} at ${t}`;
}
function showOffline() {
  const bar = document.getElementById("offline");
  if (!bar) return;
  if (!copies.size) { bar.hidden = true; bar.textContent = ""; return; }
  const oldest = [...copies.values()].filter(Boolean).sort()[0];
  const when = oldest ? savedWhen(oldest) : "";
  bar.replaceChildren(h("strong", null, "Offline:"), when ? ` showing what was saved at ${when}.` : " showing the last saved copy.",
    " It refreshes by itself when the signal comes back.");
  bar.hidden = false;
}
async function swClear() {
  try { for (const r of await navigator.serviceWorker.getRegistrations()) await r.unregister(); } catch (e) { /* none */ }
  try { for (const k of await caches.keys()) if (k.startsWith(SW_PREFIX)) await caches.delete(k); } catch (e) { /* none */ }
}
function swOn() {
  let off = false;
  try { off = localStorage.getItem("sw") === "off"; } catch (e) { /* none */ }
  return SW_ENABLED && !off && "serviceWorker" in navigator;
}
function swSetup() {
  if (!("serviceWorker" in navigator)) return;
  const q = new URLSearchParams(location.search).get("sw");
  if (q === "off" || q === "on") {
    try { localStorage.setItem("sw", q); } catch (e) { /* private mode: this visit only */ }
    history.replaceState(null, "", location.pathname + location.hash);
  }
  let off = q === "off";
  try { off = off || localStorage.getItem("sw") === "off"; } catch (e) { /* keep q */ }
  if (!SW_ENABLED || off) { swClear(); return; }
  navigator.serviceWorker.register("sw.js").catch(() => { /* not served over https or blocked: the page works without it */ });
}
// back online: drop the copies and read everything fresh
window.addEventListener("online", () => {
  if (!copies.size && !routeFailed) return;
  for (const k of Object.keys(cache)) delete cache[k];
  copies.clear(); showOffline();
  loadedAt = Date.now(); dataSource = null; freshArgs = null;
  route();
});

function moneyText(c) {
  if (c === null || c === undefined || Number.isNaN(c)) return "-";
  c = Math.round(c);
  const neg = c < 0; c = Math.abs(c);
  const g = Math.floor(c / 10000), sv = Math.floor((c % 10000) / 100), cc = c % 100;
  let out = g ? (sv ? `${g.toLocaleString()}g ${sv}s` : `${g.toLocaleString()}g`) : sv ? (cc ? `${sv}s ${cc}c` : `${sv}s`) : `${cc}c`;
  return (neg ? "-" : "") + out;
}
// `exact` keeps every part that isn't zero (1g 48s 46c): for an amount he checks against the game to the copper
function money(c, exact = false) {
  const span = h("span", { class: "money" });
  if (c === null || c === undefined || Number.isNaN(c)) { span.textContent = "-"; return span; }
  c = Math.round(c);
  if (c < 0) { span.appendChild(document.createTextNode("-")); c = -c; }
  const g = Math.floor(c / 10000), sv = Math.floor((c % 10000) / 100), cc = c % 100;
  const part = (n, u) => { span.appendChild(document.createTextNode(n.toLocaleString())); span.appendChild(h("i", { class: u }, u)); };
  if (exact && c > 0) { if (g) part(g, "g"); if (sv) part(sv, "s"); if (cc) part(cc, "c"); }
  else if (g) { part(g, "g"); if (sv) part(sv, "s"); }
  else if (sv) { part(sv, "s"); if (cc) part(cc, "c"); }
  else part(cc, "c");
  return span;
}
function moneyBig(c) {  // whole gold, thousands as "6.1k": for columns of large totals on small screens
  if (c === null || c === undefined || Number.isNaN(c) || Math.abs(c) < 1e7) return money(c >= 1e4 ? Math.round(c / 1e4) * 1e4 : c);
  const span = h("span", { class: "money" });
  span.appendChild(document.createTextNode(`${(c / 1e7).toFixed(c >= 1e8 ? 0 : 1)}k`));
  span.appendChild(h("i", { class: "g" }, "g"));
  return span;
}
function pct(x, digits = 0) {
  if (x === null || x === undefined || Number.isNaN(x)) return "-";
  const v = (x * 100).toFixed(digits);
  return (x > 0 ? "+" : "") + v + "%";
}
function pctEl(x) { return h("span", { class: x > 0.005 ? "up" : x < -0.005 ? "down" : "" }, pct(x)); }
function ago(iso) {
  if (!iso) return "never";
  const m = (Date.now() - new Date(iso).getTime()) / 60000;
  if (m < 90) return `${Math.max(1, Math.round(m))} min ago`;
  if (m < 60 * 48) return `${Math.round(m / 60)} h ago`;
  return `${Math.round(m / 1440)} days ago`;
}
function dayLabel(iso) {
  const m = typeof iso === "string" && /^\d{4}-\d{2}-\d{2}$/.test(iso) ? iso.split("-").map(Number) : null;
  const d = m ? new Date(m[0], m[1] - 1, m[2]) : new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}
function itemLink(id, name) { return h("a", { href: `#item/${id}` }, name || `item ${id}`); }
function store(key, val) { try { if (val === undefined) return JSON.parse(localStorage.getItem(key) || "null"); localStorage.setItem(key, JSON.stringify(val)); } catch (e) { return null; } }
function section(title, ...kids) { return [h("h2", null, title), ...kids]; }

let freshArgs = null;
function setFresh(asOf, source) {
  freshArgs = [asOf, source];
  const el = document.getElementById("fresh");
  const bar = document.getElementById("stale");
  if (!asOf) { el.textContent = "no data yet"; el.classList.add("stale"); return; }
  const hrs = (Date.now() - new Date(asOf).getTime()) / 3.6e6;
  el.textContent = source === "auctionator" ? `prices from your scan ${ago(asOf)}` : `prices ${ago(asOf)}`;
  el.title = source === "auctionator" ? "Until the Blizzard API collector runs, prices come from your Auctionator scans (daily lowest listing)." : "";
  const stale = hrs > (source === "auctionator" ? 36 : 3);
  el.classList.toggle("stale", stale);
  if (bar) {
    bar.hidden = !stale;
    bar.textContent = stale ? `Prices are ${ago(asOf).replace(" ago", "")} old: the hourly collector has fallen behind (Status says why). Check the lowest price in game before you buy.` : "";
  }
}
let dataSource = null;
async function source() {
  if (dataSource === null) { try { dataSource = (await load("summary")).data_source || ""; } catch (e) { dataSource = ""; } }
  return dataSource;
}

// ------------------------------------------------------------------ tooltip
function showTip(x, y, title, rows) {
  tip.replaceChildren(h("div", { class: "t" }, title), ...rows.map(r => {
    const row = h("div", { class: "row" }, h("span", { class: "val" }, r.value), h("span", { class: "n", style: `--c:${r.color || "var(--ink-2)"}` }, r.name));
    return row;
  }));
  tip.hidden = false;
  const w = tip.offsetWidth, ht = tip.offsetHeight;
  let left = x + 14, top = y - ht - 10;
  if (left + w > window.innerWidth - 8) left = x - w - 14;
  if (top < 8) top = y + 16;
  tip.style.left = `${Math.max(8, left)}px`;
  tip.style.top = `${top}px`;
}
function hideTip() { tip.hidden = true; }

// ------------------------------------------------------------------ charts
function niceTicks(lo, hi, n = 4) {
  if (!(hi > lo)) { hi = lo + 1; }
  const span = hi - lo;
  const step0 = Math.pow(10, Math.floor(Math.log10(span / n)));
  const err = (span / n) / step0;
  const step = step0 * (err >= 7.5 ? 10 : err >= 3.5 ? 5 : err >= 1.5 ? 2 : 1);
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(v);
  return out;
}

/* lineChart({ height, series:[{name,color,pts:[[t,v]],dash,endLabel}], band:{name,color,pts:[[t,lo,hi]]},
              markers:[{t,label}], yfmt, yZero, daily }) (daily: tooltips show the date without an hour) */
function lineChart(opt) {
  const wrap = h("div");
  const draw = () => {
    wrap.replaceChildren();
    const W = Math.max(280, wrap.clientWidth || 640), H = opt.height || 220;
    const m = { l: 50, r: 62, t: opt.markers && opt.markers.length ? 18 : 8, b: 22 };
    const all = [];
    opt.series.forEach(se => se.pts.forEach(p => all.push(p)));
    if (opt.band) opt.band.pts.forEach(p => { all.push([p[0], p[1]]); all.push([p[0], p[2]]); });
    if (!all.length) { wrap.appendChild(h("p", { class: "muted small" }, "Not enough history yet.")); return; }
    let t0 = Math.min(...all.map(p => +p[0])), t1 = Math.max(...all.map(p => +p[0]));
    if (t1 === t0) t1 = t0 + 3.6e6;
    let v0 = Math.min(...all.map(p => p[1])), v1 = Math.max(...all.map(p => p[1]));
    if (opt.yZero) v0 = 0; else v0 = v0 - (v1 - v0) * 0.08;
    v1 = v1 + (v1 - v0) * 0.08 || v1 + 1;
    const ticks = niceTicks(v0, v1, 4);
    v0 = Math.min(v0, ticks[0]); v1 = Math.max(v1, ticks[ticks.length - 1]);
    const X = t => m.l + ((+t - t0) / (t1 - t0)) * (W - m.l - m.r);
    const Y = v => m.t + (1 - (v - v0) / (v1 - v0)) * (H - m.t - m.b);
    const svg = s("svg", { class: "plot", viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", tabindex: 0,
                           "aria-label": opt.label || "chart" });
    ticks.forEach(v => {
      svg.appendChild(s("line", { class: "gridline", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      svg.appendChild(s("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, opt.yfmt ? opt.yfmt(v) : v));
    });
    svg.appendChild(s("line", { class: "axisline", x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }));
    // x ticks: by day, as many as fit (about 58px per label)
    const day = 86400000, spanDays = (t1 - t0) / day;
    const fit = Math.max(2, Math.floor((W - m.l - m.r) / 58));
    const every = [0.25, 0.5, 1, 2, 3, 7, 14, 30, 61].find(e => spanDays / e <= fit + 1) || 91;
    const startDay = new Date(t0); startDay.setHours(0, 0, 0, 0);
    let count = 0;
    for (let t = +startDay; t <= t1; t += every * day) {
      if (t < t0) continue;
      if (++count > fit) break;
      const lbl = every < 1 ? new Date(t).toLocaleTimeString(undefined, { hour: "numeric" }) : new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric" });
      svg.appendChild(s("text", { x: X(t), y: H - 6, "text-anchor": "middle" }, lbl));
    }
    if (opt.band && opt.band.pts.length > 1) {
      const top = opt.band.pts.map(p => `${X(p[0])},${Y(p[2])}`), bot = opt.band.pts.slice().reverse().map(p => `${X(p[0])},${Y(p[1])}`);
      svg.appendChild(s("polygon", { points: top.concat(bot).join(" "), fill: opt.band.color, "fill-opacity": 0.12 }));
    }
    // event markers: labels drop to a second row when they'd collide, and are dropped if still no room
    let lastX = -1e9, row = 0;
    (opt.markers || []).filter(mk => +mk.t >= t0 && +mk.t <= t1).sort((a, b) => a.t - b.t).forEach(mk => {
      const x = X(mk.t);
      const g = s("g", { class: "event" });
      g.appendChild(s("line", { x1: x, x2: x, y1: m.t - 4, y2: H - m.b }));
      const need = mk.label.length * 6.2 + 8;
      if (x - lastX >= need) { row = 0; lastX = x; }
      else if (row === 0) { row = 1; }
      else { svg.appendChild(g); return; }
      const ty = row === 0 ? m.t - 6 : m.t + 8;
      const anchorEnd = x + need > W - 4;
      g.appendChild(s("text", { x: anchorEnd ? x - 3 : x + 3, y: ty, "text-anchor": anchorEnd ? "end" : "start" }, mk.label));
      svg.appendChild(g);
    });
    const ends = [];
    opt.series.forEach(se => {
      if (!se.pts.length) return;
      const d = se.pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
      svg.appendChild(s("path", { d, fill: "none", stroke: se.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round",
                                  "stroke-dasharray": se.dash ? "5 4" : null }));
      if (se.endLabel !== false) {
        const last = se.pts[se.pts.length - 1];
        ends.push({ x: X(last[0]), y: Y(last[1]), v: last[1], se });
      }
    });
    // direct end labels, nudged only if they would overlap
    ends.sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].ly = (ends[i - 1].ly || ends[i - 1].y) + 13;
    let prevText = null, prevY = null;
    ends.forEach(e => {
      svg.appendChild(s("circle", { class: "dot", cx: e.x, cy: e.y, r: 4, fill: e.se.color }));
      const text = opt.yfmt ? opt.yfmt(e.v) : String(e.v);
      if (text === prevText && Math.abs(e.y - prevY) < 3) return;  // two series ending on the same value: one label
      prevText = text; prevY = e.y;
      svg.appendChild(s("text", { class: "lbl", x: e.x + 7, y: (e.ly || e.y) + 4 }, text));
    });
    // crosshair
    const times = [...new Set(opt.series.flatMap(se => se.pts.map(p => +p[0])))].sort((a, b) => a - b);
    const cross = s("line", { class: "cross", y1: m.t, y2: H - m.b, visibility: "hidden" });
    const dots = opt.series.map(se => s("circle", { class: "dot", r: 4, fill: se.color, visibility: "hidden" }));
    svg.appendChild(cross); dots.forEach(d => svg.appendChild(d));
    let idx = times.length - 1;
    const nearestVal = (se, t) => {
      let best = null, bd = Infinity;
      for (const p of se.pts) { const dd = Math.abs(+p[0] - t); if (dd < bd) { bd = dd; best = p; } }
      return best && bd <= (opt.daily ? 12 : 3) * 3.6e6 ? best : null;
    };
    const showAt = (i, cx, cy) => {
      idx = Math.max(0, Math.min(times.length - 1, i));
      const t = times[idx];
      cross.setAttribute("x1", X(t)); cross.setAttribute("x2", X(t)); cross.setAttribute("visibility", "visible");
      const rows = [];
      opt.series.forEach((se, k) => {
        const p = nearestVal(se, t);
        if (p) { dots[k].setAttribute("cx", X(p[0])); dots[k].setAttribute("cy", Y(p[1])); dots[k].setAttribute("visibility", "visible");
                 rows.push({ name: se.name, value: opt.yfmt ? opt.yfmt(p[1]) : p[1], color: se.color }); }
        else dots[k].setAttribute("visibility", "hidden");
      });
      if (opt.band) {
        const b = opt.band.pts.find(p => Math.abs(+p[0] - t) < (opt.daily ? 12 : 3) * 3.6e6);
        if (b) rows.push({ name: opt.band.name, value: `${opt.yfmt(b[1])} - ${opt.yfmt(b[2])}`, color: opt.band.color });
      }
      const r = svg.getBoundingClientRect();
      const title = opt.daily ? new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric" })
        : new Date(t).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric" });
      showTip(cx ?? r.left + (X(t) / W) * r.width, cy ?? r.top + 20, title, rows);
    };
    svg.addEventListener("pointermove", ev => {
      const r = svg.getBoundingClientRect();
      const t = t0 + ((ev.clientX - r.left) / r.width * W - m.l) / (W - m.l - m.r) * (t1 - t0);
      let lo = 0, hi = times.length - 1;
      while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (times[mid] < t) lo = mid; else hi = mid; }
      showAt(Math.abs(times[lo] - t) < Math.abs(times[hi] - t) ? lo : hi, ev.clientX, ev.clientY);
    });
    const leave = () => { hideTip(); cross.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); };
    svg.addEventListener("pointerleave", leave);
    svg.addEventListener("blur", leave);
    svg.addEventListener("keydown", ev => {
      if (ev.key === "ArrowLeft") { showAt(idx - 1); ev.preventDefault(); }
      if (ev.key === "ArrowRight") { showAt(idx + 1); ev.preventDefault(); }
    });
    svg.addEventListener("focus", () => showAt(idx));
    wrap.appendChild(svg);
  };
  requestAnimationFrame(draw);
  let tmr; window.addEventListener("resize", () => { clearTimeout(tmr); tmr = setTimeout(draw, 150); });
  return wrap;
}

/* barChart({ height, pts:[[t, v, extra]], color, name, yfmt, tipExtra }) one series, columns from a baseline */
function barChart(opt) {
  const wrap = h("div");
  const draw = () => {
    wrap.replaceChildren();
    const W = Math.max(280, wrap.clientWidth || 640), H = opt.height || 150;
    const m = { l: 50, r: 12, t: 8, b: 22 };
    if (!opt.pts.length) { wrap.appendChild(h("p", { class: "muted small" }, "No sales estimates yet (needs two snapshots).")); return; }
    const vmax = Math.max(...opt.pts.map(p => p[1]), 1);
    const ticks = niceTicks(0, vmax * 1.08, 3);
    const v1 = ticks[ticks.length - 1];
    const n = opt.pts.length, slot = (W - m.l - m.r) / n, bw = Math.min(24, Math.max(2, slot - 2));
    const Y = v => m.t + (1 - v / v1) * (H - m.t - m.b);
    const svg = s("svg", { class: "plot", viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", "aria-label": opt.name });
    ticks.forEach(v => {
      svg.appendChild(s("line", { class: "gridline", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      svg.appendChild(s("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, opt.yfmt(v)));
    });
    opt.pts.forEach((p, i) => {
      const x = m.l + i * slot + (slot - bw) / 2, y = Y(p[1]), y0 = Y(0), r = Math.min(4, bw / 2, y0 - y);
      const d = `M${x},${y0} L${x},${y + r} Q${x},${y} ${x + r},${y} L${x + bw - r},${y} Q${x + bw},${y} ${x + bw},${y + r} L${x + bw},${y0} Z`;
      const bar = s("path", { d: p[1] > 0 ? d : `M${x},${y0}h${bw}`, fill: opt.color, tabindex: 0 });
      const hit = s("rect", { x: m.l + i * slot, y: m.t, width: slot, height: H - m.t - m.b, fill: "transparent" });
      const on = ev => {
        bar.setAttribute("fill-opacity", 0.75);
        const r = svg.getBoundingClientRect();
        showTip(ev.clientX ?? r.left + ((x + bw / 2) / W) * r.width, ev.clientY ?? r.top + 20, dayLabel(p[0]),
                [{ name: opt.name, value: opt.yfmt(p[1]), color: opt.color }].concat(opt.tipExtra ? opt.tipExtra(p) : []));
      };
      const off = () => { bar.removeAttribute("fill-opacity"); hideTip(); };
      hit.addEventListener("pointermove", on); hit.addEventListener("pointerleave", off);
      bar.addEventListener("focus", on); bar.addEventListener("blur", off);
      svg.appendChild(bar); svg.appendChild(hit);
      if (i % Math.ceil(n / 7) === 0) svg.appendChild(s("text", { x: x + bw / 2, y: H - 6, "text-anchor": "middle" }, dayLabel(p[0])));
    });
    svg.appendChild(s("line", { class: "axisline", x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }));
    wrap.appendChild(svg);
  };
  requestAnimationFrame(draw);
  let tmr; window.addEventListener("resize", () => { clearTimeout(tmr); tmr = setTimeout(draw, 150); });
  return wrap;
}

function legend(items) {
  return h("div", { class: "legend" }, items.map(it => h("span", null,
    h("span", { class: `key ${it.kind || ""}`, style: it.kind === "band" || it.kind === "bar" ? `background:${it.color}` : `border-color:${it.color}` }), it.name)));
}

// ------------------------------------------------------------------ tables
function table(cols, rows, opts = {}) {
  let sortKey = opts.sort || null, dir = opts.dir || -1;
  const wrap = h("div", { class: opts.cards ? "tablewrap stack" : "tablewrap" });   // stack: rows become cards on a phone
  const render = () => {
    let data = rows.slice();
    if (sortKey) {
      const col = cols.find(c => c.key === sortKey);
      const get = (col && col.sort) || (r => r[sortKey]);
      data.sort((a, b) => { const x = get(a), y = get(b); if (x === y) return 0; if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1; return (x > y ? 1 : -1) * dir; });
    }
    if (opts.limit) data = data.slice(0, opts.limit);
    const thead = h("thead", null, h("tr", null, cols.map(c => h("th", { class: c.num ? "num" : null, scope: "col",
      "aria-sort": sortKey === c.key ? (dir > 0 ? "ascending" : "descending") : null },
      c.nosort ? c.label : h("button", { onclick: () => { if (sortKey === c.key) dir = -dir; else { sortKey = c.key; dir = c.num ? -1 : 1; } render(); } },
        c.label + (sortKey === c.key ? (dir > 0 ? " ▲" : " ▼") : ""))))));
    const tbody = h("tbody", null, data.map(r => h("tr", null, cols.map(c => {
      const v = c.fmt ? c.fmt(r) : r[c.key];
      const blank = v === null || v === undefined || v === "-";
      return h("td", { class: [c.num ? "num" : "", blank ? "empty" : ""].join(" ").trim() || null, "data-label": c.label }, blank ? "-" : v);
    }))));
    wrap.replaceChildren(h("table", null, thead, tbody));
  };
  render();
  return wrap;
}

// ------------------------------------------------------------------ views
function paint(...kids) { view.replaceChildren(...kids.flat(Infinity).filter(k => k !== null && k !== undefined && k !== false)); }

async function viewToday(paint) {
  const plan = await load("plan");
  const sum = await load("summary").catch(() => ({}));
  setFresh(plan.data_as_of, sum.data_source);
  const today = new Date().toISOString().slice(0, 10);
  const doneKey = `wg-done-${today}`;
  const done = new Set(store(doneKey) || []);
  const toggle = (key, li) => ev => {
    if (ev.target.checked) done.add(key); else done.delete(key);
    li.classList.toggle("done", ev.target.checked);
    store(doneKey, [...done]);
  };
  // a checklist on this phone only (it decides nothing: Place / Skip live in Discord and the addon)
  const actionItem = (key, label, what, price, why) => {
    const li = h("li", { class: done.has(key) ? "done" : null });
    const id = `chk-${key.replace(/[^a-z0-9]/gi, "-")}`;
    li.append(h("input", { type: "checkbox", class: "check", id, checked: done.has(key), onchange: toggle(key, li),
                           "aria-label": `Done today on this phone: ${label}` }),
      h("label", { class: "what", for: id }, what), h("span", { class: "price" }, price), h("div", { class: "why" }, why));
    return li;
  };

  const n10 = plan.next10 || {};
  const cap = plan.capital || {};
  const pm = cap.play_money || {};
  const steps = n10.steps || [];
  const sells = plan.sell || [], crafts = plan.craft || [], alerts = plan.alerts || [], quiet = plan.quiet_alerts || [];
  const farm = plan.farm || {};
  // the meters (riding while a reserve goal is open; leveling and gold after it) are scoreboards, not things to do
  const METERS = ["riding", "leveling", "gold"];
  const heroText = steps.filter(st => !METERS.includes(st.kind)).length ? "Your next 10 minutes" : "Nothing urgent today: go fish";

  const stepEl = (st, i) => h("li", { class: `step ${st.kind}` },
    h("div", { class: "stephead" }, h("span", { class: "num", "aria-hidden": "true" }, String(i + 1)),
      h("span", { class: "title" }, st.title),
      METERS.includes(st.kind) ? null : h("span", { class: "meta" }, st.minutes ? `${st.minutes} min` : null,
        st.gold ? [st.minutes ? ", " : "", "about ", money(st.gold)] : null)),
    st.kind === "riding" ? ridingMeter(n10.riding, cap)
      : st.kind === "leveling" ? levelingMeter(n10.leveling)
      : st.kind === "gold" ? goldBoard(n10.gold) : null,
    h("p", { class: "stepwhy" }, st.detail));
  const next = steps.length ? h("ol", { class: "next10", "aria-label": "Your next 10 minutes" }, steps.map(stepEl))
    : h("p", { class: "empty" }, "Once the addon syncs your bags and skills, this is where your ten minutes start.");

  const warChest = pm.paused
    ? h("p", { class: "rule" }, `War Chest (play money) opens after ${waitsWord(pm.paused)}; until then every wager is paper-traded on the training dummy (paper record), which keeps learning.`)
    : h("p", { class: "rule" }, "War Chest (play money): ", money(pm.available), " free of ", moneyText(pm.budget), ". ", cap.rule || "");

  const loudAlerts = alerts.length ? section("Alerts", alerts.map(alertCard)) : null;
  const quietLine = quiet.length ? h("details", { class: "quiet" },
    h("summary", null, `${quiet.length} minor alert${quiet.length > 1 ? "s" : ""} (each worth under ${moneyText(plan.alert_floor || 10000)} to you`
      + (plan.alert_mode === "leveling" ? "; leveling mode: buy ideas wait here until 60)" : ")")),
    h("ul", { class: "list compact" }, quiet.map(a => h("li", null, h("span"), h("span", { class: "what" }, a.item ? itemLink(a.item, a.headline) : a.headline), h("span"),
      h("div", { class: "why" }, a.action))))) : null;

  const batch = plan.sell_batch;
  const sellBlock = section("Sell", sells.length ? [
      batch ? h("p", { class: batch.clears === false ? "batch muted" : "batch" }, batch.text) : null,
      h("ul", { class: "list" }, sells.map(x => actionItem(`sell:${x.item}`, `sell ${x.name}`,
        [itemLink(x.item, x.name), ` ×${x.qty}`, x.kind === "vendor" ? h("span", { class: "adv" }, "vendor") : null], money(x.price), x.why)))]
    : h("p", { class: "empty" }, (plan.hold || []).length ? `Nothing to post today: ${(plan.hold || []).map(x => x.name).join(", ")} ${(plan.hold || []).length > 1 ? "are" : "is"} on Hold below${(plan.kept || []).length ? "; the rest is your own supplies" : ""}.`
      : (plan.kept || []).length ? "Nothing worth posting: what you hold is your own supplies (below)." : "Nothing to sell yet. Once the addon syncs, what you hold shows up here with a price."),
    (plan.kept || []).length ? h("details", { class: "quiet" }, h("summary", null, `Kept as your supplies (${plan.kept.length}): not for sale`),
      h("p", { class: "small muted" }, "Tools, lures, and food or potions you can use at your level. If any of them is surplus, it would bring about ",
        money(plan.kept.reduce((a, x) => a + (x.value || 0), 0)), " in total."),
      h("ul", { class: "list compact" }, plan.kept.map(x => h("li", null, h("span"), h("span", { class: "what" }, itemLink(x.item, x.name), ` ×${x.qty}`),
        h("span", { class: "price" }, money(x.value)), h("div", { class: "why" }, x.why))))) : null,
    (plan.small_stuff || []).length ? h("p", { class: "small muted" }, "Too small to post: ",
      plan.small_stuff.map((x, i) => [i ? ", " : "", x.name, x.kind === "vendor" ? " (vendor it)" : ""]), ".") : null);

  const buys = (plan.wagers || []).filter(c => c.qty > 0 && c.decision !== "skipped");
  const wagerBlock = pm.paused ? null : section("Wagers (optional)", buys.length ? h("ul", { class: "list" }, buys.slice(0, 4).map(c => actionItem(`wager:${c.kind}:${c.item}`, `wager on ${c.name}`,
      [itemLink(c.item, c.name), ` ×${c.qty}`, c.decision === "placed" ? h("span", { class: "adv rising" }, "placed") : null],
      h("span", null, "≤ ", money(c.entry)),
      [`${Math.round(c.p_hit * 100)}% chance of ${moneyText(c.target)} by ${dayLabel(c.by)}: `, signedMoney(c.upside), " if it hits, ",
       lossMoney(c.downside_if_bought ?? c.downside), " in a bad week once bought. ", h("a", { href: "#bets" }, "The card")]))) :
    h("p", { class: "empty" }, "No wager is worth a stake today. No wager beats a bad wager."));

  const left = h("div", null,
    sellBlock,
    farmBlock(farm),
    flipsBlock(plan.flips, 5),
    bargainsBlock(plan.bargains, 4, pm.paused ? 10000 : null),
    wagerBlock,
    (plan.hold || []).length ? section("Hold", h("ul", { class: "list" }, plan.hold.map(x => h("li", null, h("span"), h("span", { class: "what" }, itemLink(x.item, x.name), ` ×${x.qty}`), h("span"), h("div", { class: "why" }, x.why))))) : null,
    crafts.length ? section("Cooldowns ready", h("ul", { class: "list" }, crafts.map(c => actionItem(`cd:${c.char}:${c.recipe}`, c.recipe, `${c.recipe}`, c.char, "Ready now.")))) : null,
    h("p", { class: "small muted", style: "margin-top:1rem" }, plan.posting_tip || ""),
    h("p", { class: "small muted" }, "The ticks are a checklist on this phone only: to place or skip a wager, use Nixxle in Discord or the Quest Log in game (/gl)."));

  const right = h("div", null,
    section("Coming up", (plan.events || []).length ? h("ul", { class: "events" }, plan.events.map(e => h("li", null,
      h("div", null, h("b", null, e.name), h("span", { class: `conf ${e.confidence}` }, e.confidence)),
      h("div", { class: "when" }, e.in_days <= 0 ? `${dayLabel(e.start)}, under way` : `${dayLabel(e.start)}, in ${Math.max(1, Math.round(e.in_days))} day${Math.max(1, Math.round(e.in_days)) === 1 ? "" : "s"}`),
      e.prep ? h("div", { class: "small" }, e.prep) : null))) : h("p", { class: "empty" }, "No events in the next month.")),
    (plan.notes || []).length ? section("Notes", plan.notes.map(n => h("p", { class: "small muted" }, n))) : null);

  const left_ = (sum.setup || []).filter(x => !x.done && !x.optional).length;
  const setupBanner = left_ ? h("p", { class: "banner" }, `${left_} setup step${left_ > 1 ? "s" : ""} left before this runs on its own. `, h("a", { href: "#status" }, "See what")) : null;
  // his 👍/👎/🕒 on market alerts (alert_feedback): what they've said so far, and any kind of alert they've quieted
  const fb = plan.alert_feedback || {};
  const tapsLine = fb.sent ? h("p", { class: "rule" },
    `Your taps on market alerts (${fb.days || 30} days): ${fb.sent} sent, 👍${fb.up || 0} 👎${fb.down || 0} 🕒${fb.clock || 0}`
    + ((fb.demoted || []).length ? `; quieted: ${fb.demoted.map(t => t.replace("_", " ")).join(", ")} (1 in 4 still comes as a check)` : "")
    + ". Taps only ever quiet alerts.") : null;
  paint(h("h1", { class: "hero" }, heroText), setupBanner, next, warChest, loudAlerts, quietLine, tapsLine, shoppingBlock(plan.shopping),
    h("div", { class: "today" }, left, right));
}

function ridingMeter(r, cap) {
  if (!r || !r.goal) return null;
  const have = r.have || 0, pct = Math.min(100, Math.round(have / r.goal * 100));
  const label = cap && cap.reserve_goal ? cap.reserve_goal.name : "Riding";
  return h("div", { class: "meter" },
    h("div", { class: "track", role: "meter", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": pct, "aria-label": `${label}: ${pct}%` },
      h("div", { class: "fill", style: `width:${pct}%` })),
    h("span", { class: "small muted" }, `${pct}% of ${moneyText(r.goal)}`, r.eta_days ? `, about ${r.eta_days} days at this week's pace` : "",
      ". Bets never touch it."));
}

// leveling to 60 (owner, Dec 13): a bar from level 1 to the target, the day at his pace against the raid week
function levelingMeter(lv) {
  if (!lv || lv.level == null || !lv.target) return null;
  const pct = Math.min(100, Math.round(lv.level / lv.target * 100));
  const track = lv.on_track === true ? h("span", { class: "adv rising" }, "on track")
    : lv.on_track === false ? h("span", { class: "adv behind" }, "behind") : null;
  // the title already says the level: the caption says the date at his pace, or the days the raid week leaves
  const eta = lv.done ? `Level ${lv.target} reached.`
    : lv.eta ? `About ${dayLabel(lv.eta)} at your pace` + (lv.by ? `; the raid week starts ${dayLabel(lv.by)}.` : ".")
    : lv.days_left != null && lv.by ? `${lv.days_left} day${lv.days_left === 1 ? "" : "s"} to the raid week of ${dayLabel(lv.by)}.` : "";
  return h("div", { class: "meter" },
    h("div", { class: "track", role: "meter", "aria-valuemin": 0, "aria-valuemax": lv.target, "aria-valuenow": lv.level,
               "aria-label": `Level ${lv.level} of ${lv.target}` },
      h("div", { class: "fill", style: `width:${pct}%` })),
    h("span", { class: "small muted" }, `${eta} `), track);
}

// the gold scoreboard: gold now, the change this week (from the last goal purchase on) and copper a day
function goldBoard(gd) {
  if (!gd || gd.have == null) return null;
  const tile = (label, value) => h("div", { class: "tile" }, h("div", { class: "small muted" }, label), h("div", { class: "value" }, value));
  const since = gd.short && gd.since ? `Since ${dayLabel(gd.since)}` : "This week";
  return h("div", { class: "scoreboard", role: "group", "aria-label": "Gold scoreboard" },
    tile("Gold now", money(gd.have)),
    tile(since, gd.week ? signedMoney(gd.week) : "even"),
    tile("A day", gd.pace_day != null ? signedMoney(gd.pace_day) : "after 3 days"));
}

function alertCard(a) {
  const good = a.type === "vendor_arb" || a.type === "cap_arb";
  return h("div", { class: `alert ${good ? "good" : a.type === "spike" || a.type === "crash" ? "" : "warning"}` },
    h("div", { class: "head" }, h("span", { "aria-hidden": "true" }, good ? "✓" : "!"), a.item ? itemLink(a.item, a.headline) : a.headline,
      a.worth ? h("span", { class: "badge" }, "worth ≈ ", money(a.worth)) : null),
    h("div", { class: "small muted" }, a.detail),
    h("div", { class: "do" }, h("b", null, "Do: "), a.action),
    a.evidence && a.evidence.length ? h("details", { class: "small muted" },
      h("summary", null, "Evidence", a.confidence ? ` · confidence ${a.confidence}` : ""),
      h("ul", null, ...a.evidence.map(x => h("li", null, x)))) : null);
}

const ADVICE = { hold: "hold", rising: "rising", sell: "sell now", steady: "sell as you go", vendor: "vendor it", split: "sell half" };
function farmBlock(farm) {
  if (!farm || (!farm.gather && !farm.loops)) return null;
  const loops = farm.loops || [];
  const fishing = farm.fishing;
  const profs = Object.entries(farm.gather || {}).filter(([, rows]) => rows.length);
  const src = farm.professions && farm.professions.source === "settings" ? " (from your settings until the addon syncs)" : "";
  const cos = (farm.cook_or_sell || []).slice(0, 3);
  const reach = farm.reach || {};
  const reachLine = prof => {
    const r = reach[prof];
    if (!r || (r.skill == null && r.level == null)) return "Your skill isn't synced yet, so this shows what each one needs.";
    return `What you can gather at ${[r.skill != null ? `${prof} ${r.skill}` : null, r.level != null ? `level ${r.level}` : null].filter(Boolean).join(", ")}${r.char ? ` (${r.char})` : ""}.`;
  };
  return [
    h("h2", null, "Farm today"),
    (farm.training || []).map(t => h("p", { class: "banner" }, t.text)),
    loops.length ? [h("p", { class: "small muted" }, `Where to go${src}: each loop is priced per node or skin including Forever's scarce bonus drops, at today's prices after the 5% cut. Per-10-minute figures are estimates until your own yields are measured.`),
      h("ul", { class: "list compact loops" }, loops.map(lp => h("li", null, h("span"),
        h("span", { class: "what" }, lp.title, lp.safe ? null : h("span", { class: "adv sell" }, "careful")),
        h("span", { class: "price" }, money(lp.per10), h("span", { class: "small muted" }, " /10 min")),
        h("div", { class: "why" }, lp.detail))))] : null,
    fishing ? fishingBlock(fishing) : null,
    farm.bountiful_harvest ? h("p", { class: "small muted" }, farm.bountiful_harvest) : null,
    profs.length ? h("details", { class: "quiet" }, h("summary", null, "Everything you can gather, best first"),
      profs.map(([prof, rows]) => h("div", { class: "farm" }, h("h3", null, prof),
        h("p", { class: "small muted" }, reachLine(prof)),
        h("ul", { class: "list compact" }, rows.slice(0, 6).map(x => h("li", null, h("span"),
          h("span", { class: "what" }, itemLink(x.item, x.name), h("span", { class: `adv ${x.advice}` }, ADVICE[x.advice] || x.advice)),
          h("span", { class: "price" }, money(x.advice === "vendor" && x.vendor_each ? x.vendor_each : x.net_each)),
          h("div", { class: "why" }, x.why, x.reach == null && x.needs ? ` Needs ${x.needs}.` : ""))))))) : null,
    nextBlock(farm.next, reach),
    cos.length ? h("div", { class: "farm" }, h("h3", null, "Worth more crafted"),
      h("ul", { class: "list compact" }, cos.map(x => h("li", null, h("span"),
        h("span", { class: "what" }, itemLink(x.item, x.name), " → ", itemLink(x.product, x.product_name)),
        h("span", { class: "price" }, money(x.crafted_each)),
        h("div", { class: "why" }, `${x.profession}${x.skill ? ` ${x.skill}` : ""}: worth ${moneyText(x.crafted_each)} each that way vs ${moneyText(x.raw_each)} sold raw.`))))) : null,
  ];
}

function fishingBlock(fp) {
  const sp = fp.spot;
  if (!sp) return null;
  // a water: its fish with the share of casts and what each is worth to him (cooked when he knows the recipe)
  const fishOf = w => (w.fish || []).map((f, i) => [i ? ", " : "", itemLink(f.item, f.name),
    f.share != null ? ` ${Math.round(f.share * 100)}%` : "", " ", money(f.price), f.cook ? ` cooked as ${f.cook}` : ""]);
  const placeOf = w => [h("b", null, w.where ? `${w.zone}: ${w.where}` : `${w.zone}`), w.base ? ` (from ${w.base})` : ""];
  const lureOf = w => w.lure ? ` With ${w.lure.name} on your pole (+${w.lure.bonus}, ${moneyText(w.lure.cost)} per 10 minutes, already taken off).`
    : w.getaways ? " A few fish still get away at your skill." : "";
  const others = (fp.spots || []).slice(1);
  const measured = fp.measured || [];
  return h("div", { class: "farm fishing" }, h("h3", null, "Fishing on your walk"),
    h("p", null, placeOf(sp), `: about ${moneyText(sp.per10)} in 10 minutes`,
      fp.walk_minutes ? `, ${moneyText(sp.per10 * fp.walk_minutes / 10)} in your ${fp.walk_minutes === 60 ? "hour" : fp.walk_minutes + " minutes"}` : "",
      ". ", `${sp.safety}. `, sp.note, sp.night ? " Best at night." : "", lureOf(sp),
      sp.travel ? ` ${sp.travel}` : "", sp.flight ? ` A flight to ${sp.flight}, then the run to the water.` : ""),
    (sp.fish || []).length ? h("p", { class: "small" }, "What bites: ", fishOf(sp), ".") : null,
    others.length ? h("ul", { class: "list compact" }, others.map(w => h("li", null, h("span"),
      h("span", { class: "what" }, placeOf(w)), h("span", { class: "price" }, money(w.per10)),
      h("div", { class: "why" }, fishOf(w), ". ", w.safety, ".", lureOf(w), w.travel ? ` ${w.travel}` : "",
        w.flight ? ` A flight to ${w.flight}, then the run to the water.` : "")))) : null,
    fp.later ? h("p", { class: "small muted" }, "Later: ", placeOf(fp.later), ` would pay about ${moneyText(fp.later.per10)} in 10 minutes, but ${fp.later.safety}.`) : null,
    measured.length ? [h("h4", null, "From your own catches"),
      table([{ key: "zone", label: "Water", fmt: r => r.where ? `${r.where}, ${r.zone}` : r.zone },
             { key: "casts", label: "Casts", num: true },
             { key: "pace", label: "Catches / 10 min", num: true },
             { key: "per_cast", label: "A catch is worth", num: true, fmt: r => money(r.per_cast) },
             { key: "per10", label: "10 minutes", num: true, fmt: r => money(r.per10) }], measured, { cards: true })] : null,
    h("p", { class: "small muted" }, fp.pace_measured
      ? `Counted at your own pace: ${fp.casts} casts in 10 minutes (from ${fp.logged_casts} logged casts).`
      : `Counted at ${fp.casts} casts in 10 minutes and other players' catch tables: estimates. The addon logs your own catches from now on${fp.logged_casts ? ` (${fp.logged_casts} casts so far)` : ""}; after an hour of fishing these become your numbers.`),
    (fp.keep || []).length ? h("p", { class: "small" }, `Keep for the raids${fp.sell_window ? ` and sell ${fp.sell_window}` : ""}: `,
      fp.keep.map((k, i) => [i ? "; " : "", itemLink(k.item, k.name), k.makes ? ` (${k.makes})` : ""]), ".") : null,
    (fp.cook || []).length ? h("p", { class: "small" }, "Cook before selling: ", fp.cook.map((c, i) => [i ? ", " : "", `${c.name} → ${c.product_name} (${moneyText(c.crafted_each)} vs ${moneyText(c.raw_each)} raw)`]), ".") : null,
    (fp.junk || []).length ? h("p", { class: "small muted" }, `Vendor the junk catches (${fp.junk.slice(0, 4).join(", ")}): nobody can fish for them on purpose, so the AH doesn't pay more.`) : null,
    fp.compare ? h("p", { class: "small muted" }, fp.compare) : null,
    fp.rack ? h("p", { class: "small muted" }, fp.rack) : null);
}

function nextBlock(next, reach) {
  const profs = Object.entries(next || {}).filter(([, rows]) => rows.length);
  if (!profs.length) return null;
  return h("div", { class: "farm" }, h("h3", null, "Worth leveling toward"),
    h("ul", { class: "list compact" }, profs.flatMap(([prof, rows]) => rows.map(x => x.recipe
      ? h("li", null, h("span"), h("span", { class: "what" }, itemLink(x.product, x.product_name || x.recipe)),
          h("span", { class: "price" }, money(x.profit)),
          h("div", { class: "why" }, `${prof} ${x.skill}: about ${moneyText(x.profit)} profit each, ~${Math.round(x.sold_day_est)} sell a day. You're at ${reach[prof].skill}.`))
      : h("li", null, h("span"), h("span", { class: "what" }, itemLink(x.item, x.name)),
          h("span", { class: "price" }, money(x.value_each || x.net_each)),
          h("div", { class: "why" }, x.needs_skill ? `Needs ${prof} ${x.needs_skill}` : x.needs_level ? `Needs level ${x.needs_level} zones` : `Needs ${x.needs}`,
            x.needs_skill && x.needs_level ? ` and level ${x.needs_level} zones` : "", ".",
            x.chg_7d != null && Math.abs(x.chg_7d) >= 0.2 ? ` ${x.chg_7d > 0 ? "Up" : "Down"} ${Math.round(Math.abs(x.chg_7d) * 100)}% this week.` : ""))))));
}

function setupList(setup) {
  if (!setup || !setup.length) return null;
  const open = setup.filter(x => !x.done), done = setup.filter(x => x.done);
  const item = x => h("li", { class: x.done ? "done" : null },
    h("span", { "aria-hidden": "true" }, x.done ? "\u2713" : "\u25cb"), h("span", { class: "what" }, x.what, x.optional ? h("span", { class: "muted small" }, " (optional)") : null), h("span"),
    h("div", { class: "why" }, x.why));
  return [
    open.length ? [h("h2", null, `Setup: ${open.length} step${open.length > 1 ? "s" : ""} left`), h("ul", { class: "list compact setup" }, open.map(item)),
      h("p", { class: "small muted" }, h("a", { href: `${GH}/blob/main/docs/SETUP.md` }, "How to do each step"))] : null,
    h("details", { class: "table" }, h("summary", null, `Setup done: ${done.length} of ${setup.length}`), h("ul", { class: "list compact setup" }, done.map(item)))];
}

// ------------------------------------------------------------------ wagers (cards: each one is a decision)
const KIND_WORDS = { swing: "swing", event: "event", "wild-event": "wild: event", "wild-trend": "wild: trend",
                     "wild-cap": "wild: long shot", "wild-reset": "wild: thin book", scout: "scout report", arena: "Gladiator" };
function signedMoney(c) {
  // zero is "nothing", never a signed 0c: a "+0c bad week" reads as a gain
  if (c === null || c === undefined) return h("span", { class: "muted" }, "-");
  if (Math.round(c) === 0) return h("span", { class: "muted", "aria-label": "nothing" }, "—");
  return h("span", { class: c > 0 ? "up" : "down" }, c > 0 ? "+" : "−", money(Math.abs(c)));
}
// a bad week that loses nothing says so in words: a dash read like missing data
function lossMoney(c) {
  if (c !== null && c !== undefined && Math.round(c) === 0) return h("span", { class: "up" }, "no loss");
  return signedMoney(c);
}
function chanceMeter(p, label) {
  const v = Math.round((p || 0) * 100);
  return h("div", { class: "chance" },
    h("span", { class: "big" }, `${v}%`), h("span", { class: "small" }, label || "chance it hits"),
    h("div", { class: "track", role: "meter", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": v, "aria-label": label || "Chance it hits" },
      h("div", { class: "fill", style: `width:${v}%` })));
}
// what a crafted item costs to make today (crafting.make_cost): makers answer a high price with supply
function makeLine(m, target) {
  if (!m || !m.cost) return null;
  const how = m.makes > 1 ? `${m.reagents} make ${m.makes}` : (m.reagents || "");
  const who = [m.profession, how].filter(Boolean).join(", ");
  return h("p", { class: "small muted" }, "Costs about ", money(m.cost), " to make", who ? ` (${who})` : "", ".",
    m.cooldown ? " The recipe has a cooldown, so more can't be made at will."
      : (target && target >= 1.5 * m.cost ? ` The target is ${(target / m.cost).toFixed(1)}x that.` : ""));
}
function decisionLine(c) {
  // he already holds a wager on this item: the card is today's estimate for it, not the one he placed
  if (c.held && c.held.qty) return h("p", { class: "decided skipped" }, `You hold ${c.held.qty} as a wager (paid `, money(c.held.cost, true), "): see Your wagers. This card is today's estimate for them.");
  if (c.decision === "placed") return h("p", { class: "decided placed" }, "✓ Placed. Buy it next time you're at the auction house.");
  if (c.decision === "skipped") return h("p", { class: "decided skipped" }, "Skipped.");
  return null;
}
function wagerCard(c) {
  const ifRight = c.p_hit_if_right !== null && c.p_hit_if_right !== undefined
    ? (c.kind === "scout"
        ? ` ${Math.round(c.p_hit_if_right * 100)}% if the launch pattern repeats (believed at ${c.confidence || "medium"} confidence).`
        : c.kind === "wild-cap"
          ? ` ${Math.round(c.p_hit_if_right * 100)}% if the Black Market cap pulls it up as expected (believed ${Math.round((c.event_belief || 0) * 100)}%).`
          : ` ${Math.round(c.p_hit_if_right * 100)}% if the event lifts it as expected (believed ${Math.round((c.event_belief || 0) * 100)}%).`)
    : "";
  const floor = c.floor ? [" A merchant pays ", money(c.floor), " each, so it can't lose more than ", money(Math.max(0, -(c.worst || 0))), "."] : null;
  const bad = c.downside_if_bought ?? c.downside;
  const stakeWords = c.qty ? [" Stake ", money(c.stake), "."] : c.small ? " No stake: too little gold to be worth a trip." : " No stake today.";
  // he holds it: the buy is behind him, so the chance is the holder's (the price gets to the target from today's
  // price), not "a new buy at this card's entry fills and then hits", which falls as the price climbs to the target
  const mine = !!(c.held && c.held.qty);
  const reach = x => (x.p_reach ?? x.p_hit);
  return h("article", { class: `bet wager risk-${c.risk}${c.kind.startsWith("wild") ? " wild" : ""}${c.decision ? " " + c.decision : ""}` },
    h("div", { class: "top" }, h("h3", null, itemLink(c.item, c.name)),
      h("span", { class: "kind" }, KIND_WORDS[c.kind] || c.kind), h("span", { class: `risk ${c.risk}` }, `${c.risk} risk`)),
    mine ? h("p", { class: "plan-line" }, "Today's estimate for what you hold: ", money(c.target), ` by ${dayLabel(c.by)}.`)
      : h("p", { class: "plan-line" }, c.qty ? `Buy ${c.qty} at ` : "Buy at ", money(c.entry), " or less, sell at ", money(c.target),
      ` by ${dayLabel(c.by)}.`, stakeWords),
    c.anchor ? h("p", { class: "small muted" }, "Usual lowest listing: ", money(c.anchor), ".") : null,
    makeLine(c.make, c.target),
    !mine && (c.p_fill ?? 1) < 0.9 ? h("p", { class: "small muted" }, `Your price isn't on offer right now: it came down that far in ${Math.round(c.p_fill * 100)}% of the simulated weeks.`
      + (c.p_hit_given_fill != null ? ` Once bought, it hit ${Math.round(c.p_hit_given_fill * 100)}% of the time.` : "")) : null,
    c.untested ? h("p", { class: "small muted untested" }, `Odds untested past ${c.graded_horizon || 5} days: the backtest only graded shorter wagers.`) : null,
    (c.also || []).length ? h("p", { class: "small muted" }, "Also seen for this item: ",
      ...c.also.map((a, i) => [i ? "; " : "", `${KIND_WORDS[a.kind] || a.kind || "another card"} `,
        Math.round(((mine ? reach(a) : a.p_hit) || 0) * 100) + "% for ", money(a.target), a.by ? ` by ${dayLabel(a.by)}` : ""]).flat(),
      ". Every one is paper-traded.") : null,
    h("div", { class: "odds" }, mine ? chanceMeter(reach(c), "chance it gets there from today's price") : chanceMeter(c.p_hit),
      h("div", { class: "trust" }, h("span", { class: "big" }, `${c.trust ?? "-"}`), h("span", { class: "small" }, "trust /100"))),
    // the milestones and outcomes are a new buy's, at this card's entry: his own numbers are under Your wagers
    mine ? null : h("ul", { class: "milestones" },
      h("li", null, h("b", null, `${Math.round((c.p_profit || 0) * 100)}%`), " any profit"),
      h("li", null, h("b", null, `${Math.round((c.p_double || 0) * 100)}%`), " doubles"),
      h("li", null, h("b", null, `${Math.round((c.p_half || 0) * 100)}%`), " dips to half at some point")),
    mine ? null : h("div", { class: "outcomes" },
      h("div", null, h("span", { class: "k" }, "If it hits"), h("span", { class: "v" }, signedMoney(c.upside))),
      h("div", null, h("span", { class: "k" }, "If you buy, a bad week (1 in 10)"), h("span", { class: "v" }, lossMoney(bad))),
      h("div", null, h("span", { class: "k" }, "Expected"), h("span", { class: "v" }, signedMoney(c.ev)))),
    h("p", { class: "reason" }, c.why || "", ifRight, floor),
    (c.trust_why || []).length ? h("details", { class: "why-trust" }, h("summary", null, `Why trust ${c.trust}`),
      h("p", { class: "small muted" }, c.trust_why.join("; "), ". Trust is a rule of thumb, not a measured probability: the odds check below grades the chances themselves.")) : null,
    (c.sources || []).length ? h("p", { class: "small" }, "Sources: ", c.sources.map((u, i) => [i ? ", " : "", h("a", { href: u }, new URL(u).hostname.replace(/^www\./, ""))])) : null,
    decisionLine(c));
}
// Several purchases for the same card (21 single Writs bought one by one) read as one wager: one card with the
// totals, not 21 copies of the same advice. Settled rows stay one per purchase (each has its own sale).
function groupWagers(rows) {
  const out = [], by = new Map();
  for (const r of rows) {
    if (r.open === false) { out.push(r); continue; }
    const key = [r.wager || "", r.item, r.target, r.by, r.terms, r.kind].join("|");
    const g = by.get(key);
    if (!g) { const c = { ...r, buys: 1 }; by.set(key, c); out.push(c); continue; }
    const add = k => { g[k] = (g[k] || 0) + (r[k] || 0); };
    const wqty = (g.qty || 0) + (r.qty || 0);
    if (g.breakeven != null && r.breakeven != null && wqty) g.breakeven = Math.round((g.breakeven * (g.qty || 0) + r.breakeven * (r.qty || 0)) / wqty);
    else g.breakeven = g.breakeven ?? r.breakeven;
    g.gain = g.gain != null && r.gain != null ? g.gain + r.gain : null;
    ["qty", "qty_bought", "cost", "value", "in_mail", "listed", "sold_qty", "realized"].forEach(add);
    g.each = g.qty_bought ? g.cost / g.qty_bought : g.each;
    if (r.mail_by && (!g.mail_by || r.mail_by < g.mail_by)) g.mail_by = r.mail_by;
    if (r.opened && (!g.opened || r.opened < g.opened)) g.opened = r.opened;
    g.buys += 1;
  }
  return out;
}
// His real wagers (plan.my_wagers, ledger.bet_book): what he bought for a card he placed, at what the mail says he
// paid, where it stands at today's lowest listing after the cut, and the terms the card showed when he clicked.
// Sold units nobody has taken from the mail yet: the house's snapshots show his listing gone before its time
// (ledger.gone_from_the_house). Said as what was seen, with the mail as the judge.
function seenLine(r) {
  const s = r.sold_seen;
  if (!s || !s.qty || !s.unit) return null;
  const some = s.qty >= (r.sold_qty || 0) ? "" : `${s.qty} of them `;
  return h("p", { class: "small" }, `Sold ${some}by the look of the auction house:`, s.at_text ? ` at ${s.at_text}` : "",
    " the lowest listing stood", s.low ? [" at ", money(s.low), ","] : "", " above your ", money(s.unit),
    ", so yours was gone. The mail will say for certain.");
}
function myWagerCard(r, holdWhy) {
  const each = r.each ? [" (", money(Math.round(r.each)), " each)"] : null;
  const card = r.target ? [r.terms === "placed" ? "The card you placed: " : "Linked to a suggestion: ",
    r.p_hit != null ? `${Math.round(r.p_hit * 100)}% chance of ` : "", money(r.target), r.by ? ` by ${dayLabel(r.by)}` : "", "."] : null;
  if (r.open === false) {
    return h("article", { class: "bet wager mine settled" },
      h("div", { class: "top" }, h("h3", null, itemLink(r.item, r.name)), h("span", { class: "kind" }, "settled")),
      h("p", { class: "plan-line" }, `Bought ${r.qty_bought} for `, money(r.cost, true), each, `, sold ${r.sold_qty || 0} for `, money(r.sold_net || 0), " after the cut.",
        r.unaccounted ? ` ${r.unaccounted} left your bags with no sale logged.` : ""),
      seenLine(r),
      h("div", { class: "outcomes" },
        h("div", null, h("span", { class: "k" }, "Result"), h("span", { class: "v" }, signedMoney(r.realized || 0)))),
      card ? h("p", { class: "reason" }, card) : null);
  }
  return h("article", { class: "bet wager mine" },
    h("div", { class: "top" }, h("h3", null, itemLink(r.item, r.name)), h("span", { class: "kind" }, "your wager")),
    h("p", { class: "plan-line" }, `${r.qty} held, paid `, money(r.cost, true), r.buys > 1 ? [` in ${r.buys} buys`, r.each ? [" (", money(Math.round(r.each)), " each on average)"] : null] : each, "."),
    h("div", { class: "outcomes" },
      h("div", null, h("span", { class: "k" }, "If sold now"), h("span", { class: "v" }, r.gain != null ? signedMoney(r.gain) : "-")),
      h("div", null, h("span", { class: "k" }, "Lowest listing"), h("span", { class: "v" }, r.now != null ? money(r.now) : "-")),
      h("div", null, h("span", { class: "k" }, "Break-even"), h("span", { class: "v" }, r.breakeven ? money(r.breakeven) : "-"))),
    card ? h("p", { class: "reason" }, card) : null,
    makeLine(r.make, r.target),
    r.sold_qty ? h("p", { class: "small" }, `Sold ${r.sold_qty} so far: `, signedMoney(r.realized || 0), ".") : null,
    seenLine(r),
    r.listed ? h("p", { class: "small" }, `${r.listed >= r.qty ? "All" : r.listed} on the auction house`,
      r.listed_unit ? [" at ", money(r.listed_unit)] : null, r.listed_until_text ? ` until ${r.listed_until_text}` : "", ".") : null,
    r.exit && !(r.listed >= r.qty) ? h("p", { class: "small" }, `You decided to sell${typeof r.exit === "string" ? ` on ${dayLabel(r.exit)}` : ""}: it is on today's sell list.`) : null,
    holdWhy ? h("p", { class: "small muted" }, holdWhy.replace(/^Your wager[^:]*: /, "Plan: ")) : null,
    r.mail_by ? h("p", { class: "banner small" }, `In your mail until ${dayLabel(r.mail_by)}. An auction's mail is deleted when it runs out: take them out before then.`) : null);
}
function myWagersBlock(plan) {
  const rows = groupWagers(plan.my_wagers || []);
  if (!rows.length) return null;
  const open = rows.filter(r => r.open !== false), settled = rows.filter(r => r.open === false);
  const holds = Object.fromEntries((plan.hold || []).map(x => [x.item, x.why]));
  const cost = open.reduce((a, r) => a + (r.cost || 0), 0);
  const known = open.filter(r => r.gain != null);
  const gain = known.reduce((a, r) => a + r.gain, 0);
  return [h("h2", null, "Your wagers"),
    open.length ? h("p", { class: "small muted" }, "What you bought for a card you placed, at the Amount Paid on its auction mail. ",
      money(cost, true), " in.", known.length ? [" Sold at today's lowest listings, after the 5% cut: ", signedMoney(gain), "."] : null) : null,
    h("div", { class: "bets" }, open.map(r => myWagerCard(r, holds[r.item])), settled.map(r => myWagerCard(r)))];
}
// His trading record (plan.trading_record, ledger.trading_record): every buy on a card's tip, placed or not, scored in
// real gold. Kept apart from the training dummy (paper record), which grades the cards, not his trades.
const RESULT_WORDS = { win: "Win", loss: "Loss", open: "Open", gone: "Used" };
function tradeResult(t) {
  if (t.result === "win" || t.result === "loss") return h("span", null, t.result === "win" ? "✅ " : "❌ ", RESULT_WORDS[t.result], " ", signedMoney(t.realized || 0));
  if (t.result === "gone") return h("span", { class: "muted" }, "used, no sale");
  return h("span", null, `${t.held} held`, t.now ? [": ", signedMoney(t.unrealized || 0), " now"] : null,
    t.sold_qty ? [`; sold ${t.sold_qty}: `, signedMoney(t.realized || 0)] : null, t.gone ? `; ${t.gone} used` : null);
}
function recordBlock(rec) {
  if (!rec || !(rec.trades || []).length) return null;
  const t = rec.totals || {}, tip = rec.tip || {};
  const score = t.settled ? `${t.wins}W ${t.losses}L` : "none closed";
  return [h("h2", null, "Your trading record"),
    h("p", { class: "small muted" }, "Real gold only: every buy you made on a card's tip, one row per card, at the Amount Paid on its mail. Sales count after the 5% cut. The training dummy (paper record) further down grades the cards; this grades your trades."),
    h("div", { class: "purse" },
      h("div", null, h("span", { class: "k" }, "Banked"), h("span", { class: "v" }, signedMoney(t.realized || 0))),
      h("div", null, h("span", { class: "k" }, "On the shelf (if sold now)"), h("span", { class: "v" }, signedMoney(t.unrealized || 0))),
      h("div", null, h("span", { class: "k" }, "Net"), h("span", { class: "v" }, signedMoney(t.net || 0))),
      h("div", null, h("span", { class: "k" }, "Closed trades"), h("span", { class: "v" }, score, t.win_rate != null ? ` (${Math.round(t.win_rate * 100)}%)` : ""))),
    h("p", { class: "small" },
      t.best ? ["Best: ", t.best.name, " ", signedMoney(t.best.realized), ". "] : null,
      t.worst ? ["Worst: ", t.worst.name, " ", signedMoney(t.worst.realized), ". "] : null,
      t.over_limit ? ["Slippage: ", money(t.over_limit), ` paid over the cards' limits on ${t.over_trades} trade${t.over_trades === 1 ? "" : "s"}. Buying at the limit is free gold.`] : "Every buy at or under its card's limit.",
      tip.trades ? [` ${tip.trades} of the ${t.trades} without Place (net `, signedMoney(tip.net || 0), "): scored here, outside the War Chest."] : null),
    table([{ key: "name", label: "Trade", fmt: r => [itemLink(r.item, r.name), ` ×${r.bought}`, r.placed ? "" : h("span", { class: "muted" }, " (no Place)")] },
           { key: "first", label: "Bought", fmt: r => dayLabel(String(r.first || "").slice(0, 10)) },
           { key: "each", label: "Paid each", num: true, fmt: r => r.each != null ? money(Math.round(r.each)) : "-" },
           { key: "limit", label: "Card's limit", num: true, fmt: r => r.limit ? [money(r.limit), r.over_pct ? h("span", { class: "down" }, ` +${r.over_pct}%`) : ""] : "-" },
           { key: "sold_net", label: "Sold (after cut)", num: true, fmt: r => r.sold_qty ? [`${r.sold_qty} for `, money(r.sold_net)] : "-" },
           { key: "result", label: "Result", fmt: tradeResult }], rec.trades, { cards: true })];
}
function unplacedBlock(u) {
  // capital.link placed_only (red team Dec 14c, F21): buys a card named in the 72 hours before them, made without
  // Place. They are plain purchases: the War Chest and the cap on one wager don't see them, so they are listed here.
  if (!u || !(u.cards || []).length) return null;
  const n = u.buys || 0;
  return h("div", { class: "unplaced" },
    h("p", { class: "small" }, `Bought on a card's tip without Place (last ${u.days} days): ${n} buy${n === 1 ? "" : "s"}, `, money(u.cost, true),
      ". Not counted as wagers: they use none of the War Chest or of the cap on one wager."),
    h("ul", { class: "small" }, u.cards.map(g => h("li", null,
      `${g.name || "item " + g.item} ×${g.qty}: `, money(g.cost, true), ` in ${g.buys} buy${g.buys === 1 ? "" : "s"}, card ${g.card}`,
      g.cap ? (g.over_cap ? ["; as one wager ", money(g.over_cap, true), " over the ", money(g.cap), " cap"]
        : ["; as one wager ", money(g.cap_used), " of the ", money(g.cap), " cap"]) : null,
      g.of_budget != null ? `, ${Math.round(g.of_budget * 100)}% of the War Chest.` : ".",
      g.place_until ? ` Place on today's card for it before ${savedWhen(g.place_until)} makes the buys of the day before your click a wager; otherwise they stay plain purchases.` : null))));
}
// What the War Chest waits for, in a sentence (plan.waits_word): "riding", or the goal's name without its parenthesis
// ("the Tailoring switch", owner, Dec 15).
function waitsWord(p) {
  const name = String((p && (p.name || p.until)) || "").trim();
  if (!name) return "your goal";
  if (/riding|mount/i.test(name)) return "riding";
  return name.replace(/\s*\(.*\)\s*$/, "").trim() || "your goal";
}
function warChestBlock(wc, pm, mine) {
  if (!wc) return null;
  if (pm && pm.paused) {
    return h("div", { class: "warchest" },
      h("p", { class: "banner" }, mine
        ? `War Chest (play money) opens after ${waitsWord(pm.paused)}. Until then no new stake: the cards below are paper-traded on the training dummy (paper record), so it keeps learning which kinds of wager pay.`
        : `War Chest (play money) opens after ${waitsWord(pm.paused)}. Until then nothing is staked: every card below is paper-traded on the training dummy (paper record), so it keeps learning which kinds of wager pay.`),
      unplacedBlock(wc.unplaced),
      oddsCheck(wc.odds_check));
  }
  const used = (wc.staked || 0) + (wc.exposure || 0);
  const pctUsed = wc.budget ? Math.min(100, Math.round(used / wc.budget * 100)) : 0;
  const j = wc.joint;
  return h("div", { class: "warchest" },
    h("div", { class: "purse" },
      h("div", null, h("span", { class: "k" }, "War Chest (play money)"), h("span", { class: "v" }, money(wc.budget))),
      h("div", null, h("span", { class: "k" }, "In wagers you hold"), h("span", { class: "v" }, money(wc.exposure || 0))),
      h("div", null, h("span", { class: "k" }, "Staked on today's cards"), h("span", { class: "v" }, money(wc.staked || 0))),
      h("div", { class: "meter" }, h("span", { class: "k" }, "Used"),
        h("div", { class: "track", role: "meter", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": pctUsed, "aria-label": "War Chest used" },
          h("div", { class: "fill", style: `width:${pctUsed}%` })), h("span", { class: "small muted" }, `${pctUsed}% of it`))),
    j ? h("p", { class: "small" }, `All ${j.cards} staked wagers together: about `, signedMoney(j.ev), " expected; a bad week (1 in 10) ", lossMoney(j.bad_week),
      `; ${Math.round((j.p_lose_1g || 0) * 100)}% chance of losing more than 1g in total. They share the same market and events, so they tend to win or lose together.`) : null,
    unplacedBlock(wc.unplaced),
    oddsCheck(wc.odds_check),
    (wc.sources || []).length ? h("details", { class: "table" }, h("summary", null, "How the stakes are split"),
      h("p", { class: "small muted" }, "Each wager's stake is its expected edge times its source's weight. A source earns weight by winning on the training dummy (paper record); a new one gets a small tryout. No wager gets more than your per-wager cap, and long shots share at most a quarter of the chest."),
      table([{ key: "kind", label: "Source", fmt: r => KIND_WORDS[r.kind] || r.kind }, { key: "cards", label: "Cards", num: true },
             { key: "weight", label: "Weight", num: true, fmt: r => `${r.weight}×` },
             { key: "staked", label: "Staked", num: true, fmt: r => money(r.staked) },
             { key: "record", label: "Record" }], wc.sources)) : null);
}
const CLOCK_WORDS = { daily: "once a day", hourly: "hour by hour" };
function oddsCheck(oc) {
  // are the cards' chances honest? training-dummy trades that have reached their date, graded against the chance
  // their card showed. Only the cards of the model in use now count; an earlier model's are an aside.
  if (!oc) return null;
  const g = oc.graded || 0, need = oc.needed || 50, weeksNeed = oc.weeks_needed || 0, daysNeed = oc.days_needed || 5;
  const pc = x => `${Math.round(x * 100)}%`;
  const pts = x => { const n = Math.round(x * 100); return `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n)}`; };
  // a wager is graded on its date: the ones still before it, and how many of those are already at their target
  const w = oc.waiting || 0, early = oc.early_hits || 0;
  const waiting = w
    ? ` ${w}${g ? " more" : ""} ${w === 1 ? "is" : "are"} before ${w === 1 ? "its" : "their"} date`
      + (early ? (w === 1 ? ", already at the target" : `, ${early} of them already at the target`) : "")
      + `: ${w === 1 ? "it counts on its" : "they count on their"} date.`
    : "";
  // the cards of the other simulation (wagers.sim_clock) said other chances for the same kind of wager: never blended
  const em = oc.earlier_model;
  const earlier = em && em.graded && em.said != null && em.happened != null
    ? ` The earlier model, which looked at the price ${CLOCK_WORDS[em.clock] || em.clock}, is kept apart: its ${em.graded} wager${em.graded === 1 ? "" : "s"} at ${em.graded === 1 ? "its" : "their"} date said ${pc(em.said)}, and ${pc(em.happened)} happened.`
    : "";
  if (g < need) {
    return h("p", { class: "small muted" },
      `Odds check: too early. ${g} of the ${need} wagers it needs ${g === 1 ? "has" : "have"} reached ${g === 1 ? "its" : "their"} date`,
      weeksNeed ? `, and they must come from at least ${weeksNeed} different weeks.` : ".",
      ` Then it shows whether "40% chance" really hits about 40% of the time.`, waiting, earlier);
  }
  const few = oc.verdict === "too early" && weeksNeed && (oc.weeks || 0) < weeksNeed;
  const unsettled = oc.verdict === "too early" && !few;
  const words = { "honest so far": "honest so far", "too optimistic": "too optimistic: trust the chances less", "too cautious": "too cautious: they hit more than they say" };
  const title = few ? "too early, the graded wagers come from too few weeks" : unsettled ? "too early to say, the days do not settle it yet" : words[oc.verdict] || oc.verdict;
  const off = oc.happened > oc.said ? "too cautious" : "too optimistic";
  // day by day: one day's wagers rise and fall together, so the days have to agree before the cards are called off
  const n = oc.day_gap_mean != null ? Math.abs(Math.round(oc.day_gap_mean * 100)) : 0;
  const byDay = oc.days && oc.day_gap_mean != null
    ? ` Day by day the gap (happened minus said) averages ${pts(oc.day_gap_mean)} point${n === 1 ? "" : "s"} over ${oc.days} day${oc.days === 1 ? "" : "s"} of wagers`
      + (oc.day_gap_range ? ` (90% range ${pts(oc.day_gap_range[0])} to ${pts(oc.day_gap_range[1])}).` : oc.days < daysNeed ? `; it takes ${daysNeed} days to give a range.` : ".")
    : "";
  return h("details", { class: "table" }, h("summary", null, `Odds check: ${title} (${g} graded)`),
    h("p", { class: "small muted" }, `${g} wagers have reached their date. The cards said ${pc(oc.said)} on average; ${pc(oc.happened)} happened. One vote per item and week, so a wager shown every day counts once.`,
      few ? ` They opened in ${oc.weeks || 0} week${oc.weeks === 1 ? "" : "s"} and it takes ${weeksNeed}: one week's wagers rise and fall together.` : "",
      unsettled ? ` Counted one by one the cards look ${off}, but one day's wagers rise and fall together and the days do not settle it yet.` : "",
      byDay,
      oc.once_bought ? ` Once bought: said ${pc(oc.once_bought.said)}, happened ${pc(oc.once_bought.happened)}.` : "",
      // a card's chance is about the price getting there; whether your whole size sold there is a second question
      oc.size_sold && oc.size_sold.got_there ? ` Of ${oc.size_sold.got_there} whose price got there, ${oc.size_sold.sold} sold the whole size at the target.` : "",
      waiting, earlier),
    table([{ key: "from", label: "Cards that said", fmt: r => `${Math.round(r.from * 100)}-${Math.round(r.to * 100)}%` },
           { key: "n", label: "Wagers", num: true },
           { key: "said", label: "Said", num: true, fmt: r => `${Math.round(r.said * 100)}%` },
           { key: "happened", label: "Happened", num: true, fmt: r => r.low != null ? `${Math.round(r.happened * 100)}% (${Math.round(r.low * 100)}-${Math.round(r.high * 100)})` : `${Math.round(r.happened * 100)}%` }], oc.bins || []));
}
function flipsBlock(flips, max = 8) {
  if (!flips || !flips.length) return null;
  // sure money only at the price his own game client gave: the others come last, marked (Dec 7: five flips on the
  // game data files' 2g 50s weren't there)
  const rows = [...flips].sort((a, b) => (a.confirmed === false) - (b.confirmed === false)).slice(0, max);
  const unsure = rows.filter(f => f.confirmed === false).length;
  return [h("h2", null, "Merchant flips"),
    h("p", { class: "small muted" }, `Listings under what a vendor pays, in the snapshot from ${ago(flips[0].seen)}. Buy them, sell them to any merchant.`,
      unsure ? ` ${unsure === 1 ? "One is" : `${unsure} are`} unconfirmed: that merchant price comes from the game's data files, and your game client hasn't priced it yet (the addon asks it after you log in). Hover it at a merchant before you buy any.`
        : " Each merchant price here is the one your game client gave."),
    h("ul", { class: "list compact" }, rows.map(f => f.confirmed === false
      // no gold figure on a price nobody has confirmed: the 98g "profit" of Dec 7 was a merchant paying 50s, not 2g 50s
      ? h("li", { class: "muted" }, h("span"),
          h("span", { class: "what" }, itemLink(f.item, f.name), ` ×${f.units}`),
          h("span", { class: "price" }, "unconfirmed"),
          h("div", { class: "why" }, "The game's data files say a merchant pays ", money(f.vendor), ` (${f.listings} listing${f.listings > 1 ? "s" : ""} under it); your game client hasn't priced it yet.`))
      : h("li", null, h("span"),
          h("span", { class: "what" }, itemLink(f.item, f.name), ` ×${f.units}`),
          h("span", { class: "price" }, "+", money(f.profit)),
          h("div", { class: "why" }, "Buy every listing under ", money(f.buy_under), "; a merchant pays ", money(f.vendor), ` (${f.listings} listing${f.listings > 1 ? "s" : ""}).`))))];
}

function bargainsBlock(bs, max = 6, maxCost = null) {
  const rows = (bs || []).filter(b => maxCost === null || b.buy_under * b.units <= maxCost);
  if (!rows.length) return null;
  return [h("h2", null, "Bargains"),
    h("p", { class: "small muted" }, "One-off cheap listings in the last snapshot, well under the usual lowest price. Grab them only if you're at the AH now: they rarely last, and reselling takes a listing that has to sell.",
      maxCost !== null ? " While you save for riding, only the cheap ones are shown here." : ""),
    h("ul", { class: "list compact" }, rows.slice(0, max).map(b => h("li", null, h("span"),
      h("span", { class: "what" }, itemLink(b.item, b.name), ` ×${b.units}`),
      h("span", { class: "price" }, "+", money(b.profit)),
      h("div", { class: "why" }, "Buy under ", money(b.buy_under), " (", money(b.buy_under * b.units), " for all); it usually lists at ", money(b.usual), b.seen ? `, seen ${ago(b.seen)}` : "", "."))))];
}

async function viewBets(paint) {
  const plan = await load("plan");
  const pf = await load("portfolio").catch(() => ({}));
  setFresh(plan.data_as_of, await source());
  const pm = (plan.capital || {}).play_money || {};
  const cards = plan.wagers || [];
  const staked = cards.filter(c => c.qty > 0), watching = cards.filter(c => !c.qty);
  const solid = staked.filter(c => !c.kind.startsWith("wild")), longs = staked.filter(c => c.kind.startsWith("wild"));
  const ps = pf.paper_summary || {};
  const kinds = Object.entries(ps.by_kind || {}).map(([k, v]) => ({ kind: k, ...v }));
  const mine = (pf.manual_bets || []).map(b => ({ ...b, source: "recorded" }));
  const book = groupWagers((plan.my_wagers || []).filter(r => r.open !== false));
  const bookCost = book.reduce((a, r) => a + (r.cost || 0), 0);
  const ev = staked.reduce((a, c) => a + (c.ev || 0), 0);
  const hero = pm.paused
    ? (book.length
        ? h("h1", { class: "hero" }, `${book.length} wager${book.length > 1 ? "s" : ""} of yours open, `, money(bookCost, true), ` in. No new stakes until ${waitsWord(pm.paused)}.`)
        : h("h1", { class: "hero" }, `Paper wagers only until ${waitsWord(pm.paused)}`))
    : h("h1", { class: "hero" }, staked.length ? `${staked.length} wager${staked.length > 1 ? "s" : ""} worth a stake today, about ` : "No wager earns a stake today",
        staked.length ? money(ev) : null, staked.length ? " expected." : null);
  // his own wagers come first; the cards (today's suggestions) follow under their own heading
  const lede = h("p", { class: "lede" }, "Each card is 2,000 simulated weeks of lowest listings that follow the forecast, with the merchant floor under them. The chance is how often the target was reached, the bad week is the 1-in-10 worst result once you've bought, and trust says how much those numbers deserve belief. ",
    pm.paused ? (book.length ? `No new stake while the War Chest waits for ${waitsWord(pm.paused)}.` : `Nothing is staked while the War Chest waits for ${waitsWord(pm.paused)}.`)
      : "To place one: ✅ on Nixxle's card in Discord, or Place in the Quest Log in game (/gl). Every card goes on the training dummy (paper record) either way.");
  paint(
    hero,
    recordBlock(plan.trading_record),
    (plan.my_wagers || []).length ? [myWagersBlock(plan), h("h2", null, "Today's cards"), lede] : lede,
    warChestBlock(plan.war_chest, pm, book.length > 0),
    solid.length ? h("div", { class: "bets" }, solid.map(wagerCard)) : pm.paused ? null : h("p", { class: "empty" }, "Nothing has a 5% expected edge today. No wager beats a bad wager."),
    longs.length ? [h("h2", null, "Long shots"),
      h("p", { class: "lede" }, "Small stakes on big moves that rarely happen: together they get at most a quarter of the War Chest. Read the upside and the chance together. Black Market caps: Forever caps the price of scarce raid materials; materials far under their cap tend to climb as raid tiers open, but slowly."),
      h("div", { class: "bets" }, longs.map(wagerCard))] : null,
    flipsBlock(plan.flips, 12),
    bargainsBlock(plan.bargains, 8),
    watching.length ? [h("h2", null, pm.paused ? "On the training dummy" : "Watching"),
      h("p", { class: "small muted" }, pm.paused ? "What the cards would say if the War Chest were open. Tap a name for its chart." : "Cards without a stake: too little edge, waiting for a better price, too small to be worth a trip, or the chest is spent."),
      h("div", { class: "bets" }, watching.slice(0, 6).map(wagerCard)),
      watching.length > 6 ? table([{ key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) }, { key: "kind", label: "Kind", fmt: r => KIND_WORDS[r.kind] || r.kind },
             { key: "entry", label: "Buy at", num: true, fmt: r => money(r.entry) }, { key: "target", label: "Target", num: true, fmt: r => money(r.target) },
             { key: "by", label: "By", fmt: r => dayLabel(r.by) }, { key: "p_hit", label: "Chance", num: true, fmt: r => `${Math.round(r.p_hit * 100)}%` },
             { key: "trust", label: "Trust", num: true }], watching.slice(6), { cards: true }) : null] : null,
    ...(mine.length ? section("Wagers recorded by hand", table([
      { key: "item", label: "Item", fmt: r => r.item_id ? itemLink(r.item_id, r.item) : r.item },
      { key: "kind", label: "Kind" }, { key: "status", label: "Status" },
      { key: "entry_copper", label: "Entry", num: true, fmt: r => r.entry_copper !== undefined ? money(r.entry_copper) : r.entry !== undefined ? money(r.entry) : "-" },
      { key: "target_copper", label: "Target", num: true, fmt: r => r.target_copper !== undefined ? money(r.target_copper) : r.target !== undefined && typeof r.target === "number" ? money(r.target) : "-" },
      { key: "target_date", label: "By", fmt: r => r.target_date ? dayLabel(r.target_date) : "-" },
      { key: "source", label: "Source" }], mine, { cards: true })) : (plan.my_wagers || []).length ? [] : section("Your wagers", h("p", { class: "empty" }, "No wagers yet. Buying what a card you placed names links it here by itself."))),
    ...section("The training dummy (paper record)", h("p", { class: "lede" }, paperLede(ps)),
      ps.count ? h("p", { class: "small muted" }, "A paper trade buys only once the lowest listing reaches its price, and only what was listed within 10% of that listing. It is a hit only when the units that sold at the target or above cover what it bought: what sold there counts at the target, the rest at the going price. A result counts on the wager's date and not before: a hit is known at once and a miss only at the date, so counting them as they come in would show the winners first. Averages count any one trade at most +200%.",
        ps.touched ? ` Of ${ps.touched.n} trade${ps.touched.n === 1 ? "" : "s"} whose price got to the target, ${ps.touched.sold_size} sold the whole size there.` : "") : null,
      // results settled before the rules changed (Nov 29, 2026) stay on file as scored and out of the numbers
      ps.set_aside ? h("p", { class: "small muted" }, `Set aside: ${ps.set_aside.closed} result${ps.set_aside.closed === 1 ? "" : "s"} settled before Nov 29 under the first rules, where the price touching the target counted as selling the whole size at once (${ps.set_aside.hits} hit${ps.set_aside.hits === 1 ? "" : "s"}`,
        ps.set_aside.avg_return != null ? [", ", pctEl(ps.set_aside.avg_return), " on average"] : null, "). They are not in the numbers here.") : null,
      kinds.length ? table([{ key: "kind", label: "Kind", fmt: r => KIND_WORDS[r.kind] || r.kind }, { key: "count", label: "Tracked", num: true }, { key: "closed", label: "At their date", num: true },
        { key: "hit_rate", label: "Hit rate", num: true, fmt: r => r.hit_rate === null || r.hit_rate === undefined ? "-" : `${Math.round(r.hit_rate * 100)}%` },
        { key: "avg_return_closed", label: "Avg return (at their date)", num: true, fmt: r => r.avg_return_closed === null || r.avg_return_closed === undefined ? "-" : pctEl(r.avg_return_closed) },
        { key: "early_hits", label: "Hit early, not counted yet", num: true, fmt: r => r.early_hits || "-" },
        { key: "avg_return_open_mark", label: "Open, marked now", num: true, fmt: r => r.avg_return_open_mark === null || r.avg_return_open_mark === undefined ? "-" : pctEl(r.avg_return_open_mark) }], kinds, { cards: true }) : null,
      (pf.paper || []).length ? h("details", { class: "table" }, h("summary", null, "Recent training-dummy wagers"), table([
        { key: "opened", label: "Opened", fmt: r => dayLabel(r.opened) }, { key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) },
        { key: "kind", label: "Kind", fmt: r => KIND_WORDS[r.kind] || r.kind }, { key: "entry", label: "Entry", num: true, fmt: r => money(r.entry) },
        { key: "target", label: "Target", num: true, fmt: r => money(r.target) },
        { key: "status", label: "Status", fmt: r => r.status === "hit" && r.matured === false ? "hit early" : r.status },
        { key: "sold_at_target", label: "Sold at target", num: true, fmt: r => r.filled_qty ? `${r.sold_at_target || 0} of ${r.filled_qty}` : "-" },
        { key: "return", label: "Return", num: true, fmt: r => r.return === null || r.return === undefined ? "-" : pctEl(r.return) }], pf.paper, { sort: "opened", cards: true })) : null));
}

// The paper record in one paragraph: what is tracked, and what is counted (a result counts on the wager's date).
function paperLede(ps) {
  if (!ps.count) return "Starts filling in after the first day of suggestions.";
  const done = ps.closed || 0, early = ps.early_hits || 0;
  const hit = ps.hit_rate !== null && ps.hit_rate !== undefined ? `${Math.round(ps.hit_rate * 100)}% hit the target` : null;
  return `${ps.count} suggestion${ps.count === 1 ? "" : "s"} tracked: ${ps.filled ?? ps.count} bought at their price, ${ps.waiting || 0} waiting for it`
    + `${ps.unfilled ? `, ${ps.unfilled} never got it` : ""}${ps.void ? `, ${ps.void} void (crafts you couldn't make)` : ""}. `
    + (done ? `${done} of the bought ones ${done === 1 ? "has" : "have"} reached ${done === 1 ? "its" : "their"} date${hit ? `: ${hit}` : ""}${done < 20 ? " (too few to tell)" : ""}.`
            : "None of the bought ones has reached its date yet.")
    + (early ? ` ${early}${done ? " more" : ""} hit early and count${early === 1 ? "s" : ""} on ${early === 1 ? "its" : "their"} date.` : "")
    + (ps.set_aside ? ` ${ps.set_aside.closed} earlier result${ps.set_aside.closed === 1 ? " is" : "s are"} set aside (below).` : "");
}

function indexBlock(sum) {
  const ix = (sum.index || []).filter(r => r.index != null);
  if (ix.length < 4) return null;
  const pts = ix.map(r => [new Date(r.day + "T12:00:00Z"), r.index]);
  const first = ix[0], last = ix[ix.length - 1];
  const chg = last.index / first.index - 1;
  const drift = sum.health && sum.health.market_drift_week;
  return h("div", { class: "index" },
    h("h2", null, `Market index: ${chg >= 0 ? "up" : "down"} ${Math.round(Math.abs(chg) * 100)}% since ${dayLabel(first.day)}`),
    h("p", { class: "small muted" }, `How the ${last.n_items} most-listed trade goods and consumables moved together (the middle of their day-to-day changes, chained; ${dayLabel(first.day)} = 100).`,
      sum.data_source === "auctionator" ? " Built from your Auctionator scans; days that scanned only part of the market are left out." : "",
      drift ? ` Forecasts include ${(drift * 100).toFixed(1)}% a week of market drift.` : " Forecasts don't add market drift yet."),
    lineChart({ label: "Market index", height: 160, daily: true, yfmt: v => Math.round(v), series: [{ name: "Index", color: "var(--series-1)", pts }] }));
}

async function viewMarket(paint) {
  const mk = await load("market");
  const sum = await load("summary").catch(() => ({}));
  setFresh(mk.data_as_of, mk.data_source);
  const rows = (mk.rows || []).filter(r => r.name && !/^item \d+$/.test(r.name));
  const sales = rows.some(r => (r.turnover_day || 0) > 0);
  const tags = [...new Set(rows.flatMap(r => r.tags || []))].filter(t => !["curated"].includes(t)).sort();
  let q = "", tag = "", liquid = false, kind = "materials";
  const narrow = () => window.innerWidth < 640;
  const kindOk = r => { const t = r.tags || []; const gear = t.includes("gear"), recipe = t.includes("recipe");
    return kind === "all" || (kind === "gear" ? gear : kind === "recipe" ? recipe : !gear && !recipe); };
  const out = h("div");
  const cols = [
    { key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) },
    { key: "min", label: "Lowest", num: true, fmt: r => money(r.min) },
    { key: "mkt", label: "Market", num: true, fmt: r => money(r.mkt) },
    { key: "chg_24h", label: "24h", num: true, fmt: r => pctEl(r.chg_24h) },
    { key: "chg_7d", label: "7d", num: true, fmt: r => pctEl(r.chg_7d) },
    { key: "sold_day_lo", label: "Sells/day", num: true, fmt: r => r.sold_day_lo === null || r.sold_day_lo === undefined ? "-" : Math.round(r.sold_day_lo).toLocaleString() },
    { key: "qty", label: "Listed", num: true, fmt: r => (r.qty || 0).toLocaleString() },
    { key: "band_pos", label: "7d range", nosort: false, fmt: r => r.band_pos === null || r.band_pos === undefined ? "-" :
      h("span", { class: "bandpos", title: `${Math.round(Math.max(0, Math.min(1, r.band_pos)) * 100)}% up its 7-day range` }, h("span", { style: `left:${Math.round(Math.max(0, Math.min(1, r.band_pos)) * 100)}%` })) },
    { key: "peer_gap", label: "vs houses", num: true, fmt: r => r.peer_gap === null || r.peer_gap === undefined ? "-" :
      h("span", { title: `The other houses: ${r.peer_mkt ? (r.peer_mkt / 10000).toFixed(2) + "g" : "?"} (median). Gaps came back about a third within the day.` }, pctEl(Math.expm1(r.peer_gap))) },
    { key: "exp_return_best", label: "Forecast", num: true, fmt: r => r.best_median ? h("span", null, money(r.best_median), " ", h("span", { class: "muted small" }, r.best_target ? dayLabel(r.best_target) : "")) : "-" },
    mk.data_source === "auctionator" || !sales
      ? { key: "value", label: "Gold listed", num: true, sort: r => (r.mkt || 0) * (r.qty || 0), fmt: r => moneyBig((r.mkt || 0) * (r.qty || 0)) }
      : { key: "turnover_day", label: "Traded/day", num: true, fmt: r => money(r.turnover_day) },
  ].filter(c => !(mk.data_source === "auctionator" && ["sold_day_lo", "chg_24h"].includes(c.key)));
  const render = () => {
    const ql = q.toLowerCase();
    const data = rows.filter(r => (!ql || (r.name || "").toLowerCase().includes(ql)) && (ql || kindOk(r)) && (!tag || (r.tags || []).includes(tag)) && (!liquid || (r.sold_day_lo || 0) >= 20));
    const shown = narrow() ? cols.filter(c => ["name", "min", "chg_7d", "value", "turnover_day"].includes(c.key)) : cols;
    out.replaceChildren(h("p", { class: "small muted" }, `${data.length} of ${rows.length} items${data.length > 300 ? " (showing 300: search or filter to narrow)" : ""}`),
      table(shown, data, { sort: mk.data_source === "auctionator" || !sales ? "value" : "turnover_day", limit: 300 }));
  };
  const tools = h("div", { class: "tools" },
    h("input", { type: "search", placeholder: "Search items", "aria-label": "Search items", oninput: e => { q = e.target.value; render(); } }),
    h("select", { "aria-label": "Kind of item", onchange: e => { kind = e.target.value; render(); } },
      h("option", { value: "materials" }, "Materials and consumables"), h("option", { value: "gear" }, "Gear"),
      h("option", { value: "recipe" }, "Recipes"), h("option", { value: "all" }, "Everything")),
    h("select", { "aria-label": "Filter by tag", onchange: e => { tag = e.target.value; render(); } }, h("option", { value: "" }, "All tags"), tags.map(t => h("option", { value: t }, t.replace(/_/g, " ")))),
    mk.data_source === "auctionator" || !sales ? null : h("label", { class: "liquid" }, h("input", { type: "checkbox", onchange: e => { liquid = e.target.checked; render(); } }), " Liquid only (20+ sales a day)"));
  render();
  const lede = mk.data_source === "auctionator"
    ? "The Horde Normal auction house from your Auctionator scans: the day's lowest listing and how many were up. Sales and depth arrive once the Blizzard API collector runs. Biggest markets (gold listed) first."
    : "Every tracked item on the Horde Normal auction house. Market value is the average of the cheapest 15% of units; sales are estimated from what leaves the book between hourly snapshots.";
  paint(h("h1", { class: "hero" }, "Auction House"), h("p", { class: "lede" }, lede, !sales && mk.data_source !== "auctionator" ? " Sales show up once a day of hourly snapshots has been collected." : ""),
    indexBlock(sum), resetsBlock(mk.resets || []), h("h2", null, "Items"), tools, out);
}

// buyouts-and-relists (learn/resets/): one seller's price, usually undercut within hours
function resetsBlock(rows) {
  if (!rows.length) return null;
  const hours = x => x === null || x === undefined ? null : x < 1 ? "under 1 h" : `${Math.round(x)} h`;
  const when = iso => new Date(iso).toLocaleString(undefined, { weekday: "short", hour: "numeric", minute: "2-digit" });
  return section("Bought out and relisted", h("p", { class: "small muted" },
    "Someone bought the cheap listings and put them back up at one much higher price. Most are undercut within hours: ",
    "don't buy into one, and if you hold some, sell into it at the lowest listing."),
    table([
      { key: "ts", label: "When", fmt: r => when(r.ts) },
      { key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) },
      { key: "before", label: "Before", num: true, fmt: r => money(r.before) },
      { key: "relist", label: "Relisted at", num: true, fmt: r => money(r.relist) },
      { key: "bought", label: "Bought", num: true, fmt: r => (r.bought || 0).toLocaleString() },
      { key: "now", label: "Lowest now", num: true, fmt: r => r.now === null || r.now === undefined ? "-" : money(r.now) },
      { key: "hours_to_half", label: "Half undone in", num: true, fmt: r => hours(r.hours_to_half) || "not yet" },
    ], rows, { sort: "ts", limit: 12, cards: true }));
}

async function viewItem(id, paint) {
  const [d, cal] = await Promise.all([load(`items/${id}`).catch(() => null), load("calendar").catch(() => ({ events: [] }))]);
  if (!d) {
    const mk = await load("market").catch(() => ({ rows: [] }));
    const r = (mk.rows || []).find(x => String(x.item) === String(id));
    if (!r) { paint(h("h1", { class: "hero" }, "Item not tracked yet"), h("p", { class: "lede" }, "It isn't on the auction house in our data. Items get a page once they show up in a scan.")); return; }
    paint(h("h1", { class: "hero" }, r.name || `Item ${id}`),
      h("div", null, (r.tags || []).filter(t => t !== "curated").map(t => h("span", { class: "tag" }, t.replace(/_/g, " ")))),
      h("div", { class: "statrow" },
        h("div", null, h("span", { class: "k" }, "Lowest"), money(r.min)), h("div", null, h("span", { class: "k" }, "7 days"), pctEl(r.chg_7d)),
        h("div", null, h("span", { class: "k" }, "Listed"), (r.qty || 0).toLocaleString()),
        r.best_median ? h("div", null, h("span", { class: "k" }, `Forecast ${r.best_target ? dayLabel(r.best_target) : ""}`), money(r.best_median)) : null),
      h("p", { class: "empty" }, "No chart for this item yet: charts are built for the biggest markets, your holdings, bets and alerts."));
    return;
  }
  const v = d.view || {};
  const hr = d.hourly || {}, dy = d.daily || {};
  const hourly = (hr.ts || []).length >= 6;
  const ts = hourly ? (hr.ts || []).map(t => new Date(t)) : (dy.day || []).map(t => new Date(t + "T12:00:00Z"));
  const mkt = ts.map((t, i) => [t, hourly ? hr.mkt[i] : dy.mkt_avg[i]]), mn = ts.map((t, i) => [t, hourly ? hr.min[i] : dy.min_low[i]]);
  const evShort = {};
  (cal.events || []).forEach(e => { evShort[e.id] = e.short || e.name.split(" - ")[0]; });
  const whenLabel = l => {
    if (l.startsWith("+")) return `${l.slice(1)} ahead`;
    const m = l.match(/^(.*?)([+-]\d+d)$/);
    const name = (evShort[m ? m[1] : ""] || (m ? m[1] : "")).replace(/^the /, "");
    return m ? `${name[0].toUpperCase()}${name.slice(1)} ${m[2].replace("-", "\u2212")}` : l;
  };
  const fc = (d.forecast || []).filter(p => p.label.startsWith("+")).map(p => [new Date(p.target), p.median, p.p10, p.p90]).sort((a, b) => a[0] - b[0]);
  const now = ts.length ? ts[ts.length - 1] : new Date();
  const fcLine = fc.length ? [[now, v.mkt || (mkt.length ? mkt[mkt.length - 1][1] : fc[0][1])]].concat(fc.map(p => [p[0], p[1]])) : [];
  const band = fc.length ? { name: "Forecast 10-90%", color: "var(--series-1)", pts: [[now, fcLine[0][1], fcLine[0][1]]].concat(fc.map(p => [p[0], p[2], p[3]])) } : null;
  const cap1 = x => x ? x[0].toUpperCase() + x.slice(1) : x;
  const markers = (cal.events || []).filter(e => !e.recurring && !["market_rule", "launch"].includes(e.type))
    .map(e => ({ t: new Date(e.start), label: cap1((e.short || e.name.split(" - ")[0]).replace(/^the /, "")) }));
  const yfmt = c => moneyText(c);
  const priceChart = lineChart({ label: `${v.name} price history and forecast`, height: 240, yfmt, markers, daily: !hourly,
    series: [{ name: "Market value", color: "var(--series-1)", pts: mkt }, { name: "Lowest buyout", color: "var(--series-2)", pts: mn },
             ...(fcLine.length ? [{ name: "Forecast", color: "var(--series-1)", pts: fcLine, dash: true }] : [])], band });
  const qty = ts.map((t, i) => [t, hourly ? hr.qty[i] : dy.qty_avg[i]]);
  const supplyChart = lineChart({ label: `${v.name} quantity listed`, height: 150, yZero: true, daily: !hourly, yfmt: n => Math.round(n).toLocaleString(),
    series: [{ name: "Listed", color: "var(--series-1)", pts: qty }] });
  const days = (dy.day || []).map((t, i) => [new Date(t + "T12:00:00Z"), dy.sold_lo[i], dy.sold_hi[i]]).filter(p => p[1] >= 0).slice(-30);
  const salesChart = barChart({ name: "Sold (low estimate)", color: "var(--series-1)", pts: days, yfmt: n => Math.round(n).toLocaleString(),
    tipExtra: p => [{ name: "High estimate", value: Math.round(p[2]).toLocaleString() }] });
  const rowsTable = ts.map((t, i) => hourly ? ({ t, mkt: hr.mkt[i], min: hr.min[i], qty: hr.qty[i], lo: hr.sold_lo[i], hi: hr.sold_hi[i] })
    : ({ t, mkt: dy.mkt_avg[i], min: dy.min_low[i], qty: dy.qty_avg[i], lo: dy.sold_lo[i], hi: dy.sold_hi[i] })).reverse();
  const backfillOnly = !hourly && v.data_quality === "backfill";
  paint(
    h("h1", { class: "hero" }, v.name || `Item ${id}`),
    h("div", null, (v.tags || []).filter(t => t !== "curated").map(t => h("span", { class: "tag" }, t.replace(/_/g, " ")))),
    h("div", { class: "statrow" },
      h("div", null, h("span", { class: "k" }, backfillOnly ? "Lowest (last scan)" : "Lowest"), money(v.min)),
      backfillOnly && v.mkt === v.min ? null : h("div", null, h("span", { class: "k" }, "Market"), money(v.mkt)),
      backfillOnly && (v.chg_24h === null || v.chg_24h === undefined) ? null : h("div", null, h("span", { class: "k" }, "24 hours"), pctEl(v.chg_24h)),
      h("div", null, h("span", { class: "k" }, "7 days"), pctEl(v.chg_7d)),
      // a good without hourly rows has its sales counted from the daily rows (auctionator.daily_sales) since Dec 6;
      // only an Auctionator scan has none
      backfillOnly && (v.sold_day_lo === null || v.sold_day_lo === undefined) ? null : h("div", null, h("span", { class: "k" }, "Sells per day"), v.sold_day_lo === null || v.sold_day_lo === undefined ? "-" : `${Math.round(v.sold_day_lo)}-${Math.round(v.sold_day_hi || v.sold_day_lo)}`),
      h("div", null, h("span", { class: "k" }, "Listed"), (v.qty || 0).toLocaleString()),
      v.cap ? h("div", null, h("span", { class: "k" }, "Black Market cap"), money(v.cap)) : null,
      v.vendor_sell ? h("div", null, h("span", { class: "k" }, "Vendor pays"), money(v.vendor_sell)) : null,
      v.peer_mkt ? h("div", null, h("span", { class: "k" }, "Other houses"), money(v.peer_mkt), " ", pctEl(v.peer_gap === null || v.peer_gap === undefined ? null : Math.expm1(v.peer_gap))) : null,
      v.best_median ? h("div", null, h("span", { class: "k" }, `Forecast ${v.best_target ? dayLabel(v.best_target) : ""}`), money(v.best_median)) : null),
    h("section", { class: "chart" }, h("h3", null, "Price"), h("div", { class: "sub" }, hourly ? "Hourly, with the forecast and content events" : "Daily from your Auctionator scans, with the forecast and content events"),
      legend([{ name: hourly ? "Market value" : "Day's typical lowest", color: "var(--series-1)" }, { name: hourly ? "Lowest buyout" : "Day's lowest", color: "var(--series-2)" }, { name: "Forecast", color: "var(--series-1)", kind: "dash" }, { name: "Forecast 10-90%", color: "var(--series-1)", kind: "band" }]),
      priceChart,
      h("details", { class: "table" }, h("summary", null, "Show as a table"), table([
        { key: "t", label: hourly ? "Time" : "Day", fmt: r => r.t.toLocaleString(undefined, hourly ? { month: "short", day: "numeric", hour: "numeric" } : { month: "short", day: "numeric" }) },
        { key: "mkt", label: "Market", num: true, fmt: r => money(r.mkt) }, { key: "min", label: "Lowest", num: true, fmt: r => money(r.min) },
        { key: "qty", label: "Listed", num: true }, { key: "lo", label: "Sold (est.)", num: true, fmt: r => r.lo < 0 ? "-" : `${r.lo}-${r.hi}` }], rowsTable, { limit: 400 }))),
    h("section", { class: "chart" }, h("h3", null, "Supply"), h("div", { class: "sub" }, hourly ? "Units listed, hourly" : "Most units seen listed each scanned day"), supplyChart),
    backfillOnly ? h("section", { class: "chart" }, h("h3", null, "Sales"), h("p", { class: "empty" }, "Scans show what is listed, not what sold. Sales estimates start when the Blizzard API collector runs (hourly snapshots).")) :
      h("section", { class: "chart" }, h("h3", null, "Sales"), h("div", { class: "sub" }, "Estimated units sold per market day (low estimate; hover for the high)"), salesChart),
    d.forecast && d.forecast.length ? section("Forecast", table([
      { key: "label", label: "When", fmt: r => h("span", null, dayLabel(r.target), h("div", { class: "small muted" }, whenLabel(r.label))) },
      { key: "median", label: "Median", num: true, fmt: r => money(r.median) },
      { key: "p10", label: "Likely range", num: true, fmt: r => h("span", { class: "small" }, moneyText(r.p10), "\u2013", moneyText(r.p90)) },
      { key: "drivers", label: "Drivers", fmt: r => (r.drivers || "").replace(/,/g, ", ") || "trend only" }], d.forecast, { sort: "h_days", dir: 1 })) : null,
    v.note ? h("p", { class: "small muted" }, v.note) : null);
}

// His selling record (plan.selling, written by selling.record). One auction is the unit, counted from the first post
// the addon logged itself: from then the log holds both what he posted and how it ended. Auctionator's older posting
// history is named, never counted. Every share comes with its counts and nothing is advised: the line this section
// used to end with ("price at the lowest listing and post what actually moves") was not drawn from his record.
function sellingBlock(rec) {
  if (!rec) return null;
  const out = rec.left_out || {};
  const n = (k, one, more) => `${k} ${k === 1 ? one : more}`;
  const and = parts => parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}` : parts.join("");
  const span = !out.first_day ? "" : out.first_day === out.last_day ? ` (${dayLabel(out.first_day)})` : ` (${dayLabel(out.first_day)} to ${dayLabel(out.last_day)})`;
  const older = out.posts ? `${n(out.posts, "earlier post", "earlier posts")} in Auctionator's history${span}` : "";
  // the mails read before his first logged post: the ends of those older posts
  const theirSales = out.sales ? [n(out.sales, "sale", "sales"), ` that ${out.sales === 1 ? "was" : "were"} in your mail `,
    older ? "by then (" : "before the addon logged your first post (", money(out.earned), ")"] : null;
  if (!rec.auctions) {
    return out.posts ? section("Your selling record", h("p", null, "Nothing to count yet: the addon has not logged an auction of yours. ",
      `There ${out.posts === 1 ? "is" : "are"} ${older}, but the log does not say how they ended.`)) : null;
  }
  const e = rec.ends || {}, sp = rec.speed, dep = rec.deposits || {}, due = rec.unpaid || {}, most = rec.mostly;
  const noEnd = (e.pending || 0) + (e.unknown || 0);
  const ends = [e.sold ? `${e.sold} sold` : null, e.part ? `${e.part} sold in part` : null, e.expired ? `${e.expired} ran out` : null,
    e.cancelled ? `you cancelled ${e.cancelled}` : null, e.up ? `${e.up} ${e.up === 1 ? "is" : "are"} still up` : null,
    noEnd ? `${noEnd} ${noEnd === 1 ? "has" : "have"} no known end yet` : null].filter(Boolean);
  // how fast the ones that sold went: a count, and "at least", since a sale the game did not time is put at the latest it can be
  const within = !sp || !sp.n ? "" : sp.minute ? "within a minute of posting" : sp.hour ? "within an hour of posting" : "";
  const quick = within ? (sp.minute || sp.hour) : 0;
  const lead = most ? [`${most.expired} of the ${e.expired} that ran out were `, itemLink(most.item, most.name),
    most.known ? `; of the other ${most.known} with a known end, ${most.sold} sold${within ? `, at least ${quick} of them ${within}` : ""}.` : "."]
    : within ? `At least ${quick} of the ${sp.n} that sold went ${within}.` : null;
  const lost = (due.auctions || 0) - (due.waiting || 0);      // sold by the game's word, the mailbox read since, and no mail row
  const money3 = [rec.sales ? ["Your sales brought ", money(rec.earned), " after the cut"] : null,
    due.waiting ? [rec.sales ? `, ${due.waiting} more` : n(due.waiting, "auction", "auctions"), " sold that your mail has not shown yet",
      due.owed ? [" (about ", money(due.owed), ")"] : null] : null,
    dep.known ? [rec.sales || due.waiting ? ", and the " : "The ", `${dep.unsold} that did not sell cost `, money(dep.lost), " in deposits",
      dep.known < dep.unsold ? ` (known for ${dep.known} of them)` : ""] : null].filter(Boolean);
  const rows = [...(rec.best || []), ...(rec.stuck || []).filter(r => !(rec.best || []).some(b => b.item === r.item))];
  const shares = (cmp, names, title) => cmp && cmp.show ? h("p", { class: "small muted" }, title,
    names.filter(([k]) => (cmp.groups || {})[k]).map(([k, label]) => `${label} ${cmp.groups[k].sold} of ${cmp.groups[k].n} sold`).join(", "),
    ` (counts from ${n(cmp.cases, "post", "posts")}, not a rule).`) : null;
  return section("Your selling record",
    h("p", null, `Since ${dayLabel(rec.since_day)} the addon has logged ${n(rec.auctions, "auction", "auctions")} of yours`,
      rec.posts && rec.posts !== rec.auctions ? ` (${n(rec.posts, "post", "posts")})` : "", `: ${and(ends)}.`, lead ? [" ", lead] : null),
    money3.length ? h("p", null, money3, ".") : null,
    rows.length ? table([
      { key: "name", label: "Item", nosort: true, fmt: r => itemLink(r.item, r.name) },
      { key: "auctions", label: "Posted", num: true, nosort: true }, { key: "sold", label: "Sold", num: true, nosort: true },
      { key: "expired", label: "Ran out", num: true, nosort: true },
      { key: "earned", label: "After the cut", num: true, nosort: true, fmt: r => r.earned ? money(r.earned) : null }], rows) : null,
    h("p", { class: "small muted" }, `Counted to ${dayLabel(rec.through_day || rec.since_day)}, the newest entry in the log`,
      rec.by_house ? `; ${n(rec.by_house, "end comes", "ends come")} from the auction house's hourly snapshots, not from your mail` : "", ".",
      lost > 0 ? ` ${n(lost, "sale has", "sales have")} no mail in the log.` : "",
      older || theirSales ? [" Not counted: ", older ? `${older}, from before the addon logged your posts` : "", older && theirSales ? ", and " : "", theirSales, "."] : null,
      out.stray ? [` ${n(out.stray, "sale", "sales")} in your mail ${out.stray === 1 ? "fits" : "fit"} no auction the addon logged (`, money(out.stray_earned), "), so not counted either."] : null,
      out.unlogged ? ` ${n(out.unlogged, "later post is", "later posts are")} only in Auctionator's history, so not counted either.` : ""),
    shares(rec.by_price, [["under", "under it"], ["at", "at it"], ["above", "above it"]], "Your price against the lowest listing when you posted: "),
    shares(rec.by_hours, [["2", "2 hours"], ["8", "8 hours"], ["24", "24 hours"]], "By how long you listed: "));
}

async function viewHoldings(paint) {
  const pf = await load("portfolio");
  const plan = await load("plan").catch(() => ({}));
  const p = pf.portfolio || {};
  // the units the plan keeps (supplies, tools, what he bought lately) by item; the rest of a stack is goods: the units
  // of a wager on a scroll he could also read, the ones he listed of something he uses
  const keptQty = new Map();
  (plan.kept || []).forEach(k => keptQty.set(k.item, (keptQty.get(k.item) || 0) + (k.qty || 0)));
  const named = (pf.portfolio || {}).positions || [];
  const part = (r, q) => q >= r.qty ? r : { ...r, qty: q, value: Math.round((r.value || 0) * q / r.qty),
    unrealized: r.unrealized === null || r.unrealized === undefined ? r.unrealized : Math.round(r.unrealized * q / r.qty) };
  const pos = named.filter(r => r.qty > (keptQty.get(r.item) || 0) && !/^item \d+$/.test(r.name || ""))
    .map(r => part(r, r.qty - (keptQty.get(r.item) || 0)));
  const supplies = named.filter(r => keptQty.has(r.item)).map(r => part(r, Math.min(r.qty, keptQty.get(r.item))));
  const unnamed = named.filter(r => /^item \d+$/.test(r.name || ""));
  const goods = pos.reduce((a, r) => a + (r.value || 0), 0);
  const cds = pf.cooldowns || [];
  const profs = pf.professions || {};
  const farm = plan.farm || {};
  const st = farm.storage || {};
  paint(
    h("h1", { class: "hero" }, named.length ? ["You hold ", money(goods), " of goods to sell"] : "Nothing synced yet"),
    h("p", { class: "lede" }, named.length ? ["Plus ", money(p.gold), " in gold across your characters. Values are what the AH would pay today, after the 5% cut."] :
      "Install the Goblin Ledger addon and the Mac sync (docs/SETUP.md). After your next logout or /reload, every character's bags, bank, mail and listings appear here."),
    pos.length ? table([
      { key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) }, { key: "qty", label: "Qty", num: true },
      { key: "where", label: "Where", fmt: r => Object.entries(r.where || {}).map(([k, n]) => `${k.replace(":", " ")} ${n}`).join(", ") },
      { key: "price", label: "Lowest", num: true, fmt: r => money(r.price ?? r.mkt) }, { key: "value", label: "Value", num: true, fmt: r => money(r.value) },
      { key: "basis_unit", label: "You paid (avg)", num: true, fmt: r => r.basis_unit ? money(r.basis_unit) : "-" },
      { key: "unrealized", label: "Gain", num: true, fmt: r => r.unrealized === null || r.unrealized === undefined ? "-" : signedMoney(r.unrealized) }], pos, { sort: "value", cards: true }) : null,
    supplies.length ? h("details", { class: "quiet" }, h("summary", null, `Your supplies and tools (${supplies.length}): not counted as goods`),
      h("p", { class: "small muted" }, supplies.map((r, i) => [i ? ", " : "", itemLink(r.item, r.name), ` ×${r.qty}`]), ".")) : null,
    unnamed.length ? h("p", { class: "small muted" }, `${unnamed.length} item${unnamed.length > 1 ? "s" : ""} without a name yet (Forever's new items): hover them in game once and the addon names them.`) : null,
    sellingBlock(plan.selling),
    ...section("Bags & bank", h("p", { class: "small muted" }, "The cheapest ways to more space, in order:"),
      h("ol", { class: "facts" }, (st.steps || []).map(x => h("li", null, x))),
      st.source ? h("p", { class: "small muted" }, st.source, ".") : null),
    ...section("Cooldowns", cds.length ? table([{ key: "char", label: "Character" }, { key: "recipe", label: "Recipe" },
      { key: "ready_at", label: "Ready", fmt: r => r.ready ? h("b", { class: "ok" }, "now") : new Date(r.ready_at).toLocaleString(undefined, { weekday: "short", hour: "numeric" }) }], cds, { sort: "ready_at", dir: 1 }) :
      h("p", { class: "empty" }, "Open a profession window in game once and cooldowns show up here.")),
    ...section("Professions", Object.keys(profs).length ? [table([{ key: "char", label: "Character" }, { key: "list", label: "Skills" }],
      Object.entries(profs).map(([c, l]) => ({ char: c, list: l.map(x => `${x.name} ${x.rank}/${x.max}`).join(", ") })), { cards: true }),
      (farm.training || []).map(t => h("p", { class: "banner" }, t.text))] : h("p", { class: "empty" }, "Synced with the first addon upload.")));
}

function levelingBlock(lp) {
  if (!lp || !lp.goal || !lp.steps) return null;
  const g = lp.goal, now = (g.scenarios || [])[0] || {};
  const who = lp.char_name ? `${lp.char_name}${lp.char_level ? ` (level ${lp.char_level})` : ""}` : (lp.character_label || "your alt");
  const other = lp.other ? `; ${lp.other.char} has it at ${lp.other.skill}, and this road is priced for ${lp.char_name || "the main"}` : "";
  const where = lp.skill_known ? `${lp.profession} ${lp.skill} on ${who}`
    : lp.learned === false ? `skill 1 (${who} hasn't learned ${lp.profession} yet${other})`
      : `skill 1 (${who}'s ${lp.profession} isn't synced yet)`;
  const left = lp.steps.filter(x => !x.done);
  const blocked = lp.blocked || [];
  const name = lp.char_name || "your alt";
  return [
    h("h2", null, `Road to ${g.recipe}`),
    blocked.length ? h("p", { class: "banner" }, `Blocked until ${name} levels up: `, blocked.map((b, i) => [i ? "; " : "", `past ${b.at} needs ${b.rank} ${lp.profession} at level ${b.level}`]),
      lp.char_level ? ` (${name} is ${lp.char_level}).` : ".", " Until then, level it only with cloth you loot; don't buy materials for steps you can't reach yet.") : null,
    h("p", { class: "lede" }, lp.cost_left > 0
      ? [`From ${where} to ${lp.profession} ${g.skill}: about `, money(lp.cost_left), ` of materials at today's prices`,
        lp.back_left > 0 ? [", about ", money(lp.back_left), " back from selling the pieces to a merchant (net ", money(lp.net_left), ")"] : null,
        `, less whatever cloth ${name} loots on the way.`]
      : `${who} has the skill for ${g.recipe}.`),
    now.price ? h("p", null, `${g.product} sells for `, money(now.price), ` today and nets about `, money(now.net),
      ` a craft after ${moneyText(g.reagent_cost)} of reagents and the 5% cut, one craft every ${(g.cooldown_hours / 24).toFixed(1)} days`,
      blocked.length ? ". Prices this early tend to fall as more tailors reach it." : [" (about ", money(now.per_week), " a week)."]) : null,
    (g.scenarios || []).length ? table([
      { key: "price", label: `If ${g.product} sells for`, num: true, nosort: true, fmt: r => money(r.price) },
      { key: "net", label: "Net a craft", num: true, nosort: true, fmt: r => money(r.net) },
      { key: "crafts", label: "Crafts to repay", num: true, nosort: true, fmt: r => r.crafts ?? "never" },
      { key: "days", label: "Days", num: true, nosort: true, fmt: r => r.days ?? "-" }], g.scenarios) : null,
    lp.missing_prices && lp.missing_prices.length ? h("p", { class: "small muted" }, `No price yet for ${lp.missing_prices.join(", ")}; the total leaves them out.`) : null,
    left.length ? h("details", { class: "table" }, h("summary", null, `The ${left.length} steps left`), table([
      { key: "from", label: "Skill", nosort: true, fmt: r => `${r.from}-${r.to}` },
      { key: "recipe", label: "Craft", nosort: true },
      { key: "crafts", label: "Times", num: true, nosort: true },
      { key: "cost", label: "Cost", num: true, nosort: true, fmt: r => r.bolt ? h("span", { class: "small muted" }, "in later steps") : money(r.cost) },
      ...(window.innerWidth < 640 ? [] : [{ key: "cum", label: "Running total", num: true, nosort: true, fmt: r => money(r.cum) }])], left)) : null,
    (lp.shopping || []).length ? h("details", { class: "table" }, h("summary", null, "Shopping list"), table([
      { key: "name", label: "Material", fmt: r => r.item ? itemLink(r.item, r.name) : r.name },
      { key: "qty", label: "Qty", num: true },
      { key: "price", label: "Each", num: true, fmt: r => r.price == null ? "-" : h("span", null, money(r.price), r.src === "vendor" ? h("span", { class: "small muted" }, " vendor") : null) },
      { key: "cost", label: "Cost", num: true, fmt: r => money(r.cost) }], lp.shopping, { sort: "cost" })) : null,
    (lp.facts || []).length ? h("ul", { class: "facts small" }, lp.facts.map(f => h("li", null, f))) : null,
    lp.url ? h("p", { class: "small muted" }, "Route: ", h("a", { href: lp.url }, lp.source || "source"), ". Craft counts are averages.") : null,
  ];
}

// Reagent watch: crafted items whose reagents just got dearer (they may catch up), and his own mats whose products
// jumped. Hints until the lead-lag study (costpush.py) proves the effect on hourly data.
function reagentWatch(r) {
  if (!r || (!(r.watch || []).length && !(r.your_mats || []).length)) return null;
  const s = r.study || {};
  const head = s.verdict === "proven" ? "Proven: items whose reagents got dearer tend to catch up within 7 days."
    : s.verdict === "promising" ? "Promising, not proven yet: a hint list." : "Not proven yet: a hint list, not a forecast.";
  return [
    ...section("Reagent watch", [h("p", { class: "small" }, head),
      h("p", { class: "small muted" }, `Measured on ${s.days || 0} days of ${(s.sources || []).join(" and ") || "prices"}, ${s.products || 0} crafted items. When crafting loses money, crafters stop and the item tends to follow its reagents up; this list waits for the evidence before it promises a gain.`),
      h("ul", { class: "list compact" }, (r.watch || []).slice(0, 8).map(w => h("li", null, h("span"),
        h("span", { class: "what" }, itemLink(w.item, w.name)),
        h("span", { class: "price" }, w.expected != null ? `+${Math.round(w.expected * 100)}% expected` : ""),
        h("div", { class: "why" }, w.why))))]),
    (r.your_mats || []).length ? section("Your mats to list a little higher", h("ul", { class: "list compact" },
      r.your_mats.map(m => h("li", null, h("span"), h("span", { class: "what" }, itemLink(m.item, m.name)), h("span"),
        h("div", { class: "why" }, m.why))))) : null];
}

async function viewCrafting(paint) {
  const c = await load("crafting");
  const plan = await load("plan").catch(() => ({}));
  const rg = await load("reagents").catch(() => null);
  const sum = await load("summary").catch(() => ({}));
  setFresh(plan.data_as_of || sum.data_as_of, sum.data_source);
  const estimated = sum.data_source === "auctionator";
  const m = c.margins || [];
  const farm = plan.farm || {};
  const mine = Object.entries(farm.crafts || {}).filter(([, rows]) => rows.length);
  const learn = Object.entries(farm.to_learn || {}).filter(([, rows]) => rows.length);
  const unsynced = farm.unsynced || [];
  const classic = m.some(r => r.source === "wow-classic-items");
  const recipeCols = [
      { key: "recipe", label: "Recipe", fmt: r => itemLink(r.product, r.recipe) },
      { key: "cost", label: "Mats", num: true, fmt: r => money(r.cost) }, { key: "sell", label: "Sells for", num: true, fmt: r => money(r.sell) },
      { key: "profit", label: "Profit", num: true, fmt: r => h("span", null, money(r.profit), r.makes > 1 ? h("span", { class: "small muted" }, ` (makes ${r.makes})`) : null) }];
  paint(
    h("h1", { class: "hero" }, m.length ? "What's worth crafting" : "Recipes load with the first full run"),
    (plan.leveling || []).map(levelingBlock),
    classic ? h("p", { class: "small muted" }, "Recipes come from the Classic database until the Blizzard API lists Forever's own; Forever changed some, so check a recipe in game before a big batch.") : null,
    ...section("Your professions", mine.length ? mine.map(([prof, rows]) => h("div", { class: "farm" }, h("h3", null, prof), table(recipeCols, rows, { sort: "profit", cards: true })))
      : h("p", { class: "empty" }, "No recipe you know makes a profit today.")),
    unsynced.length ? h("p", { class: "banner" }, `${unsynced.join(" and ")} ${unsynced.length > 1 ? "aren't" : "isn't"} synced: open ${unsynced.length > 1 ? "each" : "its"} profession window once in game so the ledger knows your recipes.`) : null,
    learn.length ? section("Recipes to learn", h("p", { class: "small muted" }, "Profitable today, at or under your skill, and not in your recipe book yet."),
      learn.map(([prof, rows]) => h("div", { class: "farm" }, h("h3", null, prof), h("ul", { class: "list compact" }, rows.map(r => h("li", null, h("span"),
        h("span", { class: "what" }, itemLink(r.product, r.recipe)), h("span", { class: "price" }, money(r.profit)),
        h("div", { class: "why" }, `${prof}${r.skill ? ` ${r.skill}` : ""}${r.recipe_source && r.recipe_source !== "blizzard" ? `, recipe data: ${r.recipe_source}` : ""}.`))))))) : null,
    reagentWatch(rg),
    (farm.cook_or_sell || []).length ? section("Craft it or sell it raw", h("p", { class: "lede" }, "Things you gather that are worth more after one of your crafts (other reagents bought at today's prices)."), table([
      { key: "name", label: "You have", fmt: r => itemLink(r.item, r.name) }, { key: "product_name", label: "Make", fmt: r => itemLink(r.product, r.product_name) },
      { key: "raw_each", label: "Raw", num: true, fmt: r => money(r.raw_each) }, { key: "crafted_each", label: "Crafted", num: true, fmt: r => money(r.crafted_each) },
      { key: "profession", label: "Needs", fmt: r => `${r.profession}${r.skill ? ` ${r.skill}` : ""}` }], farm.cook_or_sell, { sort: "crafted_each", cards: true })) : null,
    h("h2", null, "Every recipe"),
    h("p", { class: "lede" }, "Cost buys every reagent at today's market (or crafts it when that's cheaper). Profit is after the 5% cut; the daily figure caps volume at what actually sells and at one craft per cooldown."),
    estimated ? h("p", { class: "small muted" }, "Sales a day are estimated from listings (about 30% of what's listed) until hourly Blizzard data arrives, so read Profit/day as an upper bound, especially for expensive items.") : null,
    m.length ? table([
      { key: "recipe", label: "Recipe", fmt: r => itemLink(r.product, r.recipe) }, { key: "profession", label: "Profession" },
      { key: "cost", label: "Mats", num: true, fmt: r => money(r.cost) }, { key: "sell", label: "Sells for", num: true, fmt: r => money(r.sell) },
      { key: "profit", label: "Profit", num: true, fmt: r => money(r.profit) }, { key: "margin", label: "Margin", num: true, fmt: r => pctEl(r.margin) },
      { key: "sold_day", label: "Sells/day", num: true }, { key: "profit_day_cap", label: "Profit/day", num: true, fmt: r => money(r.profit_day_cap) }], m, { sort: "profit_day_cap" }) : null,
    ...section("Cooldown crafts", (c.cooldowns || []).length ? [table([{ key: "recipe", label: "Recipe" }, { key: "profession", label: "Profession" },
      { key: "cooldown_h", label: "Every", num: true, fmt: r => r.cooldown_h >= 24 ? `${(r.cooldown_h / 24).toFixed(1)} days` : `${r.cooldown_h} h` },
      { key: "value_per_use", label: "Per craft", num: true, fmt: r => money(r.value_per_use) },
      { key: "value_per_day", label: "Per day", num: true, fmt: r => money(r.value_per_day) }], c.cooldowns, { sort: "value_per_day", cards: true }),
      h("p", { class: "small muted" }, "Forever's cooldowns run about an hour shorter than Classic's (Mooncloth 95 h, Arcanite 47 h, Salt Shaker 71 h, essence transmutes 23 h).")]
      : h("p", { class: "empty" }, "No cooldown recipes priced yet.")));
}

// a research patch as a plain sentence (rule 5: he decides, so he must be able to read what he's deciding)
function patchText(p) {
  if (!p) return "";
  if (p.summary) return p.summary;
  const pretty = s => String(s || "").replace(/_/g, " ");
  const val = v => v === null || v === undefined ? "nothing" : typeof v === "object" ? Object.entries(v).map(([k, x]) => `${pretty(k)} ${typeof x === "number" ? Math.round(x * 1000) / 1000 : x}`).join(", ") : String(v);
  switch (p.op) {
    case "set": {
      const path = String(p.path || "").split(".");
      const where = path.slice(-3).map(pretty).join(" → ");
      return `${where}: ${p.old !== undefined ? `${val(p.old)} → ` : ""}${val(p.value)}`;
    }
    case "universe_tag": return `tag ${p.name} as ${(p.add || []).map(pretty).join(", ")}`;
    case "universe_add": return `start tracking ${String(p.line || "").split("|")[0].trim()}`;
    case "universe_remove": return `stop tracking ${p.name}`;
    case "calendar_set": return `${pretty(p.id)}: ${pretty(p.field)} → ${val(p.value)}`;
    case "calendar_add": return `add the event ${(p.event || {}).name || (p.event || {}).id}`;
    case "lab_promote": return `hire ${(p.gladiator || {}).name || "a Gladiator"}`;
    case "lab_release": return `release Gladiator #${p.id}`;
    case "scout_add": return `scout wager on ${(p.wager || {}).item}: buy under ${(p.wager || {}).buy_below_gold}g, sell at ${(p.wager || {}).target_gold}g by ${(p.wager || {}).by}`;
    case "scout_set": return `scout wager ${p.id}: ${pretty(p.field)} → ${val(p.value)}`;
    case "note": return "a link to read, no change";
    default: return pretty(p.op);
  }
}
function updateLabel(name) {
  const m = /^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})/.exec(name || "");
  return m ? `update of ${dayLabel(`${m[1]}-${m[2]}-${m[3]}`)}` : name || "";
}
async function viewResearch(paint) {
  const r = await load("research");
  const latest = r.latest;
  const findings = (latest && latest.findings) || [];
  const pending = findings.filter(f => f.status === "pending").length;
  paint(
    h("h1", { class: "hero" }, latest ? (pending ? `${pending} finding${pending > 1 ? "s" : ""} waiting for your call` : "Assumptions are up to date") : "No research update yet"),
    h("p", { class: "lede" }, "A research update compares our assumptions with what the market actually did: run-ups ahead of or behind plan, items trading heavily that we don't track, forecast bias, our own bets' hit rate. You decide which findings change the plan; the rest are logged as ignored."),
    h("div", { class: "actions" },
      h("p", { class: "callout" }, "Decide in Discord: type ", h("code", null, "report"), " to Nixxle."),
      h("a", { class: "btn", href: `${GH}/issues?q=is%3Aissue+is%3Aopen+label%3Aresearch-update` }, "Or tick them on GitHub")),
    h("p", { class: "small muted" }, "In Discord, Nixxle lists each finding with its number: ", h("code", null, "accept 01"), " or ", h("code", null, "ignore 02"), ". A Claude session can also run an update with web research."),
    ...section(latest ? `Latest: ${updateLabel(r.latest_name)}` : "Latest", findings.length ? findingsByWeight(findings).map(f => h("div", { class: "finding" },
      h("div", null, h("span", { class: `st ${f.status}` }, f.status), h("span", { class: "muted small" }, `#${findingNo(f.id)} `), h("b", null, f.title)),
      h("p", { class: "small" }, f.summary),
      h("div", { class: "small muted" }, `${f.impact} impact, ${Math.round(f.confidence * 100)}% confidence`),
      (f.patch || []).length ? h("ul", { class: "changes small" }, f.patch.slice(0, 6).map(p => h("li", null, patchText(p))),
        f.patch.length > 6 ? h("li", { class: "muted" }, `…and ${f.patch.length - 6} more like these`) : null) : null))
      : h("p", { class: "empty" }, latest ? "The last update had no findings." : "The first weekly update runs on Sunday.")),
    ...section("How good are the forecasts?", forecastCard(r.forecasts)),
    ...section("Decision log", (r.decisions || []).length ? table([{ key: "decided_at", label: "When", fmt: x => dayLabel(x.decided_at) },
      { key: "status", label: "Decision" }, { key: "title", label: "Finding" }, { key: "decided_by", label: "By" }], r.decisions.slice().reverse(), { sort: "decided_at", cards: true }) :
      h("p", { class: "empty" }, "No decisions yet.")));
}

// the number Nixxle uses ("accept 04"); waiting findings first, the weightiest on top
function findingNo(id) { const m = String(id || "").match(/-(\w+)$/); return m ? m[1] : "?"; }
function findingsByWeight(fs) {
  const w = { high: 0, medium: 1, low: 2, review: 3 };
  return fs.slice().sort((a, b) => (a.status !== "pending") - (b.status !== "pending")
    || (w[a.impact] ?? 4) - (w[b.impact] ?? 4) || (b.confidence || 0) - (a.confidence || 0));
}

function forecastCard(fc) {
  // every forecast is scored when its date passes, against the naive forecast "the price stays put"
  const rows = (fc && fc.rows) || [];
  if (!rows.length) return h("p", { class: "empty" }, "Scoring starts as forecasts reach their dates: the +1 day ones first.");
  const words = { "beats standing still": "The forecasts beat assuming the price stays put.", "worse than standing still": "The forecasts do worse than assuming the price stays put: treat them as a guess.",
    "mixed": "Better than standing still at some horizons, worse at others.", "too early": "Too few scored forecasts to judge yet (30 per horizon)." };
  return [h("p", { class: "small" }, words[fc.verdict] || ""),
    table([{ key: "label", label: "Ahead" }, { key: "n", label: "Scored", num: true },
           { key: "miss", label: "Typical miss", num: true, fmt: x => `${(x.miss * 100).toFixed(1)}%` },
           { key: "miss_paired", label: "Miss, same rows", num: true, fmt: x => x.miss_paired === undefined ? "-" : `${(x.miss_paired * 100).toFixed(1)}%` },
           { key: "naive_miss", label: "If it stayed put", num: true, fmt: x => x.naive_miss === undefined ? "-" : `${(x.naive_miss * 100).toFixed(1)}%` },
           { key: "bias", label: "Bias", num: true, fmt: x => pctEl(x.bias) },
           { key: "covered", label: "Inside the range", num: true, fmt: x => x.covered === null ? "-" : `${Math.round(x.covered * 100)}%` }], rows),
    h("p", { class: "small muted" }, "Typical miss: the median gap between the forecast and the price that came, over every scored forecast. Miss, same rows: the same, only on the forecasts that also have a stayed-put price, so it compares fairly with the next column. Inside the range should be about 80% (the 10%-90% band); much less means the forecasts are overconfident."),
    edgeCard(fc.edge, "Does the forecast beat the simple baselines?"),
    edgeCard(fc.edge_shadow, `${(fc.edge_shadow || {}).model || "shadow"} (shadow) against the same baselines`),
    tagCard(fc.by_tag),
    shadowCard(fc.shadow)];
}

function edgeCard(card, title) {
  // forecast_scorecard.py: per kind of good and horizon, the forecast's interval score against "no change" and a
  // weekday baseline, with a day-blocked 90% range; where it is not ADDS, he sees the baseline (forecast.scorecard_fallback)
  if (!card) return null;
  const rows = (card.all || []).concat(card.cells || []).filter(r => r.n);
  if (!rows.length) return h("p", { class: "small muted" }, `${title}: no scored forecasts yet.`);
  const pct = v => v === undefined || v === null ? "-" : `${(v * 100).toFixed(1)}%`;
  const rng = r => r.lo === null || r.lo === undefined ? "-" : `${(r.diff * 100).toFixed(1)} (${(r.lo * 100).toFixed(1)} to ${(r.hi * 100).toFixed(1)})`;
  return h("details", { class: "table", open: true }, h("summary", null, title),
    h("p", { class: "small" }, card.line || ""),
    table([{ key: "group", label: "Kind" }, { key: "h", label: "Ahead", fmt: r => `+${r.h}d` },
           { key: "n", label: "Scored", num: true }, { key: "days", label: "Days", num: true },
           { key: "mdae_fc", label: "Miss", num: true, fmt: r => pct(r.mdae_fc === undefined ? null : Math.expm1(r.mdae_fc)) },
           { key: "mdae_nc", label: "If it stayed put", num: true, fmt: r => pct(r.mdae_nc === undefined ? null : Math.expm1(r.mdae_nc)) },
           { key: "ratio", label: "Score vs baseline", num: true, fmt: r => r.ratio === undefined ? "-" : r.ratio.toFixed(2) },
           { key: "diff", label: "Gap (range)", num: true, fmt: rng },
           { key: "verdict", label: "Verdict" },
           { key: "point", label: "Median alone", fmt: r => (r.point || {}).verdict || "-" }], rows),
    h("p", { class: "small muted" }, "Score: the forecast's interval score (its median and 10-90 range in one number) over the better of two baselines: the price stays put, or stays put moved by the weekday pattern. Under 1 is better. Gap: the difference per forecast day (x100, log), with its 90% range counted in blocks of days, since neighbouring days share the market's move. ADDS: the range is under zero. NO EDGE or HARMS: those goods and horizons show the baseline and no call acts on the forecast's move; the forecast itself is still scored, so it can earn its way back."));
}

function tagCard(bt) {
  // per kind of good (forecast.scorecard_by_tag): the tags carry the assumptions, so a tag whose forecasts lose to
  // standing still, with its range under zero, is an assumption costing accuracy
  const rows = (bt && bt.rows) || [];
  if (!rows.length) return null;
  const sure = rows.filter(r => r.verdict !== "unclear");
  const pct = v => v === undefined || v === null ? "-" : `${(v * 100).toFixed(1)}%`;
  const hurts = rows.filter(r => r.verdict === "hurts");
  const lead = hurts.length ? `Worse than standing still, past doubt: ${hurts.map(r => `${r.tag} (${r.label})`).join(", ")}.`
    : `No kind of good is forecast worse than standing still past doubt (${rows.length} tag and horizon pairs scored).`;
  return h("details", { class: "table" }, h("summary", null, "By kind of good"),
    h("p", { class: "small" }, lead),
    sure.length ? table([{ key: "tag", label: "Tag" }, { key: "label", label: "Ahead" }, { key: "n", label: "Scored", num: true },
           { key: "days", label: "Days", num: true },
           { key: "miss", label: "Miss", num: true, fmt: x => pct(x.miss) },
           { key: "naive_miss", label: "If it stayed put", num: true, fmt: x => pct(x.naive_miss) },
           { key: "gain", label: "Gain", num: true, fmt: x => `${(x.gain * 100).toFixed(1)} (${x.gain_range ? x.gain_range.map(v => (v * 100).toFixed(1)).join(" to ") : "-"})` },
           { key: "verdict", label: "Verdict" }], sure) : null,
    h("p", { class: "small muted" }, "Gain: how much closer the forecast came than \"the price stays put\", in log points x100, with its 90% range over goods and forecast days. Only tags whose range clears zero are listed; the rest are too close to call."));
}

function shadowCard(sh) {
  // forecast.shadow: v2 runs beside the live model, logged and scored only; compared on the same item, horizon and day
  const rows = (sh && sh.rows) || [];
  if (!sh) return null;
  if (!rows.length) return h("p", { class: "small muted" }, `${sh.model || "v2"} (shadow): no paired scores yet.`);
  const pct = v => v === undefined || v === null ? "-" : `${(v * 100).toFixed(1)}%`;
  return [h("h3", {}, `${sh.model || "v2"} (shadow)`),
    table([{ key: "label", label: "Ahead" }, { key: "n", label: "Pairs", num: true },
           { key: "miss", label: "Live miss", num: true, fmt: x => pct(x.miss) },
           { key: "shadow_miss", label: "Shadow miss", num: true, fmt: x => pct(x.shadow_miss) },
           { key: "covered", label: "Live in range", num: true, fmt: x => pct(x.covered) },
           { key: "shadow_covered", label: "Shadow in range", num: true, fmt: x => pct(x.shadow_covered) },
           { key: "shadow_skill", label: "Shadow skill", num: true, fmt: x => x.shadow_skill === undefined ? "-" : x.shadow_skill.toFixed(3) }], rows),
    h("p", { class: "small muted" }, "The v2 model runs beside the live one and is only scored, on the same item, horizon and day. Shadow skill above 0 means v2 missed by less. Switching is the owner's call: forecast.model in config/settings.yaml.")];
}

async function viewCalendar(paint) {
  const c = await load("calendar");
  const now = Date.now();
  const evs = (c.events || []).filter(e => !e.recurring || e.type !== "weekly_reset");
  const up = evs.filter(e => new Date(e.end || e.start).getTime() >= now);
  const past = evs.filter(e => new Date(e.end || e.start).getTime() < now).slice(-6);
  const types = c.priors && c.priors.event_types ? Object.entries(c.priors.event_types) : [];
  const priorRows = types.flatMap(([t, spec]) => Object.entries(spec.tags || {}).map(([tag, p]) => ({ type: t, tag, ...p })));
  paint(
    h("h1", { class: "hero" }, "What moves prices next"),
    h("p", { class: "lede" }, "Dated events feed the forecasts. Confidence says how sure we are of the date; the assumptions table says how each kind of item is expected to react. Research updates revise both."),
    h("ul", { class: "events" }, up.map(e => h("li", null, h("div", null, h("b", null, e.name), h("span", { class: `conf ${e.confidence}` }, e.confidence)),
      h("div", { class: "when" }, e.end ? `${dayLabel(e.start)} to ${dayLabel(e.end)}` : dayLabel(e.start), e.window_days ? `, ±${e.window_days} days` : ""),
      e.notes ? h("p", { class: "small muted" }, e.notes) : null))),
    ...section("Assumed reactions", h("p", { class: "small muted" }, "Peak move vs the no-event baseline, when demand starts building, and how much of the bump sticks."),
      table([{ key: "type", label: "Event", fmt: r => r.type.replace(/_/g, " ") }, { key: "tag", label: "Items tagged", fmt: r => r.tag.replace(/_/g, " ") },
        { key: "runup", label: "Peak move", num: true, fmt: r => pctEl(Math.expm1(r.runup)) }, { key: "lead_days", label: "Starts", num: true, fmt: r => `${r.lead_days}d before` },
        { key: "persist", label: "Sticks", num: true, fmt: r => `${Math.round(r.persist * 100)}%` }, { key: "confidence", label: "Confidence", num: true, fmt: r => `${Math.round(r.confidence * 100)}%` }],
        priorRows, { sort: "runup" })),
    past.length ? section("Recent", h("ul", { class: "events" }, past.map(e => h("li", null, h("b", null, e.name), h("div", { class: "when" }, dayLabel(e.start)))))) : null);
}

async function viewStatus(paint) {
  const sm = await load("summary");
  setFresh(sm.data_as_of, sm.data_source);
  const hs = sm.health || {};
  const steps = Object.entries(hs.steps || {});
  const houses = (hs.collect && hs.collect.houses) || [];
  const hrs = sm.data_as_of ? (Date.now() - new Date(sm.data_as_of).getTime()) / 3.6e6 : null;
  const errs = hs.errors || [];
  const fresh = hrs === null ? "No prices yet." : `Prices are ${ago(sm.data_as_of).replace(" ago", "")} old.`;
  paint(
    h("h1", { class: "hero" }, errs.length ? "The last run had problems" : fresh),
    h("p", { class: "lede" }, errs.length ? `${fresh} ` : "", "They update every hour around the clock: the watch on GitHub starts the collector, and so does your Mac or PC while it is awake. ",
      `Last run ${ago(sm.generated)}.`, sm.data_source === "auctionator" ? " Prices come from your Auctionator scans until the Blizzard API runs." : ""),
    errs.length ? section("Errors", errs.map(e => h("p", { class: "small bad" }, e))) : null,
    (hs.warnings || []).length ? section("Warnings (the run went on without these)", hs.warnings.map(e => h("p", { class: "small muted" }, e))) : null,
    setupList(sm.setup),
    ...section("Auction houses", houses.length ? table([{ key: "name", label: "House", fmt: x => x.name || x.house }, { key: "status", label: "Status" },
      { key: "auctions", label: "Listings", num: true, fmt: x => x.auctions ? x.auctions.toLocaleString() : "-" }, { key: "items", label: "Items", num: true },
      { key: "ts", label: "Snapshot", fmt: x => x.ts ? ago(x.ts) : "-" }], houses, { cards: true }) : h("p", { class: "empty" }, typeof hs.collect === "string" ? hs.collect : "This run only analyzed (no new snapshot was due).")),
    h("details", { class: "table" }, h("summary", null, `Pipeline details (${steps.filter(([, v]) => v.ok).length} of ${steps.length} steps ok)`),
      h("ul", { class: "steps" }, steps.map(([k, v]) => h("li", null, h("span", null, k.replace(/_/g, " ")), h("span", { class: v.ok ? "ok" : "bad" }, v.ok ? `ok, ${v.seconds}s` : "failed"))))),
    (sm.unresolved_names || []).length ? section("Names not found in Forever", h("p", { class: "small muted" }, sm.unresolved_names.join(", "))) : null,
    h("div", { class: "actions" }, h("a", { class: "btn", href: `${GH}/actions` }, "Workflow runs"), h("a", { class: "btn", href: `${GH}/tree/data` }, "Data branch"), h("a", { class: "btn", href: `${GH}/releases` }, "Archives")),
    h("p", { class: "small muted", id: "swnote" }, swOn()
      ? "This phone keeps the last copy of every page you open, to read on a walk with no signal. To stop that, open the dashboard with ?sw=off at the end of its address."
      : "Offline copies are off on this phone. Open the dashboard with ?sw=on at the end of its address to turn them back on."));
}

// ------------------------------------------------------------------ the Gurubashi Arena
/* histChart({ edges, series:[{name,color,counts}], marker:{x,label}, xfmt, label }) grouped bars per bin, each
   series as its share (the two groups differ in size), a 2px gap between bars, a marker line for the luck line */
function histChart(opt) {
  const wrap = h("div");
  const draw = () => {
    wrap.replaceChildren();
    const W = Math.max(280, wrap.clientWidth || 640), H = opt.height || 180;
    const m = { l: 38, r: 10, t: 18, b: 24 };
    const shares = opt.series.map(se => { const n = se.counts.reduce((a, b) => a + b, 0) || 1; return se.counts.map(c => c / n); });
    const vmax = Math.max(...shares.flat(), 0.01);
    const ticks = niceTicks(0, vmax * 1.1, 3);
    const v1 = ticks[ticks.length - 1];
    const nb = opt.edges.length - 1, slot = (W - m.l - m.r) / nb;
    const ns = opt.series.length, bw = Math.max(2, Math.min(18, (slot - 6) / ns - 2));
    const X = x => m.l + ((x - opt.edges[0]) / (opt.edges[nb] - opt.edges[0])) * (W - m.l - m.r);
    const Y = v => m.t + (1 - v / v1) * (H - m.t - m.b);
    const svg = s("svg", { class: "plot", viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", "aria-label": opt.label });
    ticks.forEach(v => {
      svg.appendChild(s("line", { class: "gridline", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      svg.appendChild(s("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, `${Math.round(v * 100)}%`));
    });
    for (let b = 0; b < nb; b++) {
      const x0 = m.l + b * slot + (slot - (ns * (bw + 2) - 2)) / 2;
      opt.series.forEach((se, k) => {
        const v = shares[k][b], x = x0 + k * (bw + 2), y = Y(v), y0 = Y(0), r = Math.min(4, bw / 2, Math.max(0, y0 - y));
        const d = v > 0 ? `M${x},${y0} L${x},${y + r} Q${x},${y} ${x + r},${y} L${x + bw - r},${y} Q${x + bw},${y} ${x + bw},${y + r} L${x + bw},${y0} Z` : `M${x},${y0}h${bw}`;
        const bar = s("path", { d, fill: se.color, tabindex: 0 });
        const on = ev => {
          const rr = svg.getBoundingClientRect();
          showTip(ev.clientX ?? rr.left + ((x + bw / 2) / W) * rr.width, ev.clientY ?? rr.top + 20,
            `Score ${opt.xfmt(opt.edges[b])} to ${opt.xfmt(opt.edges[b + 1])}`,
            [{ name: se.name, value: `${se.counts[b]} (${Math.round(v * 100)}%)`, color: se.color }]);
        };
        bar.addEventListener("pointermove", on); bar.addEventListener("focus", on);
        bar.addEventListener("pointerleave", hideTip); bar.addEventListener("blur", hideTip);
        svg.appendChild(bar);
      });
    }
    [opt.edges[0], 0, opt.edges[nb]].forEach(x => svg.appendChild(s("text", { x: X(x), y: H - 6, "text-anchor": x === opt.edges[0] ? "start" : x === opt.edges[nb] ? "end" : "middle" }, opt.xfmt(x))));
    svg.appendChild(s("line", { class: "axisline", x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }));
    if (opt.marker && opt.marker.x !== null && opt.marker.x !== undefined) {
      const x = X(Math.max(opt.edges[0], Math.min(opt.edges[nb], opt.marker.x)));
      const g = s("g", { class: "event" });
      g.appendChild(s("line", { x1: x, x2: x, y1: m.t - 6, y2: H - m.b }));
      g.appendChild(s("text", { x: x + 4 > W - 90 ? x - 4 : x + 4, y: m.t - 6, "text-anchor": x + 4 > W - 90 ? "end" : "start" }, opt.marker.label));
      svg.appendChild(g);
    }
    wrap.appendChild(svg);
  };
  requestAnimationFrame(draw);
  let tmr; window.addEventListener("resize", () => { clearTimeout(tmr); tmr = setTimeout(draw, 150); });
  return wrap;
}

function steadiness(x) { return x === null || x === undefined ? "-" : (Math.round(x * 100) / 100).toFixed(2); }
function num(x, d = 2) { return x === null || x === undefined ? "-" : Number(x).toFixed(d); }
const HOUSE_SHORT = { 114: "Horde Normal", 117: "Blackwater Normal", 111: "Alliance Normal", 113: "Horde PvP", 120: "Horde RP", 124: "Horde RP-PvP", 116: "Blackwater PvP" };
const FAMILY_SHORT = { dip: "Bargain Hunter", drop: "Vulture", laggard: "Bottom Feeder", trend: "Windrider", leader: "Frontrunner", breakout: "Gatecrasher",
  scarce: "Prospector", flood: "Tidecaller", demand: "Rumormonger", event: "Quartermaster", weekday: "Timekeeper", forecast: "Darkmoon Seer", floor: "Pawnbroker",
  arb: "Smuggler", pairs: "Haggler", undercost: "Tinker", mats: "Supplier", squeeze: "Stormcaller", rsi: "Soothsayer", reset: "Provisioner", ridge: "Gnomish Engineer" };
const GROUP_SHORT = { all: "anything", herbs: "herbs", leather: "leather", cloth: "cloth", metal: "ore and bars", fish: "fish", elemental: "elementals",
  enchanting: "enchanting mats", raid: "raid consumables", leveling: "leveling mats", consumable: "consumables" };

// the eight numbers of the weekly report, each next to what luck gives
function arenaReport(lab) {
  const sb = lab.scoreboard || {}, f = lab.skill || {}, t = lab.tests || {}, ch = lab.champion_test || {}, pb = lab.pbo || {};
  const sh = t.shares || {}, band = t.band || {};
  const testing = (lab.contenders || []).length, passed = (lab.gladiators || []).length;
  const bestE = Math.max(0, ...(lab.contenders || []).map(c => c.e || 0), ...(lab.gladiators || []).map(c => c.e || 0));
  const rows = [
    { n: 1, what: "Does last season's ranking predict the next week?", now: f.ic === undefined || f.ic === null ? "after season 2" : `rank correlation ${num(f.ic)}${sb.ic !== null && sb.ic !== undefined ? `; all seasons ${num(sb.ic)} (t ${num(sb.ic_t, 1)})` : ""}`,
      luck: f.ic_placebo === undefined || f.ic_placebo === null ? "about 0" : `twins: ${num(f.ic_placebo)}`, bar: "0.03 with t 2, 6 seasons, 4 houses" },
    { n: 2, what: "Do the crowned beat their twins the week after?", now: f.elite_t === undefined || f.elite_t === null ? "after season 2" : `t ${num(f.elite_t, 1)}${sb.elite_t !== null && sb.elite_t !== undefined ? `; all seasons t ${num(sb.elite_t, 1)}` : ""}`,
      luck: f.placebo_t === undefined || f.placebo_t === null ? "about 0" : `twins: t ${num(f.placebo_t, 1)}`, bar: "t 2" },
    { n: 3, what: "Share of challengers with a real edge", now: sh.plus === undefined ? "after season 1" : `${pct(sh.plus)} (and ${pct(sh.minus)} reliably worse than random)`,
      luck: band.p95 === undefined ? "-" : `twins: up to ${pct(band.p95)}`, bar: "above the twins' range" },
    { n: 4, what: "Overfitting: does the best of the past stay good?", now: (pb.days || {}).pbo === undefined ? "after season 1" : `chance it doesn't: ${Math.round(100 * (pb.days || {}).pbo)}% over days, ${pb.markets && pb.markets.pbo !== undefined && pb.markets.pbo !== null ? Math.round(100 * pb.markets.pbo) + "%" : "-"} over markets`,
      luck: "50% means no information", bar: "30% or less" },
    { n: 5, what: "Does the best beat the benchmark after the search?", now: "needs 8 weeks of data", luck: "-", bar: "p under 5%" },
    { n: 6, what: "The champion, after counting every strategy tried", now: ch.dsr_all === undefined ? "after season 1" : `deflated Sharpe ${num(ch.dsr_all)} (of ${Math.round(ch.n_all || 0)} tried); steadiness ${num(ch.t, 1)} is worth ${num(ch.t_haircut, 1)}`,
      luck: ch.min_trl ? `about ${Math.round(ch.min_trl)} days to know` : "-", bar: "0.95" },
    { n: 7, what: "Houses where the ranking predicted the week", now: f.houses_n ? `${f.houses_pos} of ${f.houses_n}` : "after season 2", luck: f.houses_n ? `coin: about ${Math.round(f.houses_n / 2)}` : "-", bar: "most of them" },
    { n: 8, what: "Gladiators (e-values against 19 twins)", now: `${testing} being tested, ${passed} passed${bestE > 1 ? `; best e-value ${num(bestE, 1)}` : ""}`, luck: "luck reaches 10 at most 10% of the time", bar: "e-BH over the season's 5: 50 alone, 10 each if all pass" },
  ];
  return [h("div", { class: "arena-report" }, table([{ key: "n", label: "#", num: true, nosort: true }, { key: "what", label: "Question", nosort: true }, { key: "now", label: "This week", nosort: true },
                 { key: "luck", label: "Luck gives", nosort: true }, { key: "bar", label: "Needed for yes", nosort: true }], rows, { cards: true })),
    h("p", { class: "small muted" }, sb.rule || "")];
}

function eMeter(e) {
  const v = Math.max(0, Math.min(1, Math.log10(Math.max(e || 1, 1)) / 1));
  return h("span", { class: "confbar", role: "meter", "aria-valuemin": 1, "aria-valuemax": 10, "aria-valuenow": e || 1, "aria-label": "e-value toward 10" },
    h("span", { style: `width:${Math.round(v * 100)}%` }));
}

async function viewArena(paint) {
  const lab = await load("lab");
  const sum = await load("summary").catch(() => ({}));
  setFresh(sum.data_as_of, sum.data_source);
  if (!lab || lab.status !== "open") {
    paint(h("h1", { class: "hero" }, "The Gurubashi Arena opens soon"),
      h("p", { class: "lede" }, (lab && lab.why) || "It needs a week of Blizzard's API prices first."),
      h("p", { class: "small muted" }, "The first arena ran on your Auctionator scans; scans measure prices differently from the API, so its results only showed scan noise. It's kept for the record."));
    return;
  }
  const c = lab.counts || {}, luck = lab.luck || {}, beat = lab.beating || {}, sb = lab.scoreboard || {};
  const t = d => new Date(d + "T12:00:00Z");
  const pctFmt = v => `${v > 0 ? "+" : ""}${(v * 100).toFixed(1)}%`;
  const hoards = (lab.hoards || []).filter(x => x.ret !== null && x.ret !== undefined).sort((a, b) => b.ret - a.ret);
  const bestHoard = hoards[0];
  const lives = (lab.leaders || []).map(x => x.ret).filter(x => x !== null && x !== undefined);
  const firstAnswer = lab.start ? dayLabel(new Date(t(lab.start).getTime() + 56 * 86400000).toISOString().slice(0, 10)) : "mid-December";
  const plain = sb.verdict === "yes" ? "Some challengers have real edges; Gladiators can be hired below." :
    sb.verdict === "some" ? "Some signs of skill, not proof. Nothing to act on yet." :
    `Nothing to act on here yet. The first honest answer comes around ${firstAnswer}.`;
  const sofar = [];
  if (beat.of) sofar.push(`${beat.n} of ${beat.of} judged challengers score above the twins' luck line (luck alone: about ${Math.round(beat.expected)})`);
  if (bestHoard) sofar.push(`simply holding ${GROUP_SHORT[bestHoard.group] || bestHoard.group} made ${pctFmt(bestHoard.ret)}${lives.length ? (lives.every(x => x < bestHoard.ret) ? ", more than any of the top challengers' live records" : `, more than ${Math.round(100 * lives.filter(x => x < bestHoard.ret).length / lives.length)}% of the top challengers' live records`) : ""}`);

  // the luck line
  const hist = lab.hist && (lab.hist.challengers || []).length ? histChart({ label: "Challengers' scores against their twins' (luck)", edges: lab.hist.edges, xfmt: steadiness,
    series: [{ name: "Challengers", color: "var(--series-1)", counts: lab.hist.challengers }].concat((lab.hist.murlocs || []).length ? [{ name: "Twins (luck)", color: "var(--ink-2)", counts: lab.hist.murlocs }] : []),
    marker: { x: luck.p95, label: "the luck line" } }) : null;

  // the prediction test over seasons
  const rows = (sb.rows || []).slice().reverse().filter(r => r.ic !== null && r.ic !== undefined);
  const icChart = rows.length >= 2 ? lineChart({ label: "Rank correlation of each season's ranking with the next week, against the twins'", height: 170, daily: true, yfmt: v => v.toFixed(2),
    series: [{ name: "Ranking", color: "var(--series-1)", pts: rows.map(r => [t(r.day), r.ic]) },
             { name: "Twins (luck)", color: "var(--ink-2)", dash: true, pts: rows.filter(r => r.ic_placebo !== null && r.ic_placebo !== undefined).map(r => [t(r.day), r.ic_placebo]) }] }) : null;

  // every auction house
  const houses = Object.entries(lab.houses || {}).map(([k, v]) => ({ house: k, ...v })).sort((a, b) => (a.house === "114" ? -1 : b.house === "114" ? 1 : a.house - b.house));
  const houseTable = houses.length ? table([
    { key: "name", label: "House", fmt: r => [h("b", null, HOUSE_SHORT[r.house] || r.name), h("div", { class: "small muted" }, `${Math.round(r.cut * 100)}% cut, ${r.items} items`)] },
    { key: "traded", label: "Traded", num: true },
    { key: "median", label: "Median vs twins", num: true, fmt: r => num(r.median) },
    { key: "above", label: "Above luck", num: true, fmt: r => r.above === null || r.above === undefined ? "-" : pct(r.above) },
    { key: "hoard", label: "Hoard", num: true, fmt: r => r.hoard === null || r.hoard === undefined ? "-" : pctEl(r.hoard) }], houses) : h("p", { class: "empty" }, "Other houses join once they have a week of API prices.");

  // Gladiators: candidates and their e-values
  const glads = lab.gladiators || [], conts = lab.contenders || [], hired = lab.hired || [];
  const gladBlock = [h("h2", null, "Gladiators"),
    h("p", { class: "small muted" }, `Each season the best new elites become candidates. Each is replayed from its crowning day on every house with 19 Murloc twins; every day it beats most of its twins, a bettor staking against "no edge" grows its stake. Its wealth is an e-value: luck reaches 10 at most one time in ten, however often anyone looks. Passing needs 10 (shared across the season's list), 21 days, 10 trades and most houses won. Then a scout report asks you.`),
    glads.length ? h("ul", { class: "list compact" }, glads.map(g => h("li", null, h("span"), h("span", { class: "what" }, h("b", null, g.name), g.hired ? h("span", { class: "adv rising" }, "hired") : null),
      h("span", { class: "price" }, `e ${num(g.e, 1)}`),
      h("div", { class: "why" }, `${g.desc} Passed ${dayLabel(g.passed)}: ${g.days} days, ${g.trades} trades, beat its twins on ${g.pos_houses} of ${g.houses} houses.${g.finding ? ` Scout report ${g.finding}: hire or pass in Discord or the Quest Log.` : ""}`)))) : null,
    conts.length ? table([{ key: "name", label: "Candidate", fmt: r => [h("b", null, r.name), h("div", { class: "small muted wrap" }, r.desc)] },
      { key: "e", label: "e-value", num: true, fmt: r => [num(r.e, 2), eMeter(r.e)] },
      { key: "days", label: "Days", num: true }, { key: "trades", label: "Trades", num: true },
      { key: "pos_houses", label: "Houses won", num: true, fmt: r => r.houses ? `${r.pos_houses}/${r.houses}` : "-" }], conts, { sort: "e", limit: 10 })
      : (glads.length ? null : h("p", { class: "empty" }, "No candidates yet: the first are picked at the end of the first season.")),
    hired.length ? table([{ key: "name", label: "Hired" }, { key: "hired", label: "Since", fmt: r => dayLabel(r.hired) },
      { key: "ret_since", label: "Return since", num: true, fmt: r => r.ret_since === undefined ? "-" : pctEl(r.ret_since) }, { key: "status", label: "Status" }], hired) : null];

  // the leaderboard (at least 5 trades; clones folded)
  const leaders = table([
    { key: "name", label: "Challenger", fmt: r => [h("b", null, r.name), r.clones ? h("span", { class: "small muted" }, ` +${r.clones} clone${r.clones > 1 ? "s" : ""}`) : null, h("div", { class: "small muted wrap" }, r.desc)] },
    { key: "fit", label: "Score", num: true, fmt: r => [steadiness(r.fit), r.beats ? h("span", { class: "adv rising", title: "Above the twins' luck line" }, "above luck") : null] },
    { key: "pedge", label: "Edge > 0", num: true, fmt: r => r.pedge === null || r.pedge === undefined ? "-" : pct(r.pedge) },
    { key: "consistency", label: "Houses won", num: true, fmt: r => r.consistency === null || r.consistency === undefined ? "-" : pct(r.consistency) },
    { key: "ret", label: "Live return", num: true, fmt: r => pctEl(r.ret) }, { key: "trial_trades", label: "Trades", num: true }], lab.leaders || [], { limit: 10 });

  // the live record: yardsticks
  const cv = lab.curves || {};
  const ptsOf = key => (cv.day || []).map((d, i) => [t(d), (cv[key] || [])[i]]).filter(p => p[1] !== null && p[1] !== undefined);
  const champ = lab.champion;
  const series = [];
  if (champ && champ.day) series.push({ name: `Top by score: ${champ.name}`, color: "var(--series-1)", pts: champ.day.map((d, i) => [t(d), champ.ret[i]]) });
  if (ptsOf("th").length) series.push({ name: "Trade Prince of the Scales", color: "var(--series-2)", pts: ptsOf("th") });
  if (ptsOf("hoard").length) series.push({ name: "Hoard of everything", color: "var(--series-3)", pts: ptsOf("hoard") });
  if (ptsOf("m50").length) series.push({ name: "Median murloc", color: "var(--ink-2)", pts: ptsOf("m50"), dash: true });
  const bandPts = (cv.day || []).map((d, i) => [t(d), (cv.m05 || [])[i], (cv.m95 || [])[i]]).filter(p => p[1] !== null && p[1] !== undefined);
  const band = { name: "Murlocs, 5-95%", color: "var(--ink-2)", pts: bandPts };
  const curves = series.length ? lineChart({ label: "Live returns on Horde Normal: the top challenger, a Trade Prince, the hoard and the murlocs", height: 220, daily: true, yfmt: pctFmt, series, band }) : null;

  // collapsed: families, princes, picks, breeding, seasons, stress, how it works
  const fams = table([
    { key: "name", label: "Family", fmt: r => [h("b", null, r.name), h("div", { class: "small muted" }, r.idea)] },
    { key: "judged", label: "Judged", num: true }, { key: "median", label: "Median score", num: true, fmt: r => steadiness(r.median) },
    { key: "beat", label: "Above luck", num: true, fmt: r => r.beat === null ? "-" : pct(r.beat) },
    { key: "watch", label: "Watch list", num: true }, { key: "consistency", label: "Houses won", num: true, fmt: r => r.consistency === null ? "-" : pct(r.consistency) }], lab.families || []);
  const princes = (lab.princes || []).map(pr => h("div", { class: "farm" }, h("h3", null, pr.name),
    h("p", { class: "small muted" }, `${pr.desc} Return ${pct(pr.ret, 1)} over ${pr.trades} trades.`),
    pr.experts && pr.experts.length ? h("p", { class: "small" }, "Heaviest experts: ", pr.experts.slice(0, 4).map(x => `${x.name} ${pct(x.w)}`).join(", "), ".") : null,
    pr.positions.length ? h("ul", { class: "list compact" }, pr.positions.slice(0, 6).map(x => h("li", null, h("span"), h("span", { class: "what" }, itemLink(x.item, x.name), ` ×${x.units}`),
      h("span", { class: "price" }, money(x.px)), h("div", { class: "why" }, "Selling at ", money(x.target), x.until ? ` by ${dayLabel(x.until)}` : "", ".")))) : h("p", { class: "small muted" }, "Holding nothing right now.")));
  const picks = lab.picks || [];
  const ev = lab.evolution || {}, sur = lab.surrogate || {}, arch = lab.archive || {};
  const ops = Object.entries(ev.how || {}).filter(([k, v]) => v > 0).map(([k, v]) => ({ op: k, n: v, rec: ((ev.ops || {})[k] || [0, 0]) }));
  const OP_WORDS = { mutation: "Mutations of elites", crossover: "Crossovers of two elites", tpe: "Learned from the hall of record (TPE)", eda: "Informed explorers (what elites share)",
    explorer: "Uniform explorers", archive: "Parents from the niche archive", surrogate: "The surrogate model's picks", floor: "Refilling a family" };
  const breeding = [h("p", { class: "small" }, `How this season's ${Object.values(ev.how || {}).reduce((a, b) => a + b, 0)} newcomers were made. A bandit shifts births toward the ways whose children do better at two weeks old (each keeps 10-50%).`),
    ops.length ? table([{ key: "op", label: "How", fmt: r => OP_WORDS[r.op] || r.op }, { key: "n", label: "Born", num: true },
      { key: "rec", label: "Children better than average", num: true, fmt: r => r.rec[0] + r.rec[1] ? `${r.rec[0]} of ${r.rec[0] + r.rec[1]}` : "-" }], ops) : null,
    h("p", { class: "small muted" }, `Mutation strength adapts itself: elites change about ${num(ev.m_elite, 1)} genes per mutation (everyone: ${num(ev.m_all, 1)}). `,
      sur.cv_rank_corr !== undefined && sur.cv_rank_corr !== null ? `The surrogate model, trained on ${sur.n} records, predicts held-out records with a rank correlation of ${num(sur.cv_rank_corr)}${sur.cv_rank_corr < 0.05 ? " (too weak to propose anyone yet)" : ""}.` : "The surrogate model needs more records."),
    (sur.effects || []).length ? h("p", { class: "small muted" }, "Genes that matter most so far: ", sur.effects.slice(0, 5).map(x => `${x.gene.replace(/^[a-z]+:/, "")} ${x.effect > 0 ? "+" : ""}${x.effect.toFixed(3)}`).join(", "), ".") : null,
    arch.cells ? h("p", { class: "small muted" }, `Niche archive: ${arch.cells} of ${arch.possible} kinds of trading (item group × holding time × activity) have a champion; ${arch.alive} of its ${arch.members} members are alive and protected.`) : null];
  const seasons = (lab.seasons || []).slice().reverse();
  const st = lab.stress || {};
  const libsNote = (lab.libs_changed || []).length ? h("p", { class: "small muted" }, `Library versions changed on ${dayLabel(lab.libs_changed[lab.libs_changed.length - 1].day)}: a replay from scratch may not match the record exactly.`) : null;

  paint(
    h("h1", { class: "hero" }, sb.verdict === "no" ? "Not yet." : sb.words || "The Gurubashi Arena"),
    h("p", { class: "lede" }, plain, sofar.length ? ` So far: ${sofar.join("; ")}.` : ""),
    h("p", { class: "small muted" }, `Season ${lab.season}, day ${lab.days}. ${c.challengers} goblin challengers trade ${c.houses > 1 ? `${c.houses} auction houses` : "the auction house"} with imaginary gold. Each has ${c.twins || 3} Murloc twins that order on the same days, with the same sizes and exits, but pick items at random among similar ones: what a challenger earns beyond its twins is the only thing that counts. Next season change: ${dayLabel(lab.next_season)}.`),
    h("h2", null, "Can it see the future yet?"),
    h("p", { class: "banner" }, sb.words || ""),
    arenaReport(lab), icChart, icChart ? legend([{ name: "Ranking", color: "var(--series-1)" }, { name: "Twins (luck)", color: "var(--ink-2)", kind: "dash" }]) : null,
    h("h2", null, "The luck line"),
    h("p", { class: "small muted" }, `Score: how steadily a challenger beat its twins (28-day steadiness of its excess, shrunk toward its family's so a short or lucky record moves little). Twins scored against twins give the luck line: ${steadiness(luck.p95)}. About 5% of challengers would clear it with no skill at all; ${beat.watch ? `${beat.watch} also pass the false-discovery check` : "none pass the false-discovery check"}.`),
    hist, hist ? legend([{ name: "Challengers", color: "var(--series-1)", kind: "bar" }].concat((lab.hist.murlocs || []).length ? [{ name: "Twins (luck)", color: "var(--ink-2)", kind: "bar" }] : [])) : null,
    h("h2", null, "Every auction house"),
    h("p", { class: "small muted" }, "The same challengers, replayed from fresh gold over the latest weeks on every house with data. A strategy that only works on one house is probably fitting its noise."),
    houseTable,
    ...gladBlock,
    h("h2", null, "Leaderboard"),
    h("p", { class: "small muted" }, "By score. Only challengers with at least 5 trades in their trials; identical strategies folded into one row."), leaders,
    h("h2", null, "The live record"),
    h("p", { class: "small muted" }, "Return on the imaginary gold on Horde Normal since the arena opened. The hoard holds the 20 biggest markets; the murlocs buy at random. A market that moves lifts everyone, which is why scores use the twins instead."),
    curves, curves ? legend(series.map(se => ({ name: se.name, color: se.color, kind: se.dash ? "dash" : "" })).concat(bandPts.length ? [{ name: band.name, color: band.color, kind: "band" }] : [])) : null,
    h("details", { class: "table" }, h("summary", null, "What works where (families)"), fams),
    h("details", { class: "table" }, h("summary", null, "The Trade Princes"), h("div", { class: "today" }, princes)),
    picks.length ? h("details", { class: "table" }, h("summary", null, `Today's picks (${picks.length})`),
      h("p", { class: "small muted" }, "What the top 10 challengers and the Trade Princes ordered at the last close. Imaginary gold: these aren't wagers until a Gladiator is hired."),
      table([{ key: "name", label: "Item", fmt: r => itemLink(r.item, r.name) }, { key: "by", label: "Who" },
             { key: "limit", label: "Buy under", num: true, fmt: r => money(r.limit) },
             { key: "tp", label: "Aims for", num: true, fmt: r => r.tp ? `+${Math.round(r.tp * 100)}%` : "-" },
             { key: "hold", label: "Hold", num: true, fmt: r => r.hold ? `${r.hold} d` : "-" }], picks)) : null,
    h("details", { class: "table" }, h("summary", null, "How the arena breeds"), breeding),
    seasons.length ? h("details", { class: "table" }, h("summary", null, "Seasons"), table([{ key: "season", label: "Season", num: true }, { key: "day", label: "Ended", fmt: r => dayLabel(r.day) },
      { key: "judged", label: "Judged", num: true }, { key: "champion", label: "Top score", fmt: r => r.champion ? `${r.champion.name} (${steadiness(r.champion.score)})` : "-" },
      { key: "retired", label: "Retired", num: true }, { key: "born", label: "Born", num: true },
      { key: "forward", label: "Next-week rank correlation", num: true, fmt: r => r.forward && r.forward.ic !== null && r.forward.ic !== undefined ? num(r.forward.ic) : "-" }], seasons)) : null,
    h("details", { class: "table" }, h("summary", null, "The stress lab"),
      h("p", { class: "small" }, `Made-up weeks built from real ones (whole days resampled in blocks, calm and stormy spells, group crashes and listing floods). ${st.tested ? `${st.fragile} of the ${st.tested} tested strategies are flagged fragile (a deep drawdown in a bad path, or gold lost in many).` : "Runs at each season change."} Flags only: made-up markets never pick winners.`)),
    h("details", { class: "table" }, h("summary", null, "How the arena works"),
      h("p", { class: "small" }, "Each challenger is a strategy (a family like Bargain Hunter or Smuggler, plus its settings: what it buys, how much, when it sells). Every market day it trades the real Horde Normal prices with imaginary gold: orders fill on later days at the day's price, every sale pays the cut, a merchant always buys at the vendor price. At each season change every challenger is replayed with fresh gold on every house with data, over the latest three weeks and a past period, next to its Murloc twins; nothing a replay sees is later than that day, and rebuilding the arena from the data each day gives exactly the same result (that's tested)."),
      h("p", { class: "small" }, "The score is its excess over its twins, pooled over houses and periods and shrunk toward its family's. Each week the arena checks itself: did last week's ranking predict this week? Retirement is gentle (at most a third, the long idle first); newcomers come from mutation, crossover, the hall of record of every challenger ever judged, and explorers."),
      libsNote, h("p", { class: "small" }, h("a", { href: `${GH}/blob/main/docs/LAB.md` }, "The full design"), ". Nothing here touches the game or real gold.")));
}

// ------------------------------------------------------------------ shopping lists (plan.shopping, shopping.py)
// Things he needs by a date, priced today, with the day the forecast says is cheapest. Bought to use, never to sell
// again: nothing here is a wager, so there is no stake, no card and no tick box.
const SHOP_GROUP = { core: "Core", extra: "Extras", later: "Later", watch: "Watched" };
const shopGroup = g => SHOP_GROUP[g] || (g ? g[0].toUpperCase() + g.slice(1) : "");
// "Jan 5 to 11" inside one month, "Dec 28 to Jan 3" across two
const shopDays = w => w[0] === w[1] ? dayLabel(w[0])
  : `${dayLabel(w[0])} to ${w[0].slice(0, 7) === w[1].slice(0, 7) ? Number(w[1].slice(8, 10)) : dayLabel(w[1])}`;
const shopPriced = ln => ln.each !== undefined && ln.each !== null;
const shopHas = v => v !== undefined && v !== null;
// a forecast weeks out is not good to the copper: from 1s up it is shown to the silver (plan.json keeps the copper)
const shopAbout = c => shopHas(c) && Math.abs(c) >= 100 ? Math.round(c / 100) * 100 : c;
// today is the cheapest day: the forecast sees no cheaper one before the date (riding may still hold the buy back)
const shopNow = ln => !!ln.best && (ln.call === "buy" || !!ln.cheap_now);
// an amount inside a sentence stays on one line ("1g 12s" never breaks after the gold)
const shopText = t => String(t || "").replace(/(\d[gs]) (?=\d+[sc]\b)/g, "$1 ");
const shopRange = (lo, hi) => shopHas(lo) ? h("span", { class: "small" }, shopText(`${moneyText(shopAbout(lo))} to ${moneyText(shopAbout(hi))}`)) : "-";
function shopSay(ln) {
  return h("span", { class: ln.call === "buy" ? "adv buy" : ln.spike || ln.call === "skip" ? "adv spike" : "adv" }, ln.say);
}
// the list in a few numbers: what it costs today, the cheap days, the cost then, what waiting saves
function shopFacts(l) {
  const k = l.kit || {};
  if (!k.now) return null;
  const fact = (label, ...v) => h("div", null, h("span", { class: "k" }, label), ...v);
  const later = shopHas(k.best) && k.saving > 0;
  return h("div", { class: "statrow shopfacts" },
    fact("Today", money(k.now)),
    later ? fact(k.window[0] === k.window[1] ? "Cheapest day" : "Cheapest days", shopDays(k.window)) : null,
    later ? fact("Then", "about ", money(shopAbout(k.best))) : null,
    later ? fact("Waiting saves", money(shopAbout(k.saving))) : null,
    shopHas(k.best) && !later ? fact("Cheapest day", "today") : null,
    fact("Need by", dayLabel(l.need_by)));
}
// the groups that make the kit, when there are two or more (core and extras): today, and on the kit's day
function shopGroups(l) {
  const inKit = g => (l.lines || []).some(ln => ln.kit && ln.group === g.group && ln.buy && shopPriced(ln));
  const gs = (l.groups || []).filter(g => g.now > 0 && inKit(g));
  if (gs.length < 2) return null;
  return h("p", { class: "small muted shopgroups" }, gs.map((g, i) => [i ? "; " : "", `${shopGroup(g.group)} `, money(g.now), " today",
    shopHas(g.best) && g.best < g.now ? [", about ", money(shopAbout(g.best)), " then"] : null]), ".");
}
function shopScore(l) {
  return l.score && l.score.text ? h("p", { class: "small" }, h("b", null, "Keeping score. "), shopText(l.score.text)) : null;
}
function shopLine(ln) {
  return h("li", null, h("span"),
    h("span", { class: "what" }, shopPriced(ln) ? itemLink(ln.item, ln.name) : ln.name, ln.qty ? ` ×${ln.qty}` : null, shopSay(ln)),
    h("span", { class: "price" }, shopPriced(ln) && ln.call !== "have" ? money(ln.buy ? ln.cost : ln.each) : null),
    h("div", { class: "why" }, shopText(ln.why)));
}
// Today: one compact block for each open list, the lines behind a fold, the full table one tap away
function shoppingBlock(sh) {
  const lists = ((sh || {}).lists || []).filter(l => l.state === "open");
  if (!lists.length) return null;
  return h("div", { class: "shop" }, lists.map(l => {
    const lines = (l.lines || []).filter(ln => ln.call !== "past");
    return [h("h2", null, "Shopping: ", l.name),
      h("p", { class: "batch" }, l.text.headline),
      shopFacts(l), shopGroups(l), shopScore(l),
      h("details", { class: "quiet" }, h("summary", null, `${lines.length} item${lines.length === 1 ? "" : "s"}, a line each`),
        h("ul", { class: "list compact" }, lines.map(shopLine))),
      h("p", { class: "small" }, h("a", { href: "#shopping" }, "The full table"), ". Bought to use: never a wager.")];
  }));
}
function shopList(l) {
  const k = l.kit || {};
  const head = [h("h2", null, l.name), l.note ? h("p", { class: "small muted" }, l.note) : null,
    h("p", { class: "batch" }, l.text.headline)];
  if (l.state !== "open") return head;
  // the columns carry a plain wait or buy; any other line says why under its name (a spike, a thin house, not listed)
  const said = ln => !["wait", "buy"].includes(ln.call) || ln.spike || ln.thin || ln.have || ln.cheap_now;
  const lineCols = [
    { label: "Item", nosort: true, fmt: ln => [shopPriced(ln) ? itemLink(ln.item, ln.name) : ln.name, ln.qty ? ` ×${ln.qty}` : null,
                                                ln.note ? h("span", { class: "shopnote" }, ln.note) : null,
                                                said(ln) ? h("span", { class: "shopnote shopwhy" }, shopText(ln.why)) : null] },
    { label: "Group", nosort: true, fmt: ln => shopGroup(ln.group) },
    { label: "Each now", num: true, nosort: true, fmt: ln => shopPriced(ln) ? money(ln.each) : "-" },
    { label: "Cost now", num: true, nosort: true, fmt: ln => shopPriced(ln) && ln.buy ? money(ln.cost) : "-" },
    { label: "Cheapest day", nosort: true, fmt: ln => shopNow(ln) ? "Today" : ln.best ? dayLabel(ln.best.day) : "-" },
    { label: "Each then", num: true, nosort: true, fmt: ln => ln.best && !shopNow(ln) ? money(shopAbout(ln.best.each)) : "-" },
    { label: "Likely", num: true, nosort: true, fmt: ln => ln.best && !shopNow(ln) ? shopRange(ln.best.lo, ln.best.hi) : "-" },
    { label: "Waiting saves", num: true, nosort: true, fmt: ln => ln.saving > 0 && !shopNow(ln) ? money(shopAbout(ln.saving)) : "-" },
    { label: "Call", nosort: true, fmt: shopSay },
  ];
  // totals: the groups due on the list's date, their sum (the kit, one trip), then what has a date of its own
  const inKit = g => (l.lines || []).some(ln => ln.kit && ln.group === g.group);
  const groups = (l.groups || []).filter(g => g.now > 0);
  const kitGroups = groups.filter(inKit), own = groups.filter(g => !inKit(g));
  const all = `All for ${dayLabel(l.need_by)}`;
  const parts = kitGroups.map(g => ({ part: shopGroup(g.group), ...g }));
  if (k.now && kitGroups.length > 1) parts.push({ part: all, now: k.now, best: k.best, lo: k.lo, hi: k.hi, day: k.best_day });
  own.forEach(g => parts.push({ part: `${shopGroup(g.group)} (its own date)`, ...g }));
  const totals = parts.length ? table([
    { label: "Part", nosort: true, fmt: r => r.part },
    { label: "Today", num: true, nosort: true, fmt: r => money(r.now) },
    { label: "Cheapest day", nosort: true, fmt: r => r.day ? dayLabel(r.day) : "-" },
    { label: "Then", num: true, nosort: true, fmt: r => shopHas(r.best) ? money(shopAbout(r.best)) : "-" },
    { label: "Likely", num: true, nosort: true, fmt: r => shopRange(r.lo, r.hi) }], parts, { cards: true }) : null;
  const weeks = (k.weeks || []).length ? [[null, k.now, null, null], ...k.weeks] : [];
  return [head, l.text.detail ? h("p", null, shopText(l.text.detail)) : null, shopFacts(l), shopScore(l),
    h("div", { class: "shoptable" }, table(lineCols, l.lines || [], { cards: true })),
    totals ? [h("h3", null, "Totals"), h("div", { class: "shoptable" }, totals)] : null,
    weeks.length ? [h("h3", null, "The forecast, week by week"), h("div", { class: "shoptable" }, table([
      { label: "Day", nosort: true, fmt: r => r[0] ? dayLabel(r[0]) : "Today" },
      { label: all, num: true, nosort: true, fmt: r => money(r[0] ? shopAbout(r[1]) : r[1]) },
      { label: "Likely", num: true, nosort: true, fmt: r => shopRange(r[2], r[3]) }], weeks, { cards: true }))] : null];
}
// ------------------------------------------------------------------ consumables (plan.consumables, consumables.py)
// The kits he carries by level (config/consumables.yaml): the same lines Goblin Ledger's auction house panel shows
// for the level it sees. Here every line, with its levels; the leveling character's lines in bold.
function consLevels(ln) {
  if (ln.lo <= 1 && ln.hi >= 60) return "any level";
  if (ln.hi >= 60) return `from ${ln.lo}`;
  if (ln.lo <= 1) return `to ${ln.hi}`;
  return ln.lo === ln.hi ? `at ${ln.lo}` : `${ln.lo} to ${ln.hi}`;
}
const CONS_TIERS = { 1: "Need", 2: "Worth it", 3: "Nice to have", 4: "Probably don't need" };
function consKit(kit, level) {
  const now = ln => level && ln.lo <= level && level <= ln.hi;
  return [h("h3", null, kit.name, kit.per ? h("span", { class: "small muted" }, ` · ${kit.per}`) : null),
    kit.note ? h("p", { class: "small muted" }, kit.note) : null,
    h("div", { class: "shoptable" }, table([
      { label: "Item", nosort: true, fmt: ln => [h(now(ln) ? "b" : "span", null, ln.item ? itemLink(ln.item, ln.name) : ln.name),
                                                ln.note ? h("span", { class: "shopnote" }, ln.note) : null] },
      { label: "Rank", nosort: true, fmt: ln => CONS_TIERS[ln.tier] || "" },
      { label: "Carry", num: true, nosort: true, fmt: ln => ln.qty ? String(ln.qty) + (ln.optional ? " (optional)" : "") : "as needed" },
      { label: "Levels", nosort: true, fmt: consLevels },
      { label: "Now", num: true, nosort: true, fmt: ln => shopHas(ln.now) ? money(ln.now) : "-" },
      { label: "Usually", num: true, nosort: true, fmt: ln => shopHas(ln.usual) ? money(ln.usual) : "-" }], kit.lines || [], { cards: true }))];
}
function consumablesBlock(c) {
  const kits = (c || {}).kits || [];
  if (!kits.length) return null;
  return [h("h2", null, "Consumables by level"),
    h("p", { class: "small" }, "What to carry, from config/consumables.yaml, ranked from what you need to what you probably don't. Goblin Ledger's auction house panel shows the lines for your level against what you carry, and keeps an Auctionator list of what is missing.",
      c.level ? " Bold: the lines for each character's level now." : ""),
    (c.unresolved || []).length ? h("p", { class: "banner" }, `No item is called ${c.unresolved.join(", ")} in Forever's item data yet.`) : null,
    kits.map(k => consKit(k, c.levels ? (c.levels[k.cls] || (k.cls ? null : c.level)) : c.level))];
}
async function viewShopping(paint) {
  const plan = await load("plan");
  setFresh(plan.data_as_of, await source());
  const sh = plan.shopping || {};
  const lists = sh.lists || [];
  const lost = sh.unresolved || [];
  paint(h("h1", { class: "hero" }, "Shopping lists"),
    h("p", { class: "lede" }, "What you need by a date, what it costs today, and the day the forecast says is cheapest. Bought to use, never to sell again: no wager, no stake, nothing from the War Chest."),
    plan.forecast_edge ? h("p", { class: "small" }, plan.forecast_edge) : null,
    lost.length ? h("p", { class: "banner" }, `No item is called ${lost.join(", ")} in Forever's item data yet. Check the spelling in the list: Forever renamed some goods.`) : null,
    lists.length ? lists.map(shopList) : h("p", { class: "empty" }, "No shopping list yet. Lists are written in config/shopping.yaml: a name, the day you need it, and the items."),
    lists.length ? h("p", { class: "small muted shophow" }, "Each now is the lowest listing for as many as you need; where the cheapest listings don't cover them, the rest counts at the typical price. ",
      "The forecast is of the typical price, which sits a little above the lowest listing, so what waiting saves errs low; it is shown to the silver. ",
      "Likely is the range the forecast gives four chances in five. For a total it adds every line's low and every line's high, so it is the widest case. ",
      "What you already hold in bags, bank and mail is taken off. A price far above where it usually stands is called a spike and is not bought.") : null,
    consumablesBlock(plan.consumables));
}

// ------------------------------------------------------------------ coach (data/coach.json, coach_site.py)
// One place to open while playing: what to do next, then goals and dates, then the coach page's deeper sections.
// The sections are the `wowgold coach` markdown cut at its headings; mdBlock renders the small subset it uses
// (bullets with indented notes, tables, **bold**, `code`), every word as text, never as HTML.
function mdInline(text) {
  const out = [];
  const re = /\*\*([^*]+)\*\*|`([^`]+)`/g;
  let at = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > at) out.push(text.slice(at, m.index));
    out.push(m[1] !== undefined ? h("b", null, m[1]) : h("code", null, m[2]));
    at = re.lastIndex;
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}
function mdCells(line) { return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim()); }
function mdBlock(md) {
  const out = [];
  const lines = String(md || "").split("\n");
  let list = null;
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    if (!ln.trim()) { list = null; continue; }
    if (ln.trim().startsWith("|")) {
      list = null;
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) rows.push(lines[i++]);
      i--;
      const head = mdCells(rows[0]);
      const body = rows.slice(1).filter(r => !/^\s*\|[\s|:-]+\|\s*$/.test(r)).map(mdCells);
      out.push(h("div", { class: "tablewrap stack coachtable" }, h("table", null,
        h("thead", null, h("tr", null, head.map(c => h("th", { scope: "col" }, mdInline(c))))),
        h("tbody", null, body.map(r => h("tr", null, r.map((c, j) => h("td", { "data-label": head[j] || "" }, mdInline(c)))))))));
    } else if (/^- /.test(ln)) {
      if (!list) { list = h("ul", { class: "coachlist" }); out.push(list); }
      list.append(h("li", null, mdInline(ln.slice(2))));
    } else if (/^\s{2,}/.test(ln) && list && list.lastChild) {
      list.lastChild.append(h("span", { class: "note" }, mdInline(ln.trim())));
    } else {
      list = null;
      out.push(h("p", null, mdInline(ln.trim())));
    }
  }
  return out;
}
const COACH_ICON = { train: "✚", enchant: "✦", sell: "⇅", card: "◎", goal: "★" };
async function viewCoach(paint) {
  const c = await load("coach");
  const sum = await load("summary").catch(() => ({}));
  setFresh(sum.data_as_of || c.generated, sum.data_source);
  const day = c.as_of || new Date().toISOString().slice(0, 10);
  const doneKey = `wg-coach-done-${day}`;
  const done = new Set(store(doneKey) || []);
  const todoEl = (t, i) => {
    const li = h("li", { class: `step coach-${t.kind}${done.has(t.key) ? " done" : ""}` });
    const id = `cchk-${i}`;
    const lines = String(t.text || "").split("\n");
    li.append(
      h("div", { class: "stephead" },
        h("input", { type: "checkbox", class: "check", id, checked: done.has(t.key), "aria-label": `Done today: ${t.title}`,
          onchange: ev => { if (ev.target.checked) done.add(t.key); else done.delete(t.key); li.classList.toggle("done", ev.target.checked); store(doneKey, [...done]); } }),
        h("label", { class: "title", for: id }, h("span", { class: "kico", "aria-hidden": "true" }, COACH_ICON[t.kind] || "•"), t.title)),
      ...lines.map(l => h("p", { class: "stepwhy" }, mdInline(l))));
    return li;
  };
  const todo = c.todo || [];
  const jumps = (c.sections || []).map(s => h("a", { href: `#coach/${s.id}`, class: "chip" }, s.title.split(" (")[0]));
  const secEl = s => {
    const head = h("h2", { id: `c-${s.id}` }, s.title);
    if (s.group === "more") {
      return h("details", { class: "coachmore", id: `c-${s.id}` }, h("summary", null, h("span", null, s.title)), mdBlock(s.md));
    }
    return h("section", { class: `coachsec ${s.group}` }, head, mdBlock(s.md));
  };
  const groups = g => (c.sections || []).filter(s => s.group === g).map(secEl);
  const dh = c.data_health || {};
  const dateBits = [c.as_of ? `For ${dayLabel(c.as_of)}` : null, c.price_day ? `prices of ${dayLabel(c.price_day)}` : null,
    dh.save_at ? `skills, bags and gold as of your last logout or /reload, ${ago(dh.save_at)}`
      : c.synced ? `skills, bags and gold as of your last save in game, ${dayLabel(c.synced)}` : "no addon sync yet"].filter(Boolean);
  // what is stale or thin (datahealth.py), above the numbers that rest on it; nothing when all is fresh
  const dhBad = (dh.items || []).filter(x => !x.ok);
  paint(
    h("h1", { class: "hero" }, todo.length ? "Coach: do next" : "Coach: nothing to do right now"),
    h("p", { class: "lede" }, dateBits.join(", "), "."),
    dhBad.length ? h("div", { class: "banner", role: "status" }, h("b", null, "Check the data first: "),
      dhBad.map(x => x.text).join("; "), ".") : null,
    jumps.length ? h("nav", { class: "chips", "aria-label": "Coach sections" }, jumps) : null,
    todo.length ? h("ol", { class: "next10 coachtodo", "aria-label": "Do next" }, todo.map(todoEl))
      : h("p", { class: "empty" }, "Nothing changes a decision today: level, fish, and sell what the coach says below."),
    (c.calls || []).length ? h("div", { class: "coachcalls" }, c.calls.map(x => h("p", { class: "callout" }, mdInline(x)))) : null,
    groups("do"),
    h("h2", null, "Goals and dates"),
    h("div", { class: "gtiles" }, (c.glance || []).map(t => h("div", { class: `gtile t-${t.id}` },
      h("span", { class: "k" }, t.label), h("span", { class: "v" }, t.value), h("span", { class: "s" }, t.sub)))),
    groups("goals"),
    (c.sections || []).some(s => s.group === "more") ? h("h2", null, "More from the coach") : null,
    groups("more"),
    c.footnote ? h("p", { class: "small muted", style: "margin-top:1.2rem" }, mdInline(c.footnote)) : null,
    h("p", { class: "small muted" }, "The ticks are a checklist on this phone only. The same coach writes the daily card in Discord and the `wowgold coach` page."));
}
function coachJump(id) {
  const el = document.getElementById(`c-${id}`);
  if (!el) return;
  if (el.tagName === "DETAILS") el.open = true;
  el.scrollIntoView({ block: "start" });
}

// ------------------------------------------------------------------ router
const routes = { coach: viewCoach, today: viewToday, bets: viewBets, arena: viewArena, market: viewMarket, holdings: viewHoldings,
                 crafting: viewCrafting, research: viewResearch, calendar: viewCalendar, status: viewStatus,
                 shopping: viewShopping };
let routeSeq = 0;
let routeFailed = false;
async function route() {
  hideTip();
  const seq = ++routeSeq;
  const hash = (location.hash || "#coach").slice(1);
  const [name, arg] = hash.split("/");
  document.querySelectorAll(".tabs a, .bottombar a").forEach(a => a.setAttribute("aria-current", a.getAttribute("href") === `#${name}` ? "page" : "false"));
  // each visit paints only while it is the latest: a slow page must not cover the one tapped after it
  const mine = (...kids) => { if (seq === routeSeq) paint(...kids); };
  try {
    if (name === "item" && arg) await viewItem(decodeURIComponent(arg), mine);
    else await (routes[name] || viewCoach)(mine);
    if (name === "coach" && arg && seq === routeSeq) coachJump(decodeURIComponent(arg));
    if (seq === routeSeq) routeFailed = false;
  } catch (err) {
    if (seq === routeSeq) routeFailed = true;
    const missing = err && err.status === 404;
    mine(h("h1", { class: "hero" }, missing ? "This page has no data yet" : "Couldn't load this page"),
      h("p", { class: "lede" }, missing ? "The pipeline hasn't published it yet. Check Status; the next run comes within the hour."
        : "The data didn't arrive: a weak signal, or a run that was publishing at that moment. Try again in a minute."),
      h("p", null, h("button", { class: "btn", type: "button", onclick: () => { route(); } }, "Try again")),
      h("p", { class: "small muted" }, String((err && err.message) || err)));
  }
  if (seq !== routeSeq) return;
  if (!freshArgs) load("summary").then(sm => { if (!freshArgs) setFresh(sm.data_as_of, sm.data_source); }).catch(() => { if (!freshArgs) setFresh(null); });
  view.focus({ preventScroll: true });
}
// A phone keeps the tab for days: keep "prices N min ago" true, and fetch fresh data when he comes back to it.
setInterval(() => { if (freshArgs && !document.hidden) setFresh(...freshArgs); }, 60000);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  if (Date.now() - loadedAt > 10 * 60000) {
    for (const k of Object.keys(cache)) delete cache[k];
    loadedAt = Date.now(); dataSource = null; freshArgs = null;
    route();
  } else if (freshArgs) setFresh(...freshArgs);
});
window.addEventListener("hashchange", () => { route(); window.scrollTo(0, 0); document.querySelectorAll(".bottombar details").forEach(d => { d.open = false; }); });
route();
swSetup();
