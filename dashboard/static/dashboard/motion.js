/* Movement in one place. Everything eases out softly, starts when it scrolls into view and only ever moves towards the finished
   drawing, so a chart is correct even if no animation runs. Nothing moves when the device asks for reduced motion. */

const EASE = "cubic-bezier(.32, .72, 0, 1)";
const calm = matchMedia("(prefers-reduced-motion: reduce)");

/* Calls `action` once, when the element first comes into view. A later call for the same element replaces the earlier one. */
const waiting = new WeakMap();
const viewport = new IntersectionObserver((entries) => {
  for (const e of entries) if (e.isIntersecting) {
    viewport.unobserve(e.target);
    waiting.get(e.target)?.();
    waiting.delete(e.target);
  }
}, { rootMargin: "0px 0px -40px" });
export function whenSeen(node, action) {
  waiting.set(node, action);
  viewport.unobserve(node);
  viewport.observe(node);
}

function animate(node, frames, { delay = 0, duration = 800 } = {}) {
  return calm.matches ? null : node.animate(frames, { delay, duration, easing: EASE, fill: "backwards" });
}

/* ---------- Charts ---------- */

let stage = null;

/* Runs one drawing. The movements it asks for are returned paused at their first frame. `before` holds the sizes of the last drawing,
   so that bars and lines move from their old value to the new one when a filter changes. */
export function perform(before, moving, drawing) {
  stage = { before: before || new Map(), after: new Map(), parts: moving && !calm.matches ? [] : null };
  const result = drawing(), { after, parts } = stage;
  stage = null;
  return { result, after, play: parts?.length ? () => parts.forEach((a) => a.play()) : null };
}

export function move(node, frames, options) {
  if (!stage?.parts) return null;
  const a = animate(node, frames, options);
  a.pause();
  stage.parts.push(a);
  return a;
}

/* Notes the size of a mark, and returns the size it had before. */
function recall(key, size) {
  const old = stage?.before.get(key);
  stage?.after.set(key, size);
  return old;
}

const wait = (old, delay) => ({ delay: old == null ? delay : 0, duration: old == null ? 900 : 650 });

export function widen(node, key, width, room, delay = 0) {
  const old = recall(key, width / room);
  move(node, { width: [`${(old || 0) * room}px`, `${width}px`] }, wait(old, delay));
}

export function raise(node, key, height, room, delay = 0) {
  const old = recall(key, height / room);
  node.classList.add("from-bottom");
  move(node, { transform: [`scaleY(${((old || 0) * room) / height})`, "scaleY(1)"] }, wait(old, delay));
}

export function turn(node, key, part, around, delay = 0) {
  const old = recall(key, part);
  move(node, { strokeDasharray: [`${(old || 0) * around} ${around}`, `${part * around} ${around}`] }, { ...wait(old, delay), duration: 1100 });
}

/* A line and its area: drawn from left to right at first, and bent into the new shape afterwards. */
export function trace(group, key, w, paths, dots = []) {
  const now = { w, paths: paths.map((p) => p.getAttribute("d")), dots: dots.map((c) => c.getAttribute("cy")) }, old = recall(key, now);
  if (old && old.w === w && old.dots.length === now.dots.length && old.paths.length === now.paths.length) {
    paths.forEach((p, i) => move(p, { d: [`path("${old.paths[i]}")`, `path("${now.paths[i]}")`] }, { duration: 650 }));
    dots.forEach((c, i) => move(c, { cy: [`${old.dots[i]}px`, `${now.dots[i]}px`] }, { duration: 650 }));
  } else move(group, { clipPath: ["inset(-30px 100% -30px -30px)", "inset(-30px -30px -30px -30px)"] }, { duration: 1300 });
}

/* An estimate and its range: both leave the point `start` together and spread to their places, or glide there from the last ones.
   `now` is {at, low, high} in pixels. A `text` given here travels with the dot. */
export function spread(key, now, start, delay, { dot, range, text }) {
  const old = recall(key, now), from = old || { at: start, low: start, high: start }, time = wait(old, delay);
  move(range, { x: [`${from.low}px`, `${now.low}px`], width: [`${from.high - from.low}px`, `${now.high - now.low}px`] }, time);
  move(dot, { cx: [`${from.at}px`, `${now.at}px`] }, time);
  if (text) move(text, { transform: [`translateX(${from.at - now.at}px)`, "none"], ...(old ? {} : { opacity: [0, 1] }) }, time);
}

export const fade = (node, delay = 0) => move(node, { opacity: [0, 1] }, { delay, duration: 500 });

export function pop(node, delay = 0) {
  node.classList.add("from-centre");
  move(node, { opacity: [0, 1], transform: ["scale(.7)", "scale(1)"] }, { delay, duration: 550 });
}

/* ---------- Page ---------- */

export const appear = (node, delay = 0) => animate(node, { opacity: [0, 1], transform: ["translateY(14px)", "none"] }, { delay, duration: 700 });

/* Large figures come into focus, as numbers do on Apple's platforms. */
export const focusIn = (node) => animate(node, { opacity: [0, 1], filter: ["blur(8px)", "blur(0)"], transform: ["translateY(.35em)", "none"] }, { duration: 650 });

/* Parts of the page below the first screen rise softly as they are reached. */
export function revealOnScroll(nodes) {
  for (const node of nodes) {
    if (calm.matches || node.getBoundingClientRect().top < innerHeight) continue;
    const a = appear(node);
    a.pause();
    whenSeen(node, () => a.play());
  }
}

/* Charts side by side line up at the bottom of their cards. While a table is open in one card, the charts beside it stay
   where they are, so that the extra space appears below them. */
const HELD = ":is(.two > .card > .chart:last-child, .grid > .kpi > .stat)";
const beside = (node) => [...(node.closest(".grid")?.querySelectorAll(HELD) ?? [])];
const tableOpen = (charts) => charts.some((c) => c.querySelector('.toggle[aria-expanded="true"]'));
function hold(charts) {
  if (tableOpen(charts)) return; // already held
  const tops = charts.map((c) => getComputedStyle(c).marginTop);
  charts.forEach((c, i) => c.style.setProperty("--held", tops[i]));
}
const release = (charts) => { if (!tableOpen(charts)) charts.forEach((c) => c.style.removeProperty("--held")); };
let width = innerWidth;
addEventListener("resize", () => { // the old positions no longer fit a new width
  if (innerWidth === width) return;
  width = innerWidth;
  document.querySelectorAll(HELD).forEach((c) => { if (c.style.getPropertyValue("--held")) c.style.setProperty("--held", "0px"); });
});

/* Opens or closes a part of a card. */
export function expand(node, open) {
  const charts = beside(node);
  if (open) hold(charts);
  node.getAnimations().forEach((a) => a.cancel());
  if (open) node.hidden = false;
  const height = `${node.scrollHeight}px`, frames = [{ height: "0px", opacity: 0, overflow: "hidden" }, { height, opacity: 1, overflow: "hidden" }];
  const a = animate(node, open ? frames : frames.reverse(), { duration: 450 });
  if (open) return;
  const closed = () => { node.hidden = true; release(charts); };
  if (a) a.onfinish = closed;
  else setTimeout(closed); // after the button has changed
}

/* The white thumb of a segmented control slides to the chosen segment. */
export function slidingThumb(control) {
  const thumb = document.createElement("i");
  thumb.className = "thumb";
  control.querySelector("legend").after(thumb);
  const place = () => {
    const label = control.querySelector("input:checked")?.parentElement;
    if (!label?.offsetWidth) return;
    thumb.style.width = `${label.offsetWidth}px`;
    thumb.style.transform = `translateX(${label.offsetLeft}px)`;
    if (!control.classList.contains("slides")) { control.classList.add("slides"); thumb.getBoundingClientRect(); thumb.classList.add("ready"); }
  };
  control.addEventListener("change", place);
  new ResizeObserver(place).observe(control);
  // the appearance can also change with the device setting
  if (control.classList.contains("theme")) new MutationObserver(place).observe(document.documentElement, { attributeFilter: ["data-theme"] });
}

export const finishAll = (root = document) => root.getAnimations({ subtree: true }).forEach((a) => { if (a.effect.getComputedTiming().endTime !== Infinity) a.finish(); });
addEventListener("beforeprint", () => finishAll());
