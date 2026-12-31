/* Search over the whole dashboard, after Apple's guidance for search fields: a magnifying glass, a short placeholder, results while
   the reader types, suggestions before that, a clear button, and Cancel where the field fills the screen.
   The list of what can be found comes from the server once, on first use. The search itself runs here, so nothing typed leaves the browser. */
import { el } from "./charts.js";
import { language, t } from "./reading.js";

const say = (english, kiswahili) => (language === "sw" ? kiswahili : english);
const GROUPS = { page: "Pages", card: "Charts and sections", service: "Services", county: "Counties" };
const SUGGESTED = say(["Nairobi", "Smartphone", "Mobile money", "Education", "False alarms"], ["Nairobi", "Simu janja", "Pesa kwa simu", "Elimu", "Umri"]);
/* Everyday words for what the pages call something else */
const ALSO = {
  mpesa: "mobile money", cellphone: "phone", loan: "credit", loans: "credit", borrowing: "credit", blind: "sensory", vision: "sensory", deaf: "sensory", hearing: "sensory",
  wheelchair: "physical", walking: "physical", mental: "cognitive", memory: "cognitive", women: "gender", men: "gender", female: "gender", male: "gender", sex: "gender",
  bias: "fairness", fair: "fairness", ai: "model", algorithm: "model", accuracy: "precision", recall: "found", poverty: "wealth", poor: "wealth", income: "wealth", rich: "wealth",
  school: "education", schooling: "education", region: "county", location: "county", districts: "county", old: "age", elderly: "age", young: "age", youth: "age",
  definition: "about", dataset: "data", online: "internet", swagger: "api", endpoint: "api", endpoints: "api", threshold: "cut off", cutoff: "cut off", recommendations: "actions",
};

const plain = (text) => text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f’']/g, "").replace(/m-pesa/g, "mpesa").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const has = (text, word) => ` ${text}`.includes(` ${word}`); // the start of a word
const matches = (text, word) => has(text, word) || (ALSO[word] !== undefined && has(text, ALSO[word]));

/* Adds what is compared to each entry: English always, and Kiswahili when that is chosen. */
function prepare(entry) {
  const both = (text) => plain(language === "sw" ? `${t(text)} ${text}` : text);
  // actions are numbered on their page
  const title = t(entry.title.replace(/^\d+\. /, ""));
  return { ...entry, title, english: entry.title, name: both(entry.title.replace(/^\d+\. /, "")), place: both(`${entry.page} `) + " " + both(entry.section), body: entry.text.map(both) };
}

/* 0 is the best match and 3 the weakest; null is no match. Every word must be found somewhere. */
function rank(entry, query, words) {
  const named = words.filter((w) => matches(entry.name, w));
  if (named.length === words.length) return entry.name.startsWith(query) ? 0 : 1;
  if ((entry.kind === "county" || entry.kind === "service") && !named.length) return null; // "county" alone should not list all 47
  const rest = words.filter((w) => !named.includes(w));
  if (rest.every((w) => matches(entry.place, w))) return named.length ? 2 : 3;
  return rest.every((w) => matches(entry.place, w) || entry.body.some((b) => matches(b, w))) ? 3 : null;
}

function search(entries, typed) {
  const query = plain(typed), words = query.split(" ").filter(Boolean);
  if (!words.length) return [];
  const found = entries.map((entry) => ({ entry, score: rank(entry, query, words) })).filter((f) => f.score !== null).sort((a, b) => a.score - b.score);
  return Object.keys(GROUPS).map((kind) => ({ kind, results: found.filter((f) => f.entry.kind === kind).slice(0, 12) })).filter((g) => g.results.length)
    .sort((a, b) => a.results[0].score - b.results[0].score);
}

/* The title with the typed words in bold. It is already in the chosen language, so its parts must not be translated again. */
function marked(title, words) {
  const parts = title.split(/([\p{L}\p{N}]+)/u);
  return parts.filter(Boolean).map((part) => {
    const word = words.find((w) => plain(part).startsWith(w));
    return word ? [el("b", { textContent: part.slice(0, word.length) }), part.slice(word.length)] : [part];
  }).flat().filter(Boolean).map((part) => (typeof part === "string" ? document.createTextNode(part) : part));
}

/* The sentence that holds the words, when the title does not show why something was found. */
function excerpt(entry, words) {
  const count = (text) => words.filter((w) => matches(text, w)).length, best = (texts, read) => texts.reduce((a, b) => (count(read(b)) > count(read(a)) ? b : a));
  const at = entry.body.length ? best(entry.body.map((_, i) => i), (i) => entry.body[i]) : -1;
  if (at < 0 || !count(entry.body[at])) return "";
  const sentence = best(t(entry.text[at]).split(/(?<=[.?!])\s/), plain);
  if (sentence.length <= 110) return sentence;
  // a long sentence is cut around the word
  const pieces = sentence.split(" "), hit = Math.max(0, pieces.findIndex((p) => words.some((w) => plain(p).startsWith(w) || (ALSO[w] || "").startsWith(plain(p) || " ")))), from = Math.max(0, hit - 5);
  const part = pieces.slice(from).join(" ");
  return (from ? "…" : "") + (part.length > 100 ? `${part.slice(0, 98).replace(/\s\S*$/, "")}…` : part);
}

/* Brings the part named in the address into view and keeps it there while the charts above it load, then marks its card for a moment. */
function arrive() {
  const target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (!target) return;
  const place = () => target.scrollIntoView({ block: "start", behavior: "instant" });
  const card = target.closest(".card") || target;
  const watch = new ResizeObserver(place), signs = ["wheel", "touchstart", "pointerdown", "keydown"];
  const stop = () => { watch.disconnect(); signs.forEach((s) => removeEventListener(s, stop)); };
  watch.observe(document.getElementById("content"));
  signs.forEach((s) => addEventListener(s, stop, { passive: true }));
  setTimeout(stop, 2500);
  document.querySelectorAll(".arrived").forEach((n) => n.classList.remove("arrived"));
  card.classList.add("arrived");
  setTimeout(() => card.classList.remove("arrived"), 2600);
}

export function connectFinder() {
  const finder = document.querySelector(".finder"), input = finder.querySelector("input"), list = document.getElementById("finder-results"), live = document.getElementById("live");
  const [open, clear, cancel] = ["open", "clear", "cancel"].map((n) => finder.querySelector(`.finder-${n}`));
  const mac = /Mac|iPhone|iPad/.test(navigator.platform);
  let entries, options = [], active = -1, speaking;

  input.placeholder = t("Search");
  input.setAttribute("aria-label", t("Search the dashboard"));
  open.setAttribute("aria-label", t("Search the dashboard"));
  clear.setAttribute("aria-label", t("Clear search"));
  list.setAttribute("aria-label", t("Search results"));
  finder.querySelector("kbd").textContent = mac ? "⌘K" : "Ctrl K";

  const announce = (text) => { clearTimeout(speaking); speaking = setTimeout(() => { live.textContent = text; }, 600); };
  const load = async () => {
    entries ??= fetch(finder.dataset.index).then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.json(); }).then((d) => d.entries.map(prepare));
    try { return await entries; } catch (error) { entries = undefined; throw error; }
  };

  const choose = (i) => {
    options[active]?.setAttribute("aria-selected", "false");
    active = i;
    options[i]?.setAttribute("aria-selected", "true");
    options[i]?.scrollIntoView({ block: "nearest" });
    if (options[i]) input.setAttribute("aria-activedescendant", options[i].id); else input.removeAttribute("aria-activedescendant");
  };
  const option = (tag, props, ...children) => {
    const node = el(tag, { role: "option", id: `found-${options.length}`, tabIndex: -1, class: "found", "aria-selected": "false", ...props }, ...children);
    options.push(node);
    return node;
  };
  const group = (name, nodes) => {
    const box = el("div", { role: "group" }, el("p", { class: "finder-group", "aria-hidden": "true" }, name), ...nodes);
    box.setAttribute("aria-label", t(name));
    return box;
  };

  function suggest() {
    list.replaceChildren(group("Suggested", SUGGESTED.map((text) => {
      const node = option("div", {}, el("span", { class: "found-title" }, text));
      node.addEventListener("click", () => { input.value = text; input.focus(); update(); });
      return node;
    })));
  }

  async function update() {
    const typed = input.value, words = plain(typed).split(" ").filter(Boolean);
    clear.hidden = !typed;
    let groups = [];
    if (words.length) {
      try { groups = search(await load(), typed); } catch (error) {
        console.error(error);
        options = []; choose(-1);
        list.replaceChildren(el("p", { class: "finder-empty", role: "option", "aria-disabled": "true" }, "Search could not be loaded. Check the connection and try again."));
        return;
      }
      if (typed !== input.value) return; // something newer was typed while the list was loading
    }
    options = [];
    choose(-1);
    list.scrollTop = 0;
    if (!words.length) return suggest();
    if (!groups.length) {
      const text = say(`No results for “${typed.trim()}”`, `Hakuna matokeo ya “${typed.trim()}”`);
      list.replaceChildren(el("p", { class: "finder-empty", role: "option", "aria-disabled": "true" }, el("strong", {}, text), el("span", {}, "Check the spelling, or try a shorter word, a service or a county.")));
      return announce(text);
    }
    list.replaceChildren(...groups.map((g) => group(GROUPS[g.kind], g.results.map(({ entry, score }) => {
      const place = [entry.page, entry.section].filter(Boolean).map(t).join(" · "), why = entry.kind === "page" ? t(entry.text[0]) : score === 3 ? excerpt(entry, words) : "";
      return option("a", { href: entry.url, ...(entry.new_tab ? { target: "_blank", rel: "noopener" } : {}) },
        el("span", { class: "found-title" }, ...marked(entry.title, words), entry.new_tab ? el("span", { class: "visually-hidden" }, " (opens in a new tab)") : null),
        place ? el("span", { class: "found-place" }, place) : null, why ? el("span", { class: "found-place" }, why) : null);
    }))));
    if (options.length) choose(0);
    announce(say(`${options.length} ${options.length === 1 ? "result" : "results"}`, `Matokeo ${options.length}`));
  }

  const show = () => {
    if (finder.classList.contains("open")) return;
    finder.classList.add("open");
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
    open.setAttribute("aria-expanded", "true");
    load().catch(() => { /* reported when something is typed */ });
    update();
  };
  const hide = (back) => {
    const small = getComputedStyle(open).display !== "none";
    finder.classList.remove("open");
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    open.setAttribute("aria-expanded", "false");
    choose(-1);
    if (back) { if (small) open.focus(); else input.blur(); }
  };
  const start = () => { show(); input.focus(); input.select(); };

  open.addEventListener("click", start);
  input.addEventListener("focus", show);
  input.addEventListener("input", () => { show(); update(); });
  clear.addEventListener("click", () => { input.value = ""; input.focus(); update(); });
  cancel.addEventListener("click", () => { input.value = ""; hide(true); });
  list.addEventListener("mousedown", (e) => e.preventDefault()); // the field keeps the focus
  list.addEventListener("pointermove", (e) => { const i = options.indexOf(e.target.closest('[role="option"]')); if (i >= 0 && i !== active && e.pointerType === "mouse") { const top = list.scrollTop; choose(i); list.scrollTop = top; } });
  list.addEventListener("click", (e) => {
    const link = e.target.closest("a");
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey) return;
    hide(true);
    if (link.href === location.href) arrive(); // already at this address, so the browser would do nothing
  });
  input.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Escape") {
      e.preventDefault();
      if (input.value) { input.value = ""; update(); } else hide(true);
    } else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && options.length) {
      e.preventDefault();
      show();
      const step = e.key === "ArrowDown" ? 1 : -1;
      choose(active < 0 ? (step > 0 ? 0 : options.length - 1) : (active + step + options.length) % options.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (active >= 0) options[active].click();
    }
  });
  finder.addEventListener("focusout", (e) => { if (e.relatedTarget && !finder.contains(e.relatedTarget)) hide(false); });
  document.addEventListener("pointerdown", (e) => { if (finder.classList.contains("open") && !finder.contains(e.target)) hide(false); });
  document.addEventListener("keydown", (e) => {
    if (e.key.toLowerCase() !== "k" || !(mac ? e.metaKey : e.ctrlKey) || e.shiftKey || e.altKey || document.fullscreenElement) return;
    e.preventDefault();
    start();
  });

  addEventListener("hashchange", arrive);
  arrive();
}
