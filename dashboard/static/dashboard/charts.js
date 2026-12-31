/* Small SVG charts without dependencies, in the style of Apple's analytics pages: tiles with a soft area (sparkChart), gradient columns
   (columnChart, skylineChart), lines (lineChart), estimates with their ranges (forestChart), ranked lists (rankChart), segmented scales (scaleChart), coloured tables (cohortChart),
   rings and pies (donutChart, pieChart), bars (rowChart, pushChart, butterflyChart), gaps (dumbbellChart), scatterChart,
   mapChart and pictogram.
   They take series [{key, name}] whose key ("pwd" or "non") is also the CSS class that sets the colour,
   and values {estimate, ci_low, ci_high}. Every chart offers a tooltip, arrow keys, a data table, copying, CSV, PNG, SVG and full screen. */

import { expand, fade, finishAll, move, perform, pop, raise, spread, trace, turn, whenSeen, widen } from "./motion.js";
import { language, t } from "./reading.js";

const SVG = "http://www.w3.org/2000/svg";
const tooltip = document.getElementById("tooltip");
const live = document.getElementById("live");
const observers = new WeakMap();
const sizes = new WeakMap(); // sizes of the marks in the last drawing of each chart

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") node.className = v;
    else if (k in node) node[k] = v;
    else node.setAttribute(k, v);
  }
  node.append(...children.filter((c) => c != null).map(t));
  return node;
}

function draw(parent, tag, attrs = {}, text) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text != null) node.textContent = t(text);
  parent.append(node);
  return node;
}

const range = (v, format) => (v.ci_low == null ? "" : ` (${format(v.ci_low)} to ${format(v.ci_high)})`);

function legend(series) {
  return el("ul", { class: "legend" }, ...series.map((s) => el("li", { class: s.key }, s.name)));
}

/* The people interviewed behind a value: how many of the group it counts, or only the size of the group when it is an average. */
const number = (v) => v.toLocaleString("en-GB");
function people({ people: some, n }) {
  if (n == null) return "";
  if (some == null) return language === "sw" ? `watu ${number(n)}` : `${number(n)} people`;
  return `${number(some)} ${language === "sw" ? "kati ya" : "of"} ${number(n)}`;
}
const counted = (rows) => rows.some((r) => Object.values(r.values).some((v) => v?.n != null));
const WEIGHTED = "The last line in each cell is the number of people interviewed. Percentages are weighted to represent all adults in Kenya, so they can differ from a simple division.";

/* options.meaning (texts and elements) explains the headline figure above the usual note. */
function dataTable(rows, series, o) {
  if (o.oneValue) {
    rows = rows.map((r) => ({ label: r.label, values: { one: Object.values(r.values)[0] } }));
    series = [{ key: "one", name: "Value" }];
  }
  const head = el("tr", {}, el("th", { scope: "col" }, o.first || "Group"), ...series.map((s) => el("th", { scope: "col" }, s.name)));
  const small = (text) => (text ? el("small", {}, text) : null);
  const cell = (v) => el("td", {}, ...(v ? [o.format(v.estimate), v.ci_low == null ? null : el("span", { class: "range" }, range(v, o.format)), small(people(v))] : ["–"]));
  // word joiners keep a label such as 18–25 on one line
  const body = rows.map((r) => el("tr", {}, el("th", { scope: "row" }, t(r.label).replaceAll("–", "\u2060–\u2060"), small(people(r))), ...series.map((s) => cell(r.values[s.key]))));
  return el("div", { class: "table-wrap", hidden: true }, el("table", {}, el("thead", {}, head), el("tbody", {}, ...body)),
    o.meaning ? el("p", { class: "table-note" }, ...o.meaning) : null,
    counted(rows) ? el("p", { class: "table-note" }, o.note || WEIGHTED) : null);
}

/* ---------- Data table, CSV and image under each chart ---------- */

const slug = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

function save(name, url) {
  const link = el("a", { href: url, download: name });
  document.body.append(link);
  link.click();
  link.remove();
}

function lines(rows, series, o) {
  const some = counted(rows), out = [[o.first || "Group", "Series", "Estimate", "95% CI low", "95% CI high", ...(some ? ["People", "Out of"] : [])]];
  for (const r of rows) for (const s of series) {
    const v = r.values[s.key];
    if (v) out.push([r.label, s.name, v.estimate, v.ci_low ?? "", v.ci_high ?? "", ...(some ? [v.people ?? "", v.n ?? ""] : [])]);
  }
  return out;
}

function saveCsv(title, rows, series, o) {
  const quote = (v) => (/[",\n]/.test(v) ? `"${String(v).replaceAll('"', '""')}"` : v);
  const text = "\ufeff" + lines(rows, series, o).map((l) => l.map(quote).join(",")).join("\r\n");
  save(`${slug(title)}.csv`, `data:text/csv;charset=utf-8,${encodeURIComponent(text)}`);
}

/* Tab-separated, so that it pastes into a spreadsheet or a table in a word processor. */
async function copyData(done, rows, series, o) {
  let text = t("Copied");
  try {
    await navigator.clipboard.writeText(lines(rows, series, o).map((l) => l.join("\t")).join("\n"));
  } catch {
    text = t("Could not copy");
  }
  done.textContent = live.textContent = text;
  setTimeout(() => { done.textContent = ""; }, 1600);
}

/* Copies the drawn chart with its current colours and adds the title, legend and source. Saved as SVG, or as a PNG at double size. */
async function saveImage(title, host, svg, kind) {
  finishAll(svg);
  const copy = svg.cloneNode(true);
  const from = svg.querySelectorAll("*"), to = copy.querySelectorAll("*");
  from.forEach((node, i) => {
    const style = getComputedStyle(node);
    for (const p of ["fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linejoin", "opacity", "font-size", "font-weight", "text-anchor", "paint-order", "stroke-linecap", "fill-opacity", "stop-color", "stop-opacity"]) {
      to[i].setAttribute(p, style.getPropertyValue(p));
    }
  });
  const { width: w, height: h } = svg.viewBox.baseVal;
  const root = getComputedStyle(document.body), ink = root.color;
  const card = getComputedStyle(host.closest(".card")).backgroundColor;
  const margin = 24, items = [...host.querySelectorAll(".legend li")], top = items.length ? 78 : 54;
  const outer = document.createElementNS(SVG, "svg");
  const W = Math.max(w, 420) + 2 * margin, H = h + top + 44;
  for (const [k, v] of Object.entries({ xmlns: SVG, width: W * 2, height: H * 2, viewBox: `0 0 ${W} ${H}` })) outer.setAttribute(k, v);
  outer.setAttribute("font-family", root.fontFamily);
  draw(outer, "rect", { width: W, height: H, fill: card });
  draw(outer, "text", { x: margin, y: 34, "font-size": 17, "font-weight": 600, fill: ink }, title);
  let x = margin;
  for (const item of items) {
    const dot = getComputedStyle(item, "::before"), ring = parseFloat(dot.borderTopWidth);
    draw(outer, "circle", { cx: x + 5, cy: 56, r: 5 - ring / 2, fill: dot.backgroundColor, stroke: dot.borderTopColor, "stroke-width": ring });
    draw(outer, "text", { x: x + 16, y: 60.5, "font-size": 13, fill: ink }, item.textContent);
    x += item.getBoundingClientRect().width + 20;
  }
  copy.setAttribute("x", margin);
  copy.setAttribute("y", top);
  copy.setAttribute("width", w);
  copy.setAttribute("height", h);
  outer.append(copy);
  draw(outer, "text", { x: margin, y: H - 14, "font-size": 11, fill: ink, opacity: 0.7 }, "Source: 2024 FinAccess Household Survey, author’s analysis");
  const url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(outer))}`;
  if (kind === "svg") return save(`${slug(title)}.svg`, url);
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = el("canvas", { width: W * 2, height: H * 2 });
  canvas.getContext("2d").drawImage(image, 0, 0);
  save(`${slug(title)}.png`, canvas.toDataURL("image/png"));
}

const ICONS = {
  full: "M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7", exit: "M20 10h-6V4M14 10l6-6M4 14h6v6M10 14l-6 6",
  more: "M5 12h.01M12 12h.01M19 12h.01", copy: "M9 9h11v11H9zM15 9V4H4v11h5",
  table: "M4 5h16v14H4zM4 10h16M10 10v9", image: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4", shape: "M5 18C8 6 16 18 19 6M3 16h4v4H3zM17 4h4v4h-4z",
};
function icon(name) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  draw(svg, "path", { d: ICONS[name] });
  return svg;
}
/* An icon alone: its name is read aloud and appears when the pointer rests on it. */
function nameIcon(button, name, text) {
  button.replaceChildren(icon(name));
  button.title = t(text);
  button.setAttribute("aria-label", t(text));
}

/* The less used actions, behind the button with three dots. The browser closes the list on Esc or a click elsewhere. */
function moreMenu(title, actions) {
  const button = el("button", { type: "button", class: "icon more" });
  nameIcon(button, "more", "More options");
  button.setAttribute("aria-haspopup", "menu");
  button.setAttribute("aria-expanded", "false");
  const items = actions.map(([name, text, action]) => {
    const item = el("button", { type: "button", role: "menuitem", tabIndex: -1 }, icon(name), el("span", {}, text));
    item.addEventListener("click", () => { menu.hidePopover(); button.focus(); action(); });
    return item;
  });
  const menu = el("div", { class: "menu", role: "menu", popover: "auto" }, ...items);
  menu.setAttribute("aria-label", `${t("More options")}: ${title}`);
  const away = () => menu.hidePopover(); // the list would not follow the button
  button.addEventListener("click", () => menu.togglePopover({ source: button }));
  button.addEventListener("keydown", (e) => { if (e.key === "ArrowDown") { e.preventDefault(); menu.showPopover({ source: button }); } });
  menu.addEventListener("toggle", (e) => {
    const on = e.newState === "open";
    button.setAttribute("aria-expanded", on);
    if (!on) return removeEventListener("scroll", away, true);
    const b = button.getBoundingClientRect(), m = menu.getBoundingClientRect(), bar = innerWidth > 860 ? 0 : document.querySelector(".sidebar")?.offsetHeight || 0;
    menu.style.left = `${Math.max(8, Math.min(b.right - m.width, innerWidth - m.width - 8))}px`;
    menu.style.top = `${b.bottom + 6 + m.height > innerHeight - bar - 8 ? Math.max(8, b.top - m.height - 6) : b.bottom + 6}px`;
    menu.classList.add("placed");
    items[0].focus({ preventScroll: true });
    addEventListener("scroll", away, { capture: true, passive: true });
  });
  menu.addEventListener("beforetoggle", (e) => { if (e.newState === "open") menu.classList.remove("placed"); });
  menu.addEventListener("keydown", (e) => {
    const at = items.indexOf(document.activeElement), to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: items.length - 1 }[e.key];
    if (e.key === "Tab") return away();
    if (to === undefined) return;
    e.preventDefault();
    items[(to + items.length) % items.length].focus();
  });
  return [button, menu];
}

/* Show data in words, because no icon says it clearly; full screen as an icon; copying and saving in a menu. */
function tools(host, svg, table, rows, series, o, open) {
  const title = o.title || host.closest(".card")?.querySelector("h2")?.textContent || o.label, card = host.closest(".card");
  let shown = open;
  const toggle = el("button", { type: "button", class: "plain toggle" });
  const show = (on) => { toggle.textContent = t(on ? "Hide data" : "Show data"); toggle.setAttribute("aria-expanded", on); };
  toggle.addEventListener("click", () => { shown = !shown; expand(table, shown); show(shown); });
  table.hidden = !open;
  show(open);
  const done = el("span", { class: "done", "aria-hidden": "true" }); // the same words are announced in the live region
  const full = document.fullscreenEnabled && card ? el("button", { type: "button", class: "icon full" }) : null;
  if (full) {
    nameFull(full);
    full.addEventListener("click", () => (document.fullscreenElement ? document.exitFullscreen() : card.requestFullscreen()).catch(() => {}));
  }
  const bar = el("div", { class: "tools", role: "group" }, toggle, done, full, ...moreMenu(title, [
    ["copy", "Copy data", () => copyData(done, rows, series, o)],
    ["table", "Save as CSV", () => saveCsv(title, rows, series, o)],
    ["image", "Save as PNG", () => saveImage(title, host, svg, "png")],
    ["shape", "Save as SVG", () => saveImage(title, host, svg, "svg")],
  ]));
  bar.setAttribute("aria-label", `Options for ${title}`);
  return bar;
}

function nameFull(button) {
  const inside = document.fullscreenElement, on = inside !== null && button.closest(".card") === inside;
  nameIcon(button, on ? "exit" : "full", on ? "Exit full screen" : "Full screen");
}

/* A card shown full screen hides the rest of the page, so the tooltip and the announcements move into it. */
document.addEventListener("fullscreenchange", () => {
  const inside = document.fullscreenElement;
  (inside || document.body).append(tooltip, live);
  hideTip();
  document.querySelectorAll("button.full").forEach(nameFull);
});

// a difference that rounds to zero has no sign
const signed = (d, digits = 1) => { const text = Math.abs(d).toFixed(digits); return `${Number(text) === 0 ? "" : d > 0 ? "+" : "−"}${text}`; };

function showTip(row, series, o, x, y, announce) {
  const format = o.format;
  const lines = series.filter((s) => row.values[s.key]).map((s) => {
    const v = row.values[s.key];
    return el("div", { class: /^(pwd|non|place|national|rest|[cs]\d)$/.test(s.key) ? s.key : "no-swatch" }, el("strong", {}, format(v.estimate)), " ", el("span", {}, (s.short || s.name) + range(v, format)));
  });
  // with `gap`, the difference between the two groups in percentage points
  const [p, n] = [row.values.pwd, row.values.non];
  if (o.gap && p && n && series.some((s) => s.key === "pwd") && series.some((s) => s.key === "non")) {
    const d = p.estimate - n.estimate;
    lines.push(el("div", { class: "no-swatch gap" }, el("strong", {}, `${signed(d)} points`), " ", el("span", {}, "with disabilities")));
  }
  tooltip.replaceChildren(el("p", {}, row.label + (row.note ? ` · ${row.note}` : "")), ...lines);
  const fresh = tooltip.hidden;
  tooltip.hidden = false;
  if (fresh) tooltip.classList.remove("shown");
  const box = tooltip.getBoundingClientRect();
  tooltip.style.left = `${Math.max(8, Math.min(x + 14, innerWidth - box.width - 8))}px`;
  tooltip.style.top = `${y + box.height + 20 > innerHeight ? Math.max(8, y - box.height - 14) : y + 14}px`;
  if (fresh) { tooltip.getBoundingClientRect(); tooltip.classList.add("shown"); }
  if (announce) live.textContent = [row.label, ...lines.map((l) => l.textContent)].join(", ");
}

function hideTip() { tooltip.hidden = true; }

/* Draws now and again whenever the width changes; keeps the data table open state and focus.
   options.table {rows, series} replaces the drawn values in the data table and the files, when a chart shows only part of them. */
function mount(host, rows, series, o, render) {
  observers.get(host)?.disconnect();
  const open = host.querySelector(".table-wrap")?.hidden === false;
  const data = o.table || { rows, series }, table = dataTable(data.rows, data.series, o);
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("tabindex", "0");
  svg.setAttribute("role", "img");
  svg.setAttribute("lang", "en"); // the description below is in English on every page
  svg.setAttribute("aria-label", `${o.label}. Use the arrow keys to read values${o.onSelect ? ", Return to select" : ""}${o.simple ? "" : ", or show the data table"}.`);
  host.replaceChildren(...(o.legendItems ? [legend(o.legendItems)] : o.legend ? [legend(series)] : []), o.scroll ? el("div", { class: "scroll" }, svg) : svg,
    ...(o.simple ? [] : [tools(host, svg, table, data.rows, data.series, o, open), table]));
  host.classList.remove("loading");

  let active = -1, targets = [], width = 0, played = false;
  const before = sizes.get(host);
  const activate = (i, x, y, announce) => {
    targets[active]?.classList.remove("active");
    active = i;
    o.onActive?.(i);
    if (i < 0) return hideTip();
    targets[i].classList.add("active");
    if (x == null) { const b = targets[i].getBoundingClientRect(); x = b.left + b.width / 2; y = b.top + Math.min(b.height, 60) / 2; }
    showTip(rows[i], series, o, x, y, announce);
  };
  svg.addEventListener("pointerleave", () => activate(-1));
  svg.addEventListener("blur", () => activate(-1));
  svg.addEventListener("keydown", (e) => {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (e.key === "Escape") activate(-1);
    if (e.key === "Enter" && active >= 0) o.onSelect?.(active);
    if (!step) return;
    e.preventDefault();
    const next = Math.max(0, Math.min(rows.length - 1, active + step));
    targets[next].scrollIntoView({ block: "nearest" });
    activate(next, null, null, true);
  });
  const observer = new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (!w || w === width) return;
    width = w;
    svg.replaceChildren();
    active = -1;
    hideTip();
    const drawing = perform(before, !played, () => render(svg, w, activate));
    targets = drawing.result;
    sizes.set(host, drawing.after);
    if (drawing.play) whenSeen(svg, () => { played = true; drawing.play(); });
  });
  observers.set(host, observer);
  observer.observe(host);
}

/* ---------- Shared parts of the drawings ---------- */

let ids = 0;
/* Soft vertical (or horizontal) colour gradients for the given colour keys. Returns key -> fill value. */
function gradients(svg, keys, kind = "bar", across = false) {
  const defs = draw(svg, "defs");
  return Object.fromEntries([...new Set(keys)].map((key) => {
    const id = `g${++ids}`, g = draw(defs, "linearGradient", { id, class: key, x1: 0, y1: 0, x2: across ? 1 : 0, y2: across ? 0 : 1 });
    draw(g, "stop", { offset: 0, class: `${kind}-from` });
    draw(g, "stop", { offset: 1, class: `${kind}-to` });
    return [key, `url(#${id})`];
  }));
}

/* Dashed lines with the value above the left end. */
function grid(svg, ticks, y, right, text) {
  for (const t of ticks) {
    draw(svg, "line", { class: t === ticks[0] ? "axis" : "gridline", x1: 0, x2: right, y1: y(t), y2: y(t) });
    if (t !== ticks[0]) draw(svg, "text", { x: 0, y: y(t) - 5, class: "tick" }, text(t));
  }
}

/* Text on up to two lines, broken at the space nearest to the middle when it does not fit. */
function halves(text) {
  text = t(text);
  const spaces = [...text.matchAll(/ /g)].map((m) => m.index);
  if (!spaces.length) return [text];
  const cut = spaces.reduce((a, b) => (Math.abs(b - text.length / 2) < Math.abs(a - text.length / 2) ? b : a));
  return [text.slice(0, cut), text.slice(cut + 1)];
}
function label(parent, text, x, y, room, attrs = {}) {
  const parts = halves(text);
  if (text.length * 6.6 < room || parts.length === 1) return draw(parent, "text", { x, y, ...attrs }, text);
  const node = draw(parent, "text", { x, y, ...attrs });
  parts.forEach((part, i) => draw(node, "tspan", i ? { x, dy: 15 } : { x }, part));
  return node;
}

function size(svg, w, h) {
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("height", h);
}

function onPoint(node, action) {
  for (const type of ["pointermove", "pointerdown"]) node.addEventListener(type, action);
}

const ribbon = (upper, lower) => `M${[...upper, ...lower.reverse()].map((p) => p.join(" ")).join("L")}Z`;

/* rows: [{label, note?, group?, values: {pwd, non}}]
   Horizontal bars on a pale track. options: max, format, legend, first, label, oneValue */
export function rowChart(host, rows, series, o) {
  const single = o.oneValue ? 1 : series.length;
  mount(host, rows, series, { ...o, legend: o.legend ?? series.length > 1 }, (svg, w, activate) => {
    const narrow = w < 520, valueWidth = 54, left = narrow ? 0 : Math.min(230, w * 0.32), right = w - (narrow ? 0 : valueWidth * single), thick = single > 1 ? 9 : 12;
    const fill = gradients(svg, series.map((s) => s.key), "bar", true), h = (narrow ? 40 : 24) + single * (thick + 3);
    let y = 0;
    const targets = rows.map((r, i) => {
      if (r.group && r.group !== rows[i - 1]?.group) {
        draw(svg, "text", { x: 0, y: y + 20, class: "group" }, r.group);
        y += 32;
      }
      const g = draw(svg, "g"), present = series.filter((s) => r.values[s.key]), middle = narrow ? y + 26 + (single * (thick + 3)) / 2 : y + h / 2, textY = narrow ? y + 18 : middle + 5;
      draw(g, "rect", { class: "hover", x: -8, y, width: w + 16, height: h, rx: 10 });
      draw(g, "text", { x: 0, y: textY, class: "strong" }, r.label);
      present.forEach((s, k) => {
        const v = r.values[s.key], yy = middle + (k - present.length / 2) * (thick + 3) + 1.5, width = Math.max(3, (Math.min(o.max, v.estimate) / o.max) * (right - left));
        draw(g, "rect", { class: "rail", x: left, y: yy, width: right - left, height: thick, rx: thick / 2 });
        widen(draw(g, "rect", { fill: fill[s.key], x: left, y: yy, width, height: thick, rx: Math.min(width, thick) / 2 }), `${r.label}|${s.key}`, width, right - left, i * 40 + k * 60);
        const column = o.oneValue ? 0 : series.length - 1 - series.indexOf(s);
        draw(g, "text", { x: w - column * valueWidth, y: textY, class: "strong num", "text-anchor": "end" }, o.format(v.estimate));
      });
      onPoint(draw(g, "rect", { x: 0, y, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      y += h;
      return g;
    });
    size(svg, w, y + 4);
    return targets;
  });
}

/* Ranked list: name, value and a thin bar with a mark at the reference value. options: max, ref, columns (two columns when there is room) */
export function rankChart(host, rows, series, o) {
  mount(host, rows, series, o, (svg, w, activate) => {
    const key = series[0].key, across = o.columns && w > 640 ? 2 : 1, gap = 40, slot = (w - gap * (across - 1)) / across, h = 50, deep = Math.ceil(rows.length / across);
    const fill = gradients(svg, [key], "bar", true);
    const targets = rows.map((r, i) => {
      const left = Math.floor(i / deep) * (slot + gap), y = (i % deep) * h, g = draw(svg, "g"), v = r.values[key], width = (v.estimate / o.max) * slot;
      draw(g, "rect", { class: "hover", x: left - 8, y: y + 2, width: slot + 16, height: h - 4, rx: 10 });
      if (r.rank) draw(g, "text", { x: left, y: y + 22, class: "num" }, r.rank);
      draw(g, "text", { x: left + (r.rank ? 28 : 0), y: y + 22, class: "strong" }, r.label);
      draw(g, "text", { x: left + slot, y: y + 22, class: "strong num", "text-anchor": "end" }, o.format(v.estimate));
      draw(g, "rect", { class: "rail", x: left, y: y + 31, width: slot, height: 6, rx: 3 });
      if (v.estimate > 0) widen(draw(g, "rect", { fill: fill[key], x: left, y: y + 31, width: Math.max(4, width), height: 6, rx: 3 }), r.label, Math.max(4, width), slot, (i % deep) * 40);
      const mark = left + (o.ref / o.max) * slot;
      draw(g, "line", { class: "mark-line", x1: mark, x2: mark, y1: y + 28, y2: y + 40 });
      onPoint(draw(g, "rect", { x: left, y, width: slot, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, deep * h);
    return targets;
  });
}

/* Lines over a soft area. rows: [{label, values}] in order; options: max, ticks, format, tick, first, label, axis,
   values (write each value), ref {value, label}, floor (value where the area ends) */
export function lineChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, legend: o.legend ?? series.length > 1 }, (svg, w, activate) => {
    const height = 280, left = 46, right = w - (o.values ? 24 : 46), top = 22, bottom = height - (o.axis ? 48 : 30), pad = o.values ? 40 : 14;
    const x = (i) => left + pad + (i * (right - left - 2 * pad)) / (rows.length - 1), y = (v) => bottom - (Math.max(0, Math.min(o.max, v)) / o.max) * (bottom - top);
    const area = gradients(svg, series.map((s) => s.key), "area");
    grid(svg, o.ticks, y, w, o.tick || o.format);
    rows.forEach((r, i) => draw(svg, "text", { x: x(i), y: bottom + 20, "text-anchor": "middle" }, r.label));
    if (o.axis) draw(svg, "text", { x: (left + right) / 2, y: height - 4, "text-anchor": "middle" }, o.axis);
    if (o.ref) {
      draw(svg, "line", { class: "ref", x1: 0, x2: w, y1: y(o.ref.value), y2: y(o.ref.value) });
      draw(svg, "text", { x: 0, y: y(o.ref.value) + 16 }, o.ref.label);
    }
    const targets = rows.map((_, i) => draw(svg, "line", { class: "crosshair", x1: x(i), x2: x(i), y1: top, y2: bottom }));
    const ends = [];
    for (const s of [...series].reverse()) {
      const g = draw(svg, "g", { class: s.key }), v = rows.map((r) => r.values[s.key]), points = v.map((p, i) => [x(i), y(p.estimate)]), floor = y(o.floor || 0);
      const paths = [];
      if (series.length === 1) paths.push(draw(g, "path", { fill: area[s.key], d: ribbon(points, [[x(0), floor], [x(rows.length - 1), floor]]) }));
      if (v[0].ci_low != null) paths.push(draw(g, "path", { class: "band", d: ribbon(v.map((p, i) => [x(i), y(p.ci_high)]), v.map((p, i) => [x(i), y(p.ci_low)])) }));
      paths.push(draw(g, "path", { class: "line", d: `M${points.map((p) => p.join(" ")).join("L")}` }));
      trace(g, s.key, w, paths, points.map(([cx, cy]) => draw(g, "circle", { class: "mark", cx, cy, r: 5 })));
      if (o.values) v.forEach((p, i) => draw(g, "text", { x: x(i), y: y(p.estimate) - 13, class: "strong num", "text-anchor": "middle" }, o.format(p.estimate)));
      else ends.push({ y: y(v.at(-1).estimate), text: o.format(v.at(-1).estimate) });
    }
    ends.sort((a, b) => a.y - b.y);
    if (ends.length === 2 && ends[1].y - ends[0].y < 16) {
      const mid = (ends[0].y + ends[1].y) / 2;
      ends[1].y = Math.min(bottom + 2, mid + 8);
      ends[0].y = ends[1].y - 16;
    }
    for (const e of ends) fade(draw(svg, "text", { class: "strong num", x: w, y: e.y + 5, "text-anchor": "end" }, e.text), 500);
    const nearest = (e) => {
      const i = Math.round(((e.clientX - svg.getBoundingClientRect().left - left - pad) / (right - left - 2 * pad)) * (rows.length - 1));
      activate(Math.max(0, Math.min(rows.length - 1, i)), e.clientX, e.clientY);
    };
    onPoint(draw(svg, "rect", { x: 0, y: 0, width: w, height: bottom + 24, fill: "transparent" }), nearest);
    size(svg, w, height);
    return targets;
  });
}

/* Small line and area without axes, drawn to the edges of its card. options: max, format, ends (text below the first and last point), ref */
export function sparkChart(host, rows, series, o) {
  host.classList.add("bleed");
  mount(host, rows, series, o, (svg, w, activate) => {
    const height = 124, bottom = 96, x = (i) => (i * w) / (rows.length - 1), y = (v) => bottom - (v / o.max) * (bottom - 8);
    const key = o.draws || series[0].key, area = gradients(svg, [key], "area"), points = rows.map((r, i) => [x(i), y(r.values[series[0].key].estimate)]);
    const g = draw(svg, "g", { class: key });
    const soft = draw(g, "path", { fill: area[key], d: ribbon(points, [[0, bottom], [w, bottom]]) });
    if (o.ref) draw(svg, "line", { class: "ref", x1: 0, x2: w, y1: y(o.ref), y2: y(o.ref) });
    trace(g, key, w, [soft, draw(g, "path", { class: "line", d: `M${points.map((p) => p.join(" ")).join("L")}` })]);
    const targets = points.map(([cx, cy]) => { const t = draw(g, "g", { class: "point" }); draw(t, "circle", { class: "mark", cx, cy, r: 5 }); return t; });
    draw(svg, "text", { x: 20, y: height - 10, class: "tick" }, o.ends[0]);
    draw(svg, "text", { x: w - 20, y: height - 10, class: "tick", "text-anchor": "end" }, o.ends[1]);
    onPoint(draw(svg, "rect", { x: 0, y: 0, width: w, height, fill: "transparent" }),
      (e) => activate(Math.max(0, Math.min(rows.length - 1, Math.round(((e.clientX - svg.getBoundingClientRect().left) / w) * (rows.length - 1)))), e.clientX, e.clientY));
    size(svg, w, height);
    return targets;
  });
}

/* Columns with a soft gradient over ordered categories; options as for lineChart. A row with `from` starts there, which makes a
   waterfall; `whiskers` draws the 95% range and `values` writes the value above each column. A row may hold only one of the series. */
export function columnChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, scroll: true, legend: o.legend ?? series.length > 1 }, (svg, room, activate) => {
    // when the labels need more room than a phone has, the chart scrolls sideways inside its card
    const w = Math.max(room, 34 + rows.length * (8 + 6.4 * Math.max(...rows.flatMap((r) => halves(r.label)).map((part) => part.length))));
    svg.style.minWidth = `${w}px`;
    const height = 290, left = 34, top = 34, bottom = height - (o.axis ? 48 : 44), slot = ((o.ref && w > 480 ? w - 84 : w) - left) / rows.length, most = Math.max(...rows.map((r) => series.filter((s) => r.values[s.key]).length));
    const thick = Math.min(most > 1 ? 30 : 46, (slot * 0.66) / most), y = (v) => bottom - (Math.min(o.max, v) / o.max) * (bottom - top);
    const fill = gradients(svg, series.map((s) => s.key));
    grid(svg, o.ticks, y, w, o.tick || o.format);
    if (o.axis) draw(svg, "text", { x: (left + w) / 2, y: height - 4, "text-anchor": "middle" }, o.axis);
    const targets = rows.map((r, i) => {
      const g = draw(svg, "g"), middle = left + slot * (i + 0.5), present = series.filter((s) => r.values[s.key]);
      draw(g, "rect", { class: "hover", x: middle - slot / 2 + 1, y: 6, width: slot - 2, height: height - 8, rx: 10 });
      present.forEach((s, k) => {
        const v = r.values[s.key], x = middle + (k - present.length / 2) * (thick + 3) + 1.5, start = r.from || 0, base = y(start), y0 = Math.min(base - 1, y(start + v.estimate)), c = Math.min(6, thick / 2, base - y0), centre = x + thick / 2;
        const delay = i * 45 + k * 60;
        raise(draw(g, "path", { fill: fill[s.key], d: `M${x} ${base}V${y0 + c}q0 ${-c} ${c} ${-c}h${thick - 2 * c}q${c} 0 ${c} ${c}V${base}z` }), `${r.label}|${s.key}`, base - y0, bottom - top, delay);
        const high = o.whiskers && v.ci_high != null ? y(start + v.ci_high) : y0;
        if (o.whiskers && v.ci_low != null) fade(draw(g, "path", { class: "whisker", d: `M${centre} ${y(start + v.ci_low)}V${high}m-4 0h8` }), delay + 450);
        if (o.values || most === 1) fade(draw(g, "text", { x: centre, y: Math.min(high, y0) - 7, class: `strong num${thick < 34 && most > 1 ? " small" : ""}`, "text-anchor": "middle" }, o.format(v.estimate)), delay + 300);
      });
      label(g, r.label, middle, bottom + 19, slot, { "text-anchor": "middle" });
      onPoint(draw(g, "rect", { x: middle - slot / 2, y: 0, width: slot, height, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    if (o.ref) {
      draw(svg, "line", { class: "ref", x1: 0, x2: w, y1: y(o.ref.value), y2: y(o.ref.value) });
      draw(svg, "text", { x: w, y: y(o.ref.value) - 6, class: "halo-text", "text-anchor": "end" }, o.ref.label);
    }
    size(svg, w, height);
    return targets;
  });
}

/* Many thin columns in order, such as all counties. Rows with `strong` are picked out in the second colour. options: max, ticks, ref */
export function skylineChart(host, rows, series, o) {
  mount(host, rows, series, o, (svg, w, activate) => {
    const height = 250, left = 34, top = 24, bottom = height - 26, slot = (w - left) / rows.length, y = (v) => bottom - (v / o.max) * (bottom - top), key = series[0].key;
    const fill = gradients(svg, [key, "place"]);
    grid(svg, o.ticks, y, w, o.tick);
    const targets = rows.map((r, i) => {
      const x = left + slot * i + slot * 0.14, thick = slot * 0.72, y0 = y(r.values[key].estimate), c = thick / 2, g = draw(svg, "g", { class: `column${o.dim && !r.strong ? " dim" : ""}` });
      raise(draw(g, "path", { fill: fill[r.strong ? "place" : key], d: `M${x} ${bottom}V${y0 + c}a${c} ${c} 0 0 1 ${thick} 0V${bottom}z` }), r.label, bottom - y0, bottom - top, i * 14);
      return g;
    });
    const at = y(o.ref.value);
    draw(svg, "line", { class: "ref", x1: 0, x2: w, y1: at, y2: at });
    draw(svg, "text", { x: w, y: at - 7, class: "halo-text", "text-anchor": "end" }, o.ref.label);
    draw(svg, "text", { x: left, y: height - 6 }, rows[0].label);
    draw(svg, "text", { x: w, y: height - 6, "text-anchor": "end" }, rows.at(-1).label);
    onPoint(draw(svg, "rect", { x: 0, y: 0, width: w, height, fill: "transparent" }),
      (e) => activate(Math.max(0, Math.min(rows.length - 1, Math.floor((e.clientX - svg.getBoundingClientRect().left - left) / slot))), e.clientX, e.clientY));
    size(svg, w, height);
    return targets;
  });
}

/* A scale of equal segments. The segment that holds the value is filled, and segments that its 95% range touches are tinted.
   rows: [{label, text, values}]; options: cuts (limits between segments), low, high (ends of the scale), names?, other (key of a second value, shown as a small mark) */
export function scaleChart(host, rows, series, o) {
  const limits = [o.low, ...o.cuts, o.high], n = limits.length - 1;
  mount(host, rows, series, o, (svg, w, activate) => {
    const key = series[0].key, across = rows.length > 1 && w > 640 ? 2 : 1, gap = 56, slot = (w - gap * (across - 1)) / across, h = rows.length > 1 ? 128 : 84, head = rows.length > 1 ? 74 : 32;
    const fill = gradients(svg, [key], "bar", true), part = slot / n;
    const where = (v) => { const k = Math.min(n - 1, Math.max(0, limits.findLastIndex((l) => v >= l))); return [k, k + Math.min(1, Math.max(0, (v - limits[k]) / (limits[k + 1] - limits[k])))]; };
    const targets = rows.map((r, i) => {
      const left = (i % across) * (slot + gap), top = Math.floor(i / across) * h, g = draw(svg, "g"), v = r.values[key], y = top + head, [active, at] = where(v.estimate);
      if (rows.length > 1) {
        draw(g, "text", { x: left, y: top + 18, class: "group" }, r.label);
        draw(g, "text", { x: left, y: top + 37 }, r.text);
      }
      const [from, to] = v.ci_low == null ? [active, active] : [where(v.ci_low)[0], where(v.ci_high)[0]];
      for (let k = 0; k < n; k++) {
        const box = { x: left + k * part + (k ? 3 : 0), y, width: part - (k ? 3 : 0) - (k < n - 1 ? 3 : 0), height: 8, rx: 4 };
        draw(g, "rect", { class: "rail", ...box });
        if (k === active) fade(draw(g, "rect", { fill: fill[key], ...box }), 250);
        else if (k >= from && k <= to) fade(draw(draw(g, "g", { class: key }), "rect", { class: "tint", ...box }), 450);
      }
      const x = left + at * part;
      move(draw(draw(g, "g", { class: key }), "circle", { class: "mark", cx: x, cy: y + 4, r: 7 }), { cx: [`${left}px`, `${x}px`] }, { delay: i * 60, duration: 1000 });
      fade(draw(g, "text", { x: Math.max(left + 18, Math.min(left + slot - 18, x)), y: y - 11, class: "strong num accent", "text-anchor": "middle" }, o.format(v.estimate)), i * 60 + 450);
      o.cuts.forEach((c, k) => draw(g, "text", { x: left + (k + 1) * part, y: y + 27, "text-anchor": "middle" }, o.tick(c)));
      if (o.other) {
        const m = left + where(r.values[o.other].estimate)[1] * part;
        draw(g, "line", { class: "mark-line", x1: m, x2: m, y1: y - 4, y2: y + 12 });
        draw(g, "text", { x: Math.max(left + 48, Math.min(left + slot - 48, m)), y: y + 46, "text-anchor": "middle" }, `Average ${o.format(r.values[o.other].estimate)}`);
      }
      onPoint(draw(g, "rect", { x: left, y: top, width: slot, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, Math.ceil(rows.length / across) * h);
    return targets;
  });
}

/* A panel for each series on one shared logarithmic scale: a dot for the estimate, a line for its 95% range, and a dashed line at 1.
   The dot is hollow when the range includes 1. The panels are side by side, or one above the other on a narrow screen.
   options: low, high, ticks, tick, format */
export function forestChart(host, rows, series, o) {
  const legendItems = [{ key: "pwd", name: "Clearly higher odds" }, { key: "pwd hollow", name: "Could be no difference" }];
  mount(host, rows, series, { ...o, legendItems }, (svg, w, activate) => {
    const wide = w > 640, names = wide ? 200 : 0, gap = 32, panel = wide ? (w - names - gap * (series.length - 1)) / series.length : w;
    const h = wide ? 52 : 60, top = 34, foot = 28, tall = top + rows.length * h + foot, pad = 12;
    const at = (v) => pad + (Math.log(Math.max(o.low, Math.min(o.high, v)) / o.low) / Math.log(o.high / o.low)) * (panel - 2 * pad);
    const corner = (k) => (wide ? [names + k * (panel + gap), 0] : [0, k * (tall + 24)]);
    const targets = rows.map(() => draw(svg, "g"));
    rows.forEach((_, i) => {
      if (wide) draw(targets[i], "rect", { class: "hover", x: -8, y: top + i * h, width: w + 16, height: h, rx: 10 });
      else series.forEach((_, k) => draw(targets[i], "rect", { class: "hover", x: -8, y: corner(k)[1] + top + i * h, width: w + 16, height: h, rx: 10 }));
    });
    series.forEach((s, k) => {
      const [x, y] = corner(k), bottom = y + tall - foot;
      draw(svg, "text", { x: wide ? x + pad : 0, y: y + 16, class: "group" }, s.name);
      for (const c of o.ticks) {
        draw(svg, "line", { class: c === 1 ? "ref" : "gridline", x1: x + at(c), x2: x + at(c), y1: y + top - 4, y2: bottom });
        draw(svg, "text", { x: x + at(c), y: bottom + 18, class: "tick", "text-anchor": "middle" }, o.tick(c));
      }
    });
    rows.forEach((r, i) => {
      const g = draw(svg, "g");
      if (wide) label(g, r.label, 0, top + i * h + 35, names - 8, { class: "strong" });
      series.forEach((s, k) => {
        const [x, y] = corner(k), v = r.values[s.key], row = y + top + i * h, cy = row + (wide ? 30 : 40), sure = v.ci_low > 1 || v.ci_high < 1;
        const mark = draw(g, "g", { class: sure ? "pwd" : "pwd hollow" });
        const now = { at: x + at(v.estimate), low: x + at(v.ci_low), high: x + at(v.ci_high) };
        const range = draw(mark, "rect", { class: "span", x: now.low, y: cy - 2, width: now.high - now.low, height: 4, rx: 2 }), dot = draw(mark, "circle", { class: "mark", cx: now.at, cy, r: 7 });
        if (!wide) draw(g, "text", { x: 0, y: row + 20, class: "strong" }, r.label);
        const text = draw(g, "text", { x: wide ? now.at : w, y: wide ? cy - 13 : row + 20, class: "strong num", "text-anchor": wide ? "middle" : "end" }, o.format(v.estimate));
        spread(`${r.label}|${s.key}`, now, x + at(1), i * 60 + k * 40, { dot, range, text: wide ? text : null });
        if (!wide) fade(text, i * 60 + 300);
        onPoint(draw(g, "rect", { x: wide ? 0 : x, y: row, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      });
    });
    size(svg, w, wide ? tall : series.length * (tall + 24) - 24);
    return targets;
  });
}

/* Bars to the left (lower) and right (higher) of a middle line. */
export function pushChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, simple: true }, (svg, w, activate) => {
    const h = 38, left = Math.min(150, w * 0.38), end = o.values ? w - 52 : w, middle = (left + end) / 2, half = (end - left) / 2, max = Math.max(...rows.map((r) => Math.abs(Object.values(r.values)[0].estimate)));
    const targets = rows.map((r, i) => {
      const g = draw(svg, "g"), [key, v] = Object.entries(r.values)[0], width = Math.max(3, (Math.abs(v.estimate) / max) * half), y = i * h;
      draw(g, "text", { x: 0, y: y + 24, class: "strong" }, r.label);
      draw(g, "rect", { class: "rail", x: left, y: y + 13, width: end - left, height: 12, rx: 6 });
      if (o.values) draw(g, "text", { x: w, y: y + 24, class: "strong num", "text-anchor": "end" }, o.format(v.estimate));
      const x = v.estimate > 0 ? middle : middle - width;
      move(draw(draw(g, "g", { class: key }), "rect", { class: "bar", x, y: y + 13, width, height: 12, rx: Math.min(width, 12) / 2 }), { x: [`${middle}px`, `${x}px`], width: ["0px", `${width}px`] }, { delay: i * 60, duration: 900 });
      onPoint(draw(g, "rect", { x: 0, y, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    draw(svg, "line", { class: "axis", x1: middle, x2: middle, y1: 4, y2: rows.length * h });
    draw(svg, "text", { x: left, y: rows.length * h + 14 }, (o.ends || ["← Lowers risk"])[0]);
    draw(svg, "text", { x: end, y: rows.length * h + 14, "text-anchor": "end" }, (o.ends || ["", "Raises risk →"])[1]);
    size(svg, w, rows.length * h + 20);
    return targets;
  });
}

/* Two dots on one line for each row, joined by a bar the length of the gap between the two series, which is written on the right.
   options: max, ticks, tick, format */
export function dumbbellChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, legend: true, gap: true }, (svg, w, activate) => {
    const [a, b] = series, narrow = w < 520, h = narrow ? 54 : 38, top = 24, gapWidth = 64, left = narrow ? 8 : Math.min(220, w * 0.32), right = w - gapWidth - 10;
    const x = (v) => left + (Math.max(0, Math.min(o.max, v)) / o.max) * (right - left), bottom = top + rows.length * h;
    for (const t of o.ticks) {
      draw(svg, "line", { class: t === o.ticks[0] ? "axis" : "gridline", x1: x(t), x2: x(t), y1: top - 4, y2: bottom });
      draw(svg, "text", { x: x(t), y: top - 10, class: "tick", "text-anchor": "middle" }, o.tick(t));
    }
    draw(svg, "text", { x: w, y: top - 10, class: "tick", "text-anchor": "end" }, "Gap");
    const targets = rows.map((r, i) => {
      const y = top + i * h, g = draw(svg, "g"), va = r.values[a.key].estimate, vb = r.values[b.key].estimate, cy = narrow ? y + 38 : y + h / 2;
      const lo = x(Math.min(va, vb)), hi = x(Math.max(va, vb));
      draw(g, "rect", { class: "hover", x: -8, y, width: w + 16, height: h, rx: 10 });
      draw(g, "text", { x: 0, y: narrow ? y + 18 : cy + 5, class: "strong" }, r.label);
      widen(draw(g, "rect", { class: "link", x: lo, y: cy - 2, width: Math.max(0, hi - lo), height: 4, rx: 2 }), r.label, Math.max(0, hi - lo), right - left, i * 40);
      for (const [s, v] of [[b, vb], [a, va]]) pop(draw(draw(g, "g", { class: s.key }), "circle", { class: "mark", cx: x(v), cy, r: 7 }), i * 40 + 250);
      fade(draw(g, "text", { x: w, y: cy + 5, class: "strong num", "text-anchor": "end" }, signed(va - vb, 0)), i * 40 + 400);
      onPoint(draw(g, "rect", { x: 0, y, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, bottom + 4);
    return targets;
  });
}

/* Two sets of bars back to back from a middle column of labels: the first series grows to the left, the second to the right.
   The gap between them is written under each label. options: max, format */
export function butterflyChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, legend: true, gap: true }, (svg, w, activate) => {
    const [a, b] = series, narrow = w < 560, mid = narrow ? 16 : 200, half = (w - mid) / 2, room = half - 58, h = narrow ? 56 : 46, thick = 20;
    const fill = gradients(svg, [a.key, b.key], "bar", true), ends = [half, half + mid];
    const targets = rows.map((r, i) => {
      const y = i * h, g = draw(svg, "g"), cy = narrow ? y + 36 : y + h / 2;
      draw(g, "rect", { class: "hover", x: -8, y: y + 1, width: w + 16, height: h - 2, rx: 10 });
      if (narrow) draw(g, "text", { x: w / 2, y: y + 16, class: "strong", "text-anchor": "middle" }, `${r.label}  ${signed(r.values[a.key].estimate - r.values[b.key].estimate, 0)}`);
      else {
        draw(g, "text", { x: w / 2, y: cy - 2, class: "strong", "text-anchor": "middle" }, r.label);
        draw(g, "text", { x: w / 2, y: cy + 14, class: "tick", "text-anchor": "middle" }, `${signed(r.values[a.key].estimate - r.values[b.key].estimate, 0)} points`);
      }
      [a, b].forEach((s, k) => {
        const v = r.values[s.key].estimate, width = Math.max(3, (Math.min(o.max, v) / o.max) * room), start = k ? ends[1] : ends[0], x = k ? start : start - width;
        move(draw(g, "rect", { fill: fill[s.key], x, y: cy - thick / 2, width, height: thick, rx: 6 }), { x: [`${start}px`, `${x}px`], width: ["0px", `${width}px`] }, { delay: i * 70 + k * 40, duration: 900 });
        fade(draw(g, "text", { x: k ? x + width + 8 : x - 8, y: cy + 5, class: "strong num", "text-anchor": k ? "start" : "end" }, o.format(v)), i * 70 + 450);
      });
      onPoint(draw(g, "rect", { x: 0, y, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, rows.length * h);
    return targets;
  });
}

const stepOf = (v, start, width) => Math.max(1, Math.min(5, Math.floor((v - start) / width) + 1));

/* Table with cells coloured in five steps of 20 points. rows: [{label, side, values}]; series: [{key, name, short}] are the columns. options: side (heading) */
export function cohortChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, scroll: true }, (svg, room, activate) => {
    const names = room < 560 ? 118 : 200, left = names + 62, cell = Math.max(66, (room - left) / series.length), w = left + cell * series.length, h = 40, top = 44;
    svg.style.width = w > room + 1 ? `${w}px` : "";
    draw(svg, "text", { x: 0, y: 32 }, o.first);
    draw(svg, "text", { x: left - 14, y: 32, "text-anchor": "end" }, o.side);
    series.forEach((s, k) => { const two = s.short.includes(" ") && s.short.length * 6.6 > cell; label(svg, s.short, left + cell * (k + 0.5), two ? 17 : 32, cell, { "text-anchor": "middle" }); });
    let y = top;
    const targets = rows.map((r, i) => {
      const g = draw(svg, "g");
      label(g, r.label, 0, r.label.length * 6.6 > names ? y + 17 : y + 25, names, { class: "strong" });
      draw(g, "text", { x: left - 14, y: y + 25, class: "num", "text-anchor": "end" }, r.side);
      series.forEach((s, k) => {
        const v = r.values[s.key].estimate, c = draw(g, "g", { class: `cell h${stepOf(v, 0, 20)}` });
        draw(c, "rect", { x: left + cell * k + 1, y: y + 1, width: cell - 2, height: h - 2, rx: 3 });
        draw(c, "text", { x: left + cell * (k + 0.5), y: y + 25, "text-anchor": "middle" }, `${Math.round(v)}%`);
        pop(c, (i + k) * 35);
      });
      onPoint(draw(g, "rect", { x: 0, y, width: w, height: h, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      y += h + (i === 0 && o.lead ? 10 : 0);
      return g;
    });
    size(svg, w, y + 2);
    return targets;
  });
}

const mapShades = new WeakMap();

/* outline: {width, height, shapes}; rows carry `code`. Five equal steps cover the range of the values shown. */
export function mapChart(host, rows, series, outline, o) {
  const values = rows.map((r) => r.values[series[0].key].estimate), low = Math.min(...values), high = Math.max(...values);
  const width = [1, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20].find((s) => Math.floor(low / s) * s + 5 * s >= high), start = Math.floor(low / width) * width;
  const steps = [0, 1, 2, 3, 4].map((i) => ({ key: `s${i + 1}`, name: `${start + i * width}–${start + (i + 1) * width}%` }));
  const paths = new Map(outline.shapes.map((s) => [s.code, s.path]));
  const shades = new Map(mapShades.get(host));
  mapShades.set(host, shades);
  let hovered, chosen = [];
  const onActive = (i) => hovered?.setAttribute("d", i < 0 ? "" : paths.get(rows[i].code));
  const onSelect = (i) => { chosen.forEach((p) => p.setAttribute("d", paths.get(rows[i].code))); o.onSelect(rows[i].code); };
  mount(host, rows, series, { ...o, onActive, onSelect, legendItems: steps }, (svg, w, activate) => {
    svg.setAttribute("viewBox", `-4 -4 ${outline.width + 8} ${outline.height + 8}`);
    svg.setAttribute("height", Math.min(680, (w * outline.height) / outline.width));
    const targets = rows.map((r, i) => {
      const p = draw(svg, "path", { class: `county s${stepOf(r.values[series[0].key].estimate, start, width)}`, d: paths.get(r.code) });
      const now = `var(--s${stepOf(r.values[series[0].key].estimate, start, width)})`, old = shades.get(r.code);
      shades.set(r.code, now);
      if (old) move(p, { fill: [old, now] }, { duration: 600 });
      else fade(p, i * 12);
      p.addEventListener("pointermove", (e) => activate(i, e.clientX, e.clientY));
      p.addEventListener("click", (e) => { activate(i, e.clientX, e.clientY); onSelect(i); });
      return p;
    });
    chosen = ["halo", "chosen"].map((c) => draw(svg, "path", { class: c, d: paths.get(o.selected) || "" }));
    hovered = draw(svg, "path", { class: "hovered", d: "" });
    return targets;
  });
}

/* Uncovers a pie clockwise from the top. The mask is taken away at the end. */
function sweep(svg, wheel, cx, cy, R, delay) {
  const id = `sweep-${++ids}`, r = (R + 6) / 2, around = 2 * Math.PI * r;
  const mask = draw(svg, "mask", { id, maskUnits: "userSpaceOnUse", x: cx - 2 * r, y: cy - 2 * r, width: 4 * r, height: 4 * r });
  const circle = draw(mask, "circle", { cx, cy, r, fill: "none", stroke: "#fff", "stroke-width": 2 * r, transform: `rotate(-90 ${cx} ${cy})` });
  const a = move(circle, { strokeDasharray: [`0 ${around}`, `${around} ${around}`] }, { delay, duration: 1100 });
  if (!a) return mask.remove();
  wheel.setAttribute("mask", `url(#${id})`);
  a.onfinish = () => { wheel.removeAttribute("mask"); mask.remove(); };
}

/* One pie for each row. The slices are the series, in order, clockwise from the top, and add up to 100.
   options: centre (key of the series written in the middle, which makes a ring) */
export function pieChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, legend: true }, (svg, w, activate) => {
    const across = rows.length > 2 ? Math.max(1, Math.min(rows.length, Math.floor(w / 168))) : w / rows.length < 190 ? 1 : rows.length, slot = w / across;
    const R = Math.min(rows.length > 2 ? 76 : 104, slot / 2 - 44), block = 2 * R + (rows.length > 1 ? 88 : 48);
    const targets = rows.map((r, i) => {
      const cx = slot * ((i % across) + 0.5), y0 = Math.floor(i / across) * block, cy = y0 + R + 24;
      const at = (turn, radius) => [cx + radius * Math.sin(2 * Math.PI * turn), cy - radius * Math.cos(2 * Math.PI * turn)];
      const g = draw(svg, "g", { class: "pie" });
      const total = series.reduce((sum, s) => sum + r.values[s.key].estimate, 0);
      const wheel = draw(g, "g");
      sweep(svg, wheel, cx, cy, R, i * 90);
      let turn = 0;
      for (const s of series) {
        const part = r.values[s.key].estimate / total, [x1, y1] = at(turn, R), [x2, y2] = at(turn + part, R), [tx, ty] = at(turn + part / 2, R + 12), side = tx - cx;
        draw(draw(wheel, "g", { class: s.key }), "path", { class: "slice", d: `M${cx} ${cy}L${x1} ${y1}A${R} ${R} 0 ${part > 0.5 ? 1 : 0} 1 ${x2} ${y2}Z` });
        if (part >= (o.smallest || 0)) fade(draw(g, "text", { x: tx, y: ty + 5 + (6 * (ty - cy)) / R, class: "strong num", "text-anchor": Math.abs(side) < R / 3 ? "middle" : side > 0 ? "start" : "end" }, o.format(r.values[s.key].estimate)), i * 90 + 250 + turn * 450);
        turn += part;
      }
      if (o.centre) {
        const [key, name] = o.centre(r);
        draw(g, "circle", { class: "hole", cx, cy, r: R * 0.64 });
        draw(g, "text", { x: cx, y: cy + 5, class: R < 60 ? "strong num" : "big", "text-anchor": "middle" }, o.format(r.values[key].estimate));
        draw(g, "text", { x: cx, y: cy + 21, class: "tick", "text-anchor": "middle" }, name);
      }
      if (rows.length > 1) label(g, r.label, cx, cy + R + 44, slot, { class: "group", "text-anchor": "middle" });
      onPoint(draw(g, "circle", { cx, cy, r: R + 28, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, Math.ceil(rows.length / across) * block);
    return targets;
  });
}

/* One ring for each row, filled up to its single value in percent. With `small`, rings wrap onto rows and carry their 95% range. */
export function donutChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, oneValue: true }, (svg, w, activate) => {
    const across = o.small ? Math.min(rows.length, Math.max(2, Math.floor(w / 140))) : rows.length, slot = w / across, R = Math.min(o.small ? 42 : 66, slot / 2 - 12), block = 2 * R + (o.small ? 86 : 48);
    const targets = rows.map((r, i) => {
      const cx = slot * ((i % across) + 0.5), top = Math.floor(i / across) * block, cy = top + R + 12, [key, v] = Object.entries(r.values)[0], around = 2 * Math.PI * R;
      const g = draw(svg, "g", { class: `ring ${key}${o.small ? " small-ring" : ""}` });
      draw(g, "circle", { class: "track", cx, cy, r: R });
      if (v.estimate > 0) turn(draw(g, "circle", { class: "arc", cx, cy, r: R, transform: `rotate(-90 ${cx} ${cy})`, "stroke-dasharray": `${(around * v.estimate) / 100} ${around}` }), `ring ${i}`, v.estimate / 100, around, i * 80);
      fade(draw(g, "text", { x: cx, y: cy + 7, class: "big", "text-anchor": "middle" }, o.format(v.estimate)), i * 80 + 200);
      if (o.small) {
        draw(g, "text", { x: cx, y: cy + R + 28, class: "group", "text-anchor": "middle" }, r.label);
        draw(g, "text", { x: cx, y: cy + R + 46, class: "tick", "text-anchor": "middle" }, `${o.format(v.ci_low)} to ${o.format(v.ci_high)}`);
      } else draw(g, "text", { x: cx, y: top + block - 6, class: "group", "text-anchor": "middle" }, r.label);
      onPoint(draw(g, "rect", { x: cx - slot / 2, y: top, width: slot, height: block, fill: "transparent" }), (e) => activate(i, e.clientX, e.clientY));
      return g;
    });
    size(svg, w, Math.ceil(rows.length / across) * block);
    return targets;
  });
}

/* One dot for each row: the first series is the horizontal value, the second the vertical one. options: x and y {max, ticks, label}, named (rows to label) */
export function scatterChart(host, rows, series, o) {
  mount(host, rows, series, { ...o, legend: false }, (svg, w, activate) => {
    const height = 360, left = 40, right = w - 12, top = 40, bottom = height - 48;
    const x = (v) => left + (v / o.x.max) * (right - left), y = (v) => bottom - (v / o.y.max) * (bottom - top);
    grid(svg, o.y.ticks, y, w, (t) => `${t}%`);
    for (const t of o.x.ticks) draw(svg, "text", { x: x(t), y: bottom + 20, "text-anchor": "middle" }, `${t}%`);
    draw(svg, "text", { x: 0, y: 12 }, o.y.label);
    draw(svg, "text", { x: (left + right) / 2, y: height - 6, "text-anchor": "middle" }, o.x.label);
    const dots = rows.map((r) => ({ cx: x(r.values[series[0].key].estimate), cy: y(r.values[series[1].key].estimate) }));
    const targets = dots.map((d) => draw(draw(svg, "g", { class: "non" }), "circle", { class: "dot", ...d, r: 6 }));
    targets.forEach((t, i) => pop(t, 500 * (dots[i].cx / w)));
    rows.forEach((r, i) => {
      if (!o.named.includes(r.label)) return;
      const end = dots[i].cx > w * 0.75;
      fade(draw(svg, "text", { x: dots[i].cx + (end ? -10 : 10), y: dots[i].cy + 5, class: "strong", "text-anchor": end ? "end" : "start" }, r.label), 700);
    });
    const hit = draw(svg, "rect", { x: left, y: top, width: right - left, height: bottom - top, fill: "transparent" });
    const nearest = (e) => {
      const box = svg.getBoundingClientRect(), far = (d) => Math.hypot(d.cx - e.clientX + box.left, d.cy - e.clientY + box.top);
      activate(dots.reduce((best, d, i) => (far(d) < far(dots[best]) ? i : best), 0), e.clientX, e.clientY);
    };
    for (const type of ["pointermove", "pointerdown"]) hit.addEventListener(type, nearest);
    svg.setAttribute("viewBox", `0 0 ${w} ${height}`);
    svg.setAttribute("height", height);
    return targets;
  });
}

/* Ten people per row, filled up to the percentage. rows: [{label, key, value}] */
export function pictogram(host, rows, format, label) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 330 ${rows.length * 74}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `${label}: ${rows.map((r) => `${r.label} ${format(r.value)}`).join(", ")}`);
  const { play } = perform(null, true, () => rows.forEach((r, i) => {
    const g = draw(svg, "g", { class: r.key, transform: `translate(0 ${i * 74})` }), id = `people-${++ids}`;
    draw(g, "text", { x: 0, y: 14, class: "strong" }, r.label);
    draw(g, "text", { x: 330, y: 14, class: "strong num", "text-anchor": "end" }, format(r.value));
    const person = Array.from({ length: 10 }, (_, k) => {
      const x = k * 33 + 6;
      return `M${x + 10} 24a5.5 5.5 0 1 1 0 11a5.5 5.5 0 1 1 0 -11zM${x + 10} 37c6 0 9 3.5 9 8.500v11a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-11c0 -5 3 -8.5 9 -8.500z`;
    }).join("");
    const clip = draw(draw(g, "clipPath", { id }), "rect", { x: 0, y: 20, height: 44 });
    // each person covers 18 units that start 7 units into a 33-unit slot
    const tenths = r.value / 10, whole = Math.floor(tenths);
    const filled = whole * 33 + (tenths > whole ? 7 + (tenths - whole) * 18 : 0);
    clip.setAttribute("width", filled);
    move(clip, { width: ["0px", `${filled}px`] }, { delay: i * 120, duration: 1100 });
    draw(g, "path", { d: person, class: "people" });
    draw(g, "path", { d: person, class: "bar", "clip-path": `url(#${id})` });
  }));
  host.replaceChildren(svg);
  if (play) whenSeen(svg, play);
  host.classList.remove("loading");
}
