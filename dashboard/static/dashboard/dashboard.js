/* Fills the pages from the REST API. Every number on screen comes from a response; none is written here. */
import { butterflyChart, cohortChart, columnChart, donutChart, dumbbellChart, el, forestChart, lineChart, mapChart, pictogram, pieChart, pushChart, rankChart, rowChart, scaleChart, scatterChart, skylineChart, sparkChart } from "./charts.js";
import { appear, focusIn, revealOnScroll, slidingThumb } from "./motion.js";
import { connectReading, language, t } from "./reading.js";
import { connectTitle } from "./title.js";
import { connectFinder } from "./finder.js";

connectReading();
connectTitle();
connectFinder();

document.querySelectorAll(".segmented").forEach(slidingThumb);
revealOnScroll(document.querySelectorAll("main .card, main .list, h2.section, .section-row, .section-text, .tile-note"));

const API = document.body.dataset.api;
const $ = (id) => document.getElementById(id);
/* A sentence that a script writes: English, or Kiswahili when that is chosen. */
const say = (english, kiswahili) => (language === "sw" ? kiswahili : english);
const pct = (v) => `${v.toFixed(1)}%`;
const share = (v) => `${Math.round(v * 100)}%`;
const whole = (v) => `${Math.round(v)}%`;
const ratio = (v) => v.toFixed(2);
const count = (v) => v.toLocaleString("en-GB");
const PWD = { key: "pwd", name: "Persons with disabilities", short: "With disabilities" };
const NON = { key: "non", name: "Without disabilities" };
const BOTH = [PWD, NON];
const ALL = [{ key: "non", name: "All adults" }];
const pair = (r) => ({ pwd: r.persons_with_disabilities, non: r.without_disabilities });
const TESTED = "The last line in each cell is the number of people in the survey that the model was tested on. These results are not weighted.";
const EXCLUDED = { digital: "digitally excluded", financial: "financially excluded" }, EXCLUDED_SW = { digital: "waliotengwa kidijitali", financial: "waliotengwa kifedha" };

/* ---------- Loading ---------- */

const cache = new Map();
function get(path, params = {}) {
  const query = new URLSearchParams(params).toString();
  const url = `${API}${path}/${query ? `?${query}` : ""}`;
  if (!cache.has(url)) {
    const request = fetch(url).then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.json(); });
    request.catch(() => cache.delete(url));
    cache.set(url, request);
  }
  return cache.get(url);
}

/* Shows a placeholder on first load, dims the old chart on later loads, and offers a retry if the API fails.
   A newer load of the same area always wins over a slower, older one. */
const latest = new Map();
async function load(ids, request, show) {
  const areas = ids.map($);
  const token = {};
  ids.forEach((id) => latest.set(id, token));
  for (const a of areas) {
    if (a.childElementCount && !a.querySelector(":scope > .message")) a.classList.add("loading");
    else a.replaceChildren(el("div", { class: "skeleton" }));
  }
  const current = () => latest.get(ids[0]) === token;
  try {
    const data = await request();
    if (current()) { areas.forEach((a) => a.classList.remove("loading")); show(data); }
  } catch (error) {
    if (!current()) return;
    console.error(error);
    for (const a of areas) {
      a.classList.remove("loading");
      const retry = el("button", { type: "button", class: "plain" }, "Try again");
      retry.addEventListener("click", () => load(ids, request, show));
      a.replaceChildren(el("div", { class: "message" }, el("p", {}, "These results could not be loaded."), retry));
    }
  }
}

/* Filters are kept in the address so that a view can be bookmarked or shared. */
function filters(names, onChange) {
  const address = new URLSearchParams(location.search);
  const state = {};
  for (const name of names) {
    const inputs = [...document.querySelectorAll(`[name="${name}"]`)];
    const isSelect = inputs[0].tagName === "SELECT";
    const wanted = address.get(name);
    if (isSelect) {
      if ([...inputs[0].options].some((o) => o.value === wanted)) inputs[0].value = wanted;
      state[name] = inputs[0].value;
    } else {
      const match = inputs.find((i) => i.value === wanted);
      if (match) match.checked = true;
      state[name] = inputs.find((i) => i.checked).value;
    }
    inputs.forEach((i) => i.addEventListener("change", () => {
      state[name] = i.value;
      const next = new URLSearchParams(location.search);
      next.set(name, i.value);
      history.replaceState(null, "", `?${next}`);
      onChange(state, name);
    }));
  }
  document.querySelector(".toolbar")?.addEventListener("submit", (e) => e.preventDefault());
  onChange(state);
}

/* Large figure with a simple chart below it. `show` draws the chart into the element it is given. */
function stat(host, value, unit, show, change) {
  const chart = el("div", { class: "chart" });
  host.replaceChildren(el("p", { class: "value" }, value, change ? el("span", { class: change.startsWith("+") || change.includes("above") ? "change worse" : "change" }, change) : null), el("p", { class: "unit" }, unit), chart);
  focusIn(host.firstChild);
  show(chart);
}

/* ---------- Charts used on more than one page ---------- */

/* Colours of the categories in each composition: distinct hues for kinds, light to dark for levels. */
const SLICES = {
  types: ["c1", "c2", "c3", "c4"], overlap: ["c4", "c3", "c2", "rest"],
  digital_level: ["s2", "s4", "s5"], access: ["s2", "s4", "s5"], education: ["s2", "s3", "s4", "s5"],
};

/* Draws parts of a whole for the main groups or, with types: true, for the types of disability. */
function compositionChart(id, name, types = false) {
  load([id], () => get("composition"), (d) => {
    const c = d.compositions[name], keys = SLICES[name], main = ["all", "pwd", "non"];
    const series = c.categories.map((x, i) => ({ key: keys[i], name: x.label }));
    const rows = c.groups.filter((g) => main.includes(g.code) !== types)
      .map((g) => ({ label: g.label, note: `${count(g.n)} people`, values: Object.fromEntries(c.categories.map((x, i) => [keys[i], g.shares[x.code]])) }));
    const last = c.categories.at(-1);
    pieChart($(id), rows, series, { format: types ? whole : pct, label: types ? `${c.label} by type of disability` : c.label, centre: types ? () => [keys.at(-1), last.label.split(" ")[0].toLowerCase()] : null });
  });
}

/* The same shares as side-by-side columns: one group of columns for each category. */
function compositionColumns(id, name) {
  load([id], () => get("composition"), (d) => {
    const c = d.compositions[name], [pwd, non] = ["pwd", "non"].map((code) => c.groups.find((g) => g.code === code));
    columnChart($(id), c.categories.map((x) => ({ label: x.label, values: { pwd: pwd.shares[x.code], non: non.shares[x.code] } })), BOTH,
      { max: 100, ticks: [0, 25, 50, 75, 100], format: whole, tick: whole, values: true, gap: true, first: "Category", label: c.label });
  });
}

const BARS = { max: 100, format: pct, gap: true };

function typeChart(id, types, outcome) {
  const rows = types.map((t) => ({ label: t.type, note: `${count(t.n)} people`,
    values: { [t.type === "No disability" ? "non" : "pwd"]: t[`${outcome}ly_excluded_percent`] } }));
  rowChart($(id), rows, BOTH, { ...BARS, oneValue: true, legend: false, first: "Type",
    label: `Share ${EXCLUDED[outcome]} by type of disability` });
}

const fourTicks = (max) => [0, max / 4, max / 2, (3 * max) / 4, max].filter(Number.isInteger);

function breakdownChart(id, outcome, by, drawChart = lineChart) {
  load([id], () => get("breakdown", { outcome, by }), (d) => {
    const max = outcome === "digital" ? 100 : 50;
    drawChart($(id), d.categories.map((c) => ({ label: c.category, values: pair(c) })), BOTH, { max, ticks: fourTicks(max), format: pct, tick: whole, gap: true,
      first: by[0].toUpperCase() + by.slice(1), label: `Share ${EXCLUDED[outcome]} by ${by}` });
  });
}

const SERVICE_GROUPS = { digital: "Digital access and use", digital_finance: "Mobile financial services", financial: "Formal financial services" };
const servicesFor = (list, outcome) => list.filter((i) => (outcome === "digital" ? ["digital"] : ["digital_finance", "financial"]).includes(i.group));

function servicesChart(id, outcome) {
  load([id], () => get("indicators"), (d) => {
    const rows = servicesFor(d.indicators, outcome).map((i) => ({ label: i.label, group: outcome === "digital" ? undefined : SERVICE_GROUPS[i.group], values: pair(i) }));
    rowChart($(id), rows, BOTH, { ...BARS, first: "Service", label: "Use of services by disability status" });
  });
}

function distributionChart(id, outcome) {
  load([id], () => get("distribution", { outcome }), (d) => {
    const max = outcome === "digital" ? 40 : 60;
    columnChart($(id), d.scores.map((s) => ({ label: String(s.score), values: pair(s) })), BOTH, { max, ticks: fourTicks(max), format: pct, tick: whole, gap: true,
      first: "Score", label: `Share of people at each ${outcome} score` });
  });
}

function linkChart(id) {
  load([id], () => get("index-link"), (d) => {
    lineChart($(id), d.scores.map((s) => ({ label: String(s.digital_index), values: pair(s) })), BOTH,
      { max: 4, ticks: [0, 1, 2, 3, 4], format: (v) => v.toFixed(1), tick: String, first: "Digital score", axis: "Digital score", label: "Average financial score by digital score" });
  });
}

/* ---------- Pages ---------- */

function overview() {
  load(["digital", "financial", "share", "people", "sample"], () => Promise.all([get("summary"), get("composition"), get("prevalence"),
    ...["digital", "financial"].map((outcome) => get("breakdown", { outcome, by: "age" }))]), ([d, parts, ages, digital, financial]) => {
    const ends = ["Age 18–25", "Over 55"], byAge = (b) => b.categories.map((c) => ({ label: `Age ${c.category.toLowerCase()}`, values: pair(c) }));
    const bare = (r) => ({ ...r, label: r.label.replace(/^Age (.)/, (_, c) => c.toUpperCase()) }); // the column is already headed Age
    for (const [outcome, rows, max] of [["digital", byAge(digital), 100], ["financial", byAge(financial), 45]]) {
      const v = pair(d[`${outcome}ly_excluded_percent`]), gap = `+${(v.pwd.estimate - v.non.estimate).toFixed(1)}`, [p, n] = [pct(v.pwd.estimate), pct(v.non.estimate)];
      const meaning = [el("strong", {}, say(`${gap} points`, `${gap} pointi`)), say(` is the difference between persons with disabilities (${p}) and people without disabilities (${n}).`, ` ni tofauti kati ya watu wenye ulemavu (${p}) na watu wasio na ulemavu (${n}).`)];
      stat($(outcome), pct(v.pwd.estimate), "of persons with disabilities", (chart) => sparkChart(chart, rows, [{ key: "pwd", name: EXCLUDED[outcome] }], { max, format: pct, ends, meaning, first: "Age", label: `Persons with disabilities ${EXCLUDED[outcome]}, by age`,
        table: { rows: [{ label: "All ages", values: v }, ...rows.map(bare)], series: BOTH } }),
        say(`${gap} points`, `${gap} pointi`));
    }
    const everyone = parts.compositions.disability.groups[0].shares.pwd, all = everyone.estimate;
    const shares = ages.ages.map((a) => ({ label: `Age ${a.age.toLowerCase()}`, note: `${count(a.n)} people`, values: { non: a } }));
    const oneIn = Math.round(100 / all), meaning = [el("strong", {}, say(`1 in ${oneIn}`, `1 kati ya ${oneIn}`)), say(` is another way to say ${pct(all)}: about one adult in every ${oneIn} has a disability.`, ` ni njia nyingine ya kusema ${pct(all)}: takriban mtu mzima mmoja kati ya ${oneIn} ana ulemavu.`)];
    stat($("share"), pct(all), "of all adults in Kenya", (chart) => sparkChart(chart, shares, [{ key: "non", name: "have a disability" }], { max: 20, format: pct, ends, meaning, first: "Age", label: "Share of adults with a disability, by age",
      table: { rows: [{ label: "All ages", values: { non: everyone } }, ...shares.map(bare)], series: [{ key: "non", name: "Adults with a disability" }] } }),
      say(`1 in ${oneIn}`, `1 kati ya ${oneIn}`));
    $("people").classList.add("people-chart");
    pictogram($("people"), ["digital", "financial"].flatMap((outcome) => {
      const v = pair(d[`${outcome}ly_excluded_percent`]), name = EXCLUDED[outcome][0].toUpperCase() + EXCLUDED[outcome].slice(1);
      return [{ label: `${name}, with disabilities`, key: "pwd", value: v.pwd.estimate }, { label: `${name}, without`, key: "non", value: v.non.estimate }];
    }), pct, "Share of each group who are excluded");
    const facts = [["Adults", d.sample.adults], ["Persons with disabilities", d.sample.persons_with_disabilities], ["Sampled areas", d.sample.enumeration_areas]];
    $("sample").replaceChildren(...facts.map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, count(v)))));
  });
  compositionChart("types", "types");
  compositionColumns("access", "access");
  compositionChart("overlap", "overlap");
  ladder();
  kenya();
  load(["types-digital", "types-financial"], () => get("disability-types"), (d) => {
    typeChart("types-digital", d.types, "digital");
    typeChart("types-financial", d.types, "financial");
  });
  load(["prevalence"], () => get("prevalence"), (d) => {
    columnChart($("prevalence"), d.ages.map((a) => ({ label: a.age, note: `${count(a.n)} people`, values: { pwd: a } })), [{ key: "pwd", name: "Has a disability" }],
      { max: 20, ticks: [0, 5, 10, 15, 20], format: pct, tick: whole, first: "Age", label: "Share of adults with a disability by age" });
  });
  breakdownChart("by-age", "digital", "age");
  breakdownChart("by-education", "digital", "education", columnChart);
  breakdownChart("by-wealth", "digital", "wealth");
  countyScatter();
  servicesChart("services", "digital");
  distributionChart("dist-digital", "digital");
  distributionChart("dist-financial", "financial");
  linkChart("link");
  load(["recall-type"], () => get("fairness", { outcome: "financial", model: "xgboost" }), (d) =>
    donutChart($("recall-type"), d.groups.filter((g) => g.family === "disability").map((g) => ({ label: { ...SHORT_TYPES, "All persons with disabilities": "All types", "No disability": "None" }[g.label] || g.label, note: `${count(g.excluded)} excluded people`,
      values: { [g.pwd_only ? "pwd" : "non"]: asPercent(g.recall) } })), BOTH, { small: true, note: TESTED, format: whole, first: "Type of disability", label: "Excluded people found by the model, by type of disability" }));
  load(["insights"], () => Promise.all([get("indicators"), get("counties", { outcome: "digital" }), get("factors", { outcome: "digital" }),
    get("fairness", { outcome: "financial", model: "xgboost" })]), ([services, counties, factors, fairness]) => {
    const gap = (i) => i.without_disabilities.estimate - i.persons_with_disabilities.estimate;
    const widest = services.indicators.filter((i) => i.group !== "summary").reduce((a, b) => (gap(b) > gap(a) ? b : a));
    const [high] = counties.counties, low = counties.counties.at(-1);
    const missed = fairness.groups.filter((g) => g.family === "disability").reduce((a, b) => (b.recall.estimate < a.recall.estimate ? b : a));
    const odds = factors.any_disability;
    const items = [
      ["inclusion/", say(`Widest gap: ${widest.label.toLowerCase()}`, `Pengo kubwa zaidi: ${t(widest.label).toLowerCase()}`), say(`${whole(widest.persons_with_disabilities.estimate)} of persons with disabilities, ${whole(widest.without_disabilities.estimate)} of others`, `${whole(widest.persons_with_disabilities.estimate)} ya watu wenye ulemavu, ${whole(widest.without_disabilities.estimate)} ya wengine`)],
      ["inclusion/#counties-title", say("Where people live matters", "Mahali watu wanapoishi ni muhimu"), say(`Digital exclusion ranges from ${whole(low.estimate)} in ${low.county} to ${whole(high.estimate)} in ${high.county}`, `Kutengwa kidijitali ni kati ya ${whole(low.estimate)} ${low.county} na ${whole(high.estimate)} ${high.county}`)],
      ["factors/", say(odds.ci_low > 1 ? "A digital gap remains after controls" : "The digital gap is uncertain after controls", odds.ci_low > 1 ? "Pengo la kidijitali hubaki hata watu wakiwa na hali sawa" : "Pengo la kidijitali halina uhakika watu wakiwa na hali sawa"),
        say(`Odds of digital exclusion are ${ratio(odds.estimate)} times those of similar people without disabilities`, `Uwezekano (odds) wa kutengwa kidijitali ni mara ${ratio(odds.estimate)} ya watu wanaofanana wasio na ulemavu`)],
      ["models/?outcome=financial", say(`The financial model misses many people: ${missed.label.toLowerCase()} disability`, `Mfano wa kifedha huwakosa watu wengi: ulemavu wa ${t(missed.label).toLowerCase()}`),
        say(`It finds ${share(missed.recall.estimate)} of financially excluded people in this group`, `Huwapata ${share(missed.recall.estimate)} ya watu waliotengwa kifedha katika kundi hili`)],
    ];
    $("insights").replaceChildren(...items.map(([href, title, detail]) =>
      el("li", {}, el("a", { href: new URL(href, new URL("../", new URL(API, location.href))).href }, el("div", {}, title, el("span", {}, detail))))));
  });
}

/* Each step of digital use, persons with disabilities to the left and others to the right. */
function ladder() {
  load(["ladder"], () => get("indicators"), (d) => {
    butterflyChart($("ladder"), servicesFor(d.indicators, "digital").map((i) => ({ label: SHORT_SERVICES[i.code] || i.label, note: i.label, values: pair(i) })), BOTH,
      { max: 100, format: whole, first: "Step", label: "Share of each group at each step of digital use" });
  });
}

/* Each dot is a county: do the two kinds of exclusion occur in the same places? */
function countyScatter() {
  load(["scatter"], () => get("county-measures"), (d) => {
    const x = "dig_excl", y = "fin_excl", rows = d.counties.map((c) => ({ label: c.county, note: `${count(c.n)} adults`, values: { [x]: c.values[x], [y]: c.values[y] } }));
    const by = (k) => [...rows].sort((a, b) => b.values[k].estimate - a.values[k].estimate);
    const named = [...new Set([by(x)[0], by(x).at(-1), ...by(y).slice(0, 3)].map((r) => r.label))];
    scatterChart($("scatter"), rows, [{ key: x, name: "Digitally excluded" }, { key: y, name: "Financially excluded" }], { format: pct, first: "County", named, label: "Digital and financial exclusion in each county",
      x: { max: 80, ticks: [0, 20, 40, 60, 80], label: "Digitally excluded" }, y: { max: 40, ticks: [0, 10, 20, 30, 40], label: "Financially excluded" } });
  });
}

/* Map with a choice of measure, and a profile of the selected county against the national figures or another county. */
function kenya() {
  const measure = $("measure"), county = $("county"), compare = $("compare");
  const COUNTY = { key: "place", name: "Selected county" }, NATIONAL = { key: "national", name: "Kenya" };
  load(["map", "profile", "others", "highest", "lowest"], () => Promise.all([get("county-measures"), get("map")]), ([d, outline]) => {
    const address = new URLSearchParams(location.search);
    const remember = (k, v) => { const p = new URLSearchParams(location.search); p.set(k, v); history.replaceState(null, "", `?${p}${location.hash}`); };
    const pick = (select, options, wanted) => { select.replaceChildren(...options.map(([v, l]) => el("option", { value: v }, l))); if (options.some(([v]) => String(v) === wanted)) select.value = wanted; };
    pick(measure, d.measures.map((m) => [m.code, m.label]), address.get("measure"));
    const highest = d.counties.reduce((a, b) => (b.values.dig_excl.estimate > a.values.dig_excl.estimate ? b : a));
    const byName = [...d.counties].sort((a, b) => a.county.localeCompare(b.county)).map((c) => [c.code, c.county]);
    pick(county, byName, address.get("county") || String(highest.code));
    pick(compare, [["kenya", "Kenya"], ...byName], address.get("compare"));
    $("map-source").textContent = `${outline.source}.`;

    const profile = () => {
      const c = d.counties.find((x) => String(x.code) === county.value), m = d.measures.find((x) => x.code === measure.value);
      // the comparison is the whole country, or another county drawn in the second colour
      const other = d.counties.find((x) => String(x.code) === compare.value), OTHER = other ? { key: "non", name: other.county } : NATIONAL;
      const against = (code) => (other ? other.values[code] : d.national[code]);
      const v = c.values[m.code], all = against(m.code), rank = d.counties.filter((x) => x.values[m.code].estimate > v.estimate).length + 1;
      const difference = v.ci_low > all.estimate ? "above" : v.ci_high < all.estimate ? "below" : "close to";
      $("county-name").textContent = c.county;
      $("county-text").textContent = v.estimate === 0
        ? say(`No one in the sample of ${count(c.n)} adults was in this group. That does not mean there is no one in the county.`, `Hakuna mtu katika sampuli ya watu wazima ${count(c.n)} aliyekuwa kwenye kundi hili. Hii haimaanishi kwamba hakuna mtu kama huyo katika kaunti.`)
        : say(`${m.label}: ${pct(v.estimate)}, ${difference} ${other ? `the figure for ${other.county}` : "the national figure"} of ${pct(all.estimate)}. Ranked ${rank} of ${d.counties.length}, from highest to lowest. Based on ${count(c.n)} adults.`,
          `${t(m.label)}: ${pct(v.estimate)}. ${other ? other.county : "Kenya nzima"}: ${pct(all.estimate)}. Nafasi ya ${rank} kati ya ${d.counties.length}, kutoka juu zaidi hadi chini zaidi. Kutokana na watu wazima ${count(c.n)}.`);
      donutChart($("profile"), [{ label: c.county, values: { place: v } }, { label: OTHER.name, values: { [OTHER.key]: all } }], [{ ...COUNTY, name: c.county }, OTHER],
        { simple: true, format: pct, label: `${m.label}: ${c.county} and ${OTHER.name}` });
      rowChart($("others"), d.measures.filter((x) => x !== m).map((x) => ({ label: x.label, values: { place: c.values[x.code], [OTHER.key]: against(x.code) } })), [{ ...COUNTY, name: c.county }, OTHER],
        { max: 100, format: pct, title: `${c.county} compared with ${OTHER.name}`, first: "Measure", label: `${c.county} compared with ${OTHER.name}` });
    };
    const map = () => {
      const m = d.measures.find((x) => x.code === measure.value);
      $("map-title").textContent = say(`${m.label} by county`, `${t(m.label)} kwa kaunti`);
      $("map-caption").textContent = say(`${m.description} National figure: ${pct(d.national[m.code].estimate)}.`, `Kenya nzima: ${pct(d.national[m.code].estimate)}.`);
      const rows = [...d.counties].sort((a, b) => b.values[m.code].estimate - a.values[m.code].estimate)
        .map((c) => ({ code: c.code, label: c.county, note: `${count(c.n)} adults`, values: { value: c.values[m.code] } }));
      mapChart($("map"), rows, [{ key: "value", name: m.label }], outline, { format: pct, first: "County", label: `Map of Kenya: ${m.label.toLowerCase()} by county`, selected: Number(county.value),
        onSelect: (code) => { county.value = code; remember("county", code); profile(); } });
    };
    const extremes = () => {
      const m = d.measures.find((x) => x.code === measure.value), sorted = [...d.counties].sort((a, b) => b.values[m.code].estimate - a.values[m.code].estimate);
      const row = (c) => ({ rank: sorted.indexOf(c) + 1, label: c.county, note: `${count(c.n)} adults`, values: { non: c.values[m.code] } });
      const all = d.national[m.code].estimate, max = sorted[0].values[m.code].estimate;
      $("extremes-text").textContent = say(`The five counties at each end for ${m.label.toLowerCase()}. The small mark on each bar is the national figure of ${pct(all)}. Neighbours in the ranking are often too close to separate with certainty.`,
        `Kaunti tano za juu na tano za chini: ${t(m.label).toLowerCase()}. Alama ndogo kwenye kila mstari ni Kenya nzima, ${pct(all)}. Kaunti zinazofuatana mara nyingi ziko karibu sana kutofautishwa kwa uhakika.`);
      for (const [id, list] of [["highest", sorted.slice(0, 5)], ["lowest", sorted.slice(-5)]]) {
        rankChart($(id), list.map(row), [{ key: "non", name: m.label }], { max, ref: all, format: pct, first: "County", title: `Counties with the ${id} values: ${m.label.toLowerCase()}`, label: `Counties with the ${id} values: ${m.label.toLowerCase()}` });
      }
    };
    measure.onchange = () => { remember("measure", measure.value); map(); profile(); extremes(); };
    county.onchange = () => { remember("county", county.value); map(); profile(); };
    compare.onchange = () => { remember("compare", compare.value); profile(); };
    map();
    profile();
    extremes();
  });
}

const SHORT_SERVICES = { d_phone: "Mobile phone", d_smart: "Smartphone", d_net: "Internet", d_weekly: "Weekly internet", d_apps: "Uses apps", d_trans: "Online payments", d_egov: "Online government",
  m_money: "Mobile money", m_credit: "Digital credit", m_bank: "Mobile banking", f_bank: "Bank", f_save: "Formal savings", f_credit: "Formal credit", f_insure: "Insurance", f_pension: "Pension", f_sacco: "SACCO" };

function inclusion() {
  const search = $("county-search"), more = $("county-more");
  let counties, everyCounty = false;
  more.addEventListener("click", () => { everyCounty = !everyCounty; showCounties(); });
  const showCounties = () => {
    if (!counties) return;
    const term = search.value.trim().toLowerCase();
    const all = counties.counties.map((c, i) => ({ rank: i + 1, label: c.county, note: `${count(c.n)} people`, strong: term !== "" && c.county.toLowerCase().includes(term), values: { non: c } }));
    const found = term ? all.filter((r) => r.strong) : everyCounty ? all : all.slice(0, 10), national = counties.national.estimate, highest = all[0].values.non.estimate;
    const top = highest > 40 ? Math.ceil(highest / 20) * 20 : 40, label = `Share of adults ${EXCLUDED[counties.outcome]}, by county`;
    skylineChart($("counties"), all, ALL, { max: top, ticks: fourTicks(top), dim: term !== "", format: pct, tick: whole, first: "County", ref: { value: national, label: `Kenya ${pct(national)}` }, label });
    more.hidden = term !== "";
    more.textContent = t(everyCounty ? "Show the first 10" : "Show all 47");
    if (!found.length) return $("county-list").replaceChildren(el("p", { class: "message" }, `No county matches “${search.value.trim()}”.`));
    rankChart($("county-list"), found, ALL, { simple: true, columns: found.length > 1, max: highest, ref: national, format: pct, first: "County", label });
  };
  search.addEventListener("input", showCounties);
  filters(["outcome", "by", "sort"], ({ outcome, by, sort }, changed) => {
    if (changed !== "by") gapChart("gaps", outcome, sort);
    if (!changed || changed === "outcome") {
      servicesChart("services", outcome);
      load(["heatmap"], () => Promise.all([get("services-by-type"), get("disability-types")]), ([d, types]) => {
        const services = servicesFor(d.services, outcome), people = Object.fromEntries(types.types.map((t) => [t.type, t.n]));
        cohortChart($("heatmap"), Object.keys(services[0].values).map((t) => ({ label: t, side: count(people[t]), values: Object.fromEntries(services.map((s) => [s.code, s.values[t]])) })),
          services.map((s) => ({ key: s.code, name: s.label, short: SHORT_SERVICES[s.code] })), { lead: true, format: whole, first: "Type of disability", side: "People", label: "Use of services by type of disability" });
      });
      const level = outcome === "digital" ? "digital_level" : "access";
      $("levels-title").textContent = t(outcome === "digital" ? "Level of digital inclusion" : "Type of financial service used");
      $("levels-text").textContent = outcome === "digital"
        ? "Each pie is one group of people, divided by digital score. Among persons with disabilities the low slice is the largest. Among others the high slice is the largest."
        : "Each pie is one group of people. Formal services include banks, mobile money, SACCOs and insurance. Informal services include savings groups. Most people in both groups use a formal service, but “none” is more common among persons with disabilities.";
      compositionChart("levels", level);
      compositionChart("levels-type", level, true);
      $("levels-type-text").textContent = `Each ring is everyone with that type of disability. The number in the middle is the share ${outcome === "digital" ? "with a high digital score" : "who use a formal service"}.`;
      $("distribution-caption").textContent = t(outcome === "digital" ? "Digital score, from 0 (none) to 7 (all)" : "Financial score, from 0 (none) to 6 (all)");
      distributionChart("distribution", outcome);
      load(["counties"], () => get("counties", { outcome }), (d) => {
        counties = d;
        $("counties-caption").textContent = say(`Share of all adults who are ${EXCLUDED[outcome]}`, `Sehemu ya watu wazima wote ${EXCLUDED_SW[outcome]}`);
        showCounties();
      });
    }
    if (changed === "sort") return;
    $("breakdown-caption").textContent = say(`Share ${EXCLUDED[outcome]}`, `Sehemu ya watu ${EXCLUDED_SW[outcome]}`);
    breakdownChart("breakdown", outcome, by);
  });
}

/* The gap between the two groups in each service, in the chosen order: widest gap first, most used first, or as in the survey. */
function gapChart(id, outcome, sort) {
  load([id], () => get("indicators"), (d) => {
    const rows = servicesFor(d.indicators, outcome).map((i) => ({ label: i.label, values: pair(i) }));
    const gap = (r) => Math.abs(r.values.pwd.estimate - r.values.non.estimate);
    if (sort === "gap") rows.sort((a, b) => gap(b) - gap(a));
    if (sort === "use") rows.sort((a, b) => b.values.non.estimate - a.values.non.estimate);
    dumbbellChart($(id), rows, BOTH, { max: 100, ticks: [0, 25, 50, 75, 100], tick: whole, format: pct, first: "Service", label: "Gap in the use of each service, in percentage points" });
  });
}

function factors() {
  const pwd = [{ key: "pwd", name: "Odds ratio" }];
  linkChart("link");
  compositionColumns("schooling", "education");
  filters(["outcome", "weight"], ({ outcome, weight }, changed) => {
    load(["stages"], () => get("factors", { outcome, weight }), (d) => {
      const s = d.stages;
      $("stages-caption").textContent = `Odds of being ${EXCLUDED[outcome]}, persons with disabilities compared with others (always full weights)`;
      lineChart($("stages"), [["No controls", s.unadjusted], ["Same age", s.age_adjusted], ["Same in all", s.fully_adjusted]]
        .map(([label, v]) => ({ label, values: { pwd: v } })), pwd, { max: 4, ticks: [0, 1, 2, 3, 4], format: ratio, tick: String, values: true, floor: 1, ref: { value: 1, label: "No difference" }, first: "Controls", label: "Odds ratio as controls are added" });
    });
    load(["parts"], () => get("decomposition", { outcome, weight }), (d) => {
      const rest = d.parts.find((p) => p.factor === "Not explained").points;
      $("parts-caption").textContent = `The gap in ${outcome} exclusion is ${d.gap.estimate} percentage points. ${rest.estimate} of these are not explained (95% range ${rest.ci_low} to ${rest.ci_high}).`;
      const rows = [...d.parts.filter((p) => p.factor !== "Not explained").sort((a, b) => b.points.estimate - a.points.estimate), d.parts.at(-1)];
      pushChart($("parts"), rows.map((p) => ({ label: p.factor, values: { [p.factor === "Not explained" ? "national" : p.points.estimate > 0 ? "pwd" : "non"]: p.points } })), [{ key: "pwd", name: "Points" }, { key: "non", name: "Points" }, { key: "national", name: "Points" }],
        { format: (v) => v.toFixed(1), values: true, ends: ["← Narrows the gap", "Widens the gap →"], label: `Parts of the gap in ${outcome} exclusion, in percentage points` });
    });
    if (changed === "outcome") return;
    // both outcomes with the chosen weights; the data table lists all three weightings
    const kinds = { trimmed: "Trimmed weights", full: "Full weights", unweighted: "No weights" }, outcomes = Object.keys(EXCLUDED);
    load(["by-type"], () => Promise.all(Object.keys(kinds).map((k) => Promise.all(outcomes.map((o) => get("factors", { outcome: o, weight: k }))))), (all) => {
      const series = [{ key: "digital", name: "Digital exclusion" }, { key: "financial", name: "Financial exclusion" }];
      const rowsOf = (kind) => {
        const found = all[Object.keys(kinds).indexOf(kind)].map((d) => ({ "Any disability": d.any_disability, ...d.by_disability_type }));
        return Object.keys(found[0]).map((label) => ({ label, values: Object.fromEntries(outcomes.map((o, i) => [o, found[i][label]])) }));
      };
      const every = Object.keys(kinds).flatMap((kind) => rowsOf(kind).map((r) => ({ ...r, label: `${t(r.label)} · ${t(kinds[kind])}` })));
      $("by-type-caption").textContent = `Odds of exclusion compared with people without disabilities, after all controls (${kinds[weight].toLowerCase()})`;
      forestChart($("by-type"), rowsOf(weight), series, { low: 0.5, high: 4, ticks: [0.5, 1, 2, 4], tick: (c) => (c === 1 ? "1 (same)" : String(c)), format: ratio, first: "Type and weighting",
        table: { rows: every, series }, label: "Adjusted odds ratios for digital and financial exclusion by type of disability" });
    });
    load(["paths"], () => get("mediation", { weight }), (d) => {
      $("paths-caption").textContent = `Change in the financial score for persons with disabilities. About ${share(d.share_mediated)} passes through digital finance.`;
      const rows = [["Direct", d.direct], ["Digital finance", d.indirect, d.direct.estimate], ["Total", d.total]].map(([label, v, from]) => ({ label, from, values: { pwd: v } }));
      columnChart($("paths"), rows, [{ key: "pwd", name: "Points" }], { max: 0.3, ticks: [0, 0.1, 0.2, 0.3], format: (v) => v.toFixed(3), tick: (t) => t.toFixed(1), whiskers: true, values: true, first: "Path", label: "Direct and indirect parts of the total association" });
    });
    load(["transfer-share", "transfer-bank"], () => get("cash-transfers", { weight }), (d) => {
      const v = pair(d.receives_transfer_percent), b = d.bank_use_percent_among_persons_with_disabilities, n = pair(d.people.receives_transfer), used = d.people.bank_use_among_persons_with_disabilities;
      donutChart($("transfer-share"), [{ label: "With disabilities", values: { pwd: { estimate: v.pwd, ...n.pwd } } }, { label: "Without disabilities", values: { non: { estimate: v.non, ...n.non } } }], BOTH, { format: whole, label: "Share receiving a cash transfer" });
      columnChart($("transfer-bank"), ["receives_transfer", "no_transfer"].map((k) => ({ label: k === "no_transfer" ? "No transfer" : "Receives a transfer", values: { pwd: { estimate: b[k], ...used[k] } } })), [PWD], { max: 75, ticks: [0, 25, 50, 75], format: whole, label: "Bank use among persons with disabilities" });
    });
  });
}

const MODELS = { logistic_regression: "Logistic regression", random_forest: "Random Forest", xgboost: "XGBoost" };

function models() {
  filters(["outcome", "model", "family"], ({ outcome, model, family }, changed) => {
    if (changed !== "family") load(["recall", "precision", "performance"], () => get("models", { outcome }), (d) => {
      const m = d.models[model];
      const { found, excluded, flagged } = m.people;
      const split = (title, v, n, yes, no) => (chart) => pieChart(chart, [{ label: title, values: { non: { estimate: v * 100, people: found, n }, rest: { estimate: 100 - v * 100, people: n - found, n } } }],
        [{ key: "non", name: yes }, { key: "rest", name: no }], { format: whole, note: TESTED, label: title });
      stat($("recall"), share(m.recall), `of ${EXCLUDED[outcome]} people are found (recall)`, split("Excluded people", m.recall, excluded, "Found", "Missed"));
      stat($("precision"), share(m.precision), `of flagged people are really ${EXCLUDED[outcome]} (precision)`, split("Flagged people", m.precision, flagged, "Really excluded", "False alarm"));
      $("performance-caption").textContent = `Area under the precision–recall curve, tested on ${count(d.n_test)} people not used for training`;
      $("performance").replaceChildren(...Object.entries(d.models).map(([k, v]) => {
        const host = el("div", { class: "stat" }), p = v.pr_auc;
        queueMicrotask(() => stat(host, ratio(p.estimate), `95% range ${ratio(p.ci_low)} to ${ratio(p.ci_high)}`, (chart) => sparkChart(chart, v.curve.map((c) => ({ label: `When ${share(c.recall)} are found`, values: { non: { estimate: c.precision * 100 } } })),
          [{ key: "non", name: "of flags are correct" }], { simple: true, max: 100, ref: d.prevalence * 100, format: whole, ends: ["10% found", "100% found"], label: `${MODELS[k]}: share of correct flags as more excluded people are found` }), `${ratio(p.estimate - d.prevalence)} over guessing`));
        return el("section", { class: "card" }, el("h3", { class: "eyebrow" }, MODELS[k]), host);
      }));
    });
    if (!changed) serviceGroups();
    if (!changed || changed === "outcome") disabilityModels(outcome);
    if (!changed || changed === "outcome") cutoffs(outcome);
    if (!changed || changed === "outcome") load(["drivers"], () => get("importance", { outcome }), (d) => {
      const rows = d.factors.map((f) => ({ label: f.factor, values: { pwd: { estimate: f.mean_abs_shap_pwd }, non: { estimate: f.mean_abs_shap_all } } }));
      const top = Math.ceil(Math.max(...d.factors.flatMap((f) => [f.mean_abs_shap_all, f.mean_abs_shap_pwd])) * 5) / 5;
      rowChart($("drivers"), rows, [PWD, { key: "non", name: "All adults" }], { max: top, format: ratio, first: "Factor", label: "Influence of each factor" });
    });
    load(["fairness", "alarms"], () => get("fairness", { outcome, model }), (d) => {
      $("fairness-caption").textContent = `Share of ${EXCLUDED[outcome]} people whom the model finds (recall)`;
      $("alarms-caption").textContent = `Share of people who are not ${EXCLUDED[outcome]} but are flagged (false positive rate)`;
      groupChart("fairness", d.groups, family, "recall", "People found");
      groupChart("alarms", d.groups, family, "false_positive_rate", "False alarms");
    });
  });
}

/* One measure of model performance for the groups of one family, with the 95% range of each. */
const asPercent = (v) => ({ ...v, estimate: v.estimate * 100, ci_low: v.ci_low * 100, ci_high: v.ci_high * 100 });
const SHORT_TYPES = { "Cognitive or communication": "Cognitive", "All persons with disabilities": "All with disabilities" };

function groupChart(id, all, family, key, name) {
  const groups = all.filter((g) => g.family === family), options = { max: 100, note: TESTED, ticks: [0, 25, 50, 75, 100], tick: whole, format: whole, whiskers: true, values: true, gap: true, first: "Group", label: `${name} by ${family}` };
  if (family === "disability") {
    return columnChart($(id), groups.map((g) => ({ label: SHORT_TYPES[g.label] || g.label, note: `${count(g.excluded)} excluded people${g.small_group ? ", small group" : ""}`,
      values: { [g.pwd_only ? "pwd" : "non"]: asPercent(g[key]) } })), BOTH, options);
  }
  const rows = groups.filter((g) => !g.pwd_only).map((g) => {
    const p = groups.find((h) => h.pwd_only && h.label === g.label);
    return { label: g.label, note: p.small_group ? `only ${p.excluded} excluded persons with disabilities` : "", values: { pwd: asPercent(p[key]), non: asPercent(g[key]) } };
  });
  columnChart($(id), rows, [PWD, ...ALL], options);
}

/* Models tested on persons with disabilities only, and the groups found among them. */
function disabilityModels(outcome) {
  load(["approaches", "joint"], () => get("disability-models", { outcome }), (d) => {
    const [first, ...others] = d.approaches, only = others.filter((a) => a.code.startsWith("pwd_only"));
    $("approaches-caption").textContent = `Average precision (PR-AUC) for ${EXCLUDED[outcome]} persons with disabilities`;
    $("approaches-text").textContent = `Each column is a different way to train the model, always tested on the same ${count(d.n)} persons with disabilities. Learning from everyone scores ${ratio(first.pr_auc.estimate)}. Learning only from persons with disabilities scores ${ratio(Math.min(...only.map((a) => a.pr_auc.estimate)))} to ${ratio(Math.max(...only.map((a) => a.pr_auc.estimate)))}, probably because that group is small. This is why the models here learn from all adults.`;
    columnChart($("approaches"), d.approaches.map((a) => ({ label: a.label, note: a.description, values: { [a.code === "everyone" ? "pwd" : a.code.startsWith("pwd_only") ? "place" : "non"]: a.pr_auc } })),
      [{ key: "pwd", name: "Used here" }, { key: "non", name: "Other ways to learn from many people" }, { key: "place", name: "Learns only from persons with disabilities" }], { max: 1, ticks: [0, 0.25, 0.5, 0.75, 1], format: ratio, tick: String, whiskers: true, values: true, ref: { value: d.prevalence, label: `Guessing ${ratio(d.prevalence)}` }, first: "Training", label: "Precision by training approach" });
    const j = d.joint_model;
    $("joint-text").textContent = `One model sorts each person into one of four profiles, so that digital and financial inclusion are predicted together. It names the right profile for ${share(j.accuracy)} of persons with disabilities. Always naming the most common profile would be right for ${share(j.accuracy_of_group_average)}. Similar columns mean that the model expects the right number of people in each profile.`;
    columnChart($("joint"), j.profiles.map((p) => ({ label: p.label, note: `${count(p.n)} people`, values: { pwd: { estimate: p.predicted_percent, people: p.predicted_people, n: d.n }, national: { estimate: p.observed_percent, people: p.n, n: d.n } } })),
      [{ key: "pwd", name: "Predicted" }, { key: "national", name: "Actual" }], { max: 75, ticks: [0, 25, 50, 75], format: whole, note: TESTED, tick: whole, values: true, first: "Profile", label: "Predicted and actual share of each profile" });
  });
}

const GROUP_SERVICES = { d_phone: "Phone", d_smart: "Smartphone", d_net: "Internet", m_money: "Mobile money", f_bank: "Bank", f_save: "Formal savings", f_insure: "Insurance", f_sacco: "SACCO" };
function serviceGroups() {
  load(["group-tiles", "group-table"], () => get("service-groups"), (d) => {
    $("group-tiles").replaceChildren(...d.groups.map((g) => el("div", { class: "tile" }, el("p", { class: "eyebrow" }, g.name), el("p", { class: "value" }, whole(g.share_percent)),
      el("p", { class: "unit" }, `${g.description} Average age ${g.average_age}.`))));
    const columns = Object.entries(GROUP_SERVICES).map(([key, short]) => ({ key, short, name: d.groups[0].services.find((s) => s.code === key).label }));
    cohortChart($("group-table"), d.groups.map((g) => ({ label: g.name, side: whole(g.share_percent), n: g.n, note: `${count(g.n)} people`, values: Object.fromEntries(g.services.map((s) => [s.code, { estimate: s.percent }])) })),
      columns, { format: whole, first: "Group", side: "Share", label: "Use of services in each group" });
  });
}

/* Three ways to set the cut-off, and a slider that shows what any single cut-off would do. */
const POLICY_KEYS = { single: "national", by_type: "pwd", single_lower: "non" };
function cutoffs(outcome) {
  load(["mitigation"], () => get("mitigation", { outcome }), (d) => {
    const policy = Object.fromEntries(d.policies.map((p) => [p.code, p])), of = (code, group) => policy[code].groups.find((g) => g.group === group);
    const all = "All persons with disabilities", [one, by] = ["single", "by_type"].map((code) => of(code, all)), same = policy.single.groups.every((g, i) => g.recall.estimate === policy.by_type.groups[i].recall.estimate);
    const mostHelped = policy.single.groups.filter((g) => g.group !== all).reduce((a, b) => (of("by_type", b.group).recall.estimate - b.recall.estimate > of("by_type", a.group).recall.estimate - a.recall.estimate ? b : a));
    $("mitigation-caption").textContent = `Share of ${EXCLUDED[outcome]} people found with three ways to set the cut-off`;
    $("mitigation-text").textContent = same
      ? "No repair is needed for people found. With one cut-off, the model already finds a larger share of excluded people in every type of disability than among people without disabilities. Its weakness is false alarms, and raising the cut-off to reduce them would mean finding fewer people."
      : `A separate cut-off helps most for ${(SHORT_TYPES[mostHelped.group] || mostHelped.group).toLowerCase()} disability: people found rise from ${share(mostHelped.recall.estimate)} to ${share(of("by_type", mostHelped.group).recall.estimate)}. The cost is more false alarms, which rise from ${share(one.false_positive_rate.estimate)} to ${share(by.false_positive_rate.estimate)} among all persons with disabilities. One lower cut-off for everyone reaches a similar result, but flags ${share(of("single_lower", "All adults").flagged.estimate)} of all adults instead of ${share(of("by_type", "All adults").flagged.estimate)}.`;
    columnChart($("mitigation"), policy.single.groups.filter((g) => g.group !== "All adults").map((g) => ({ label: SHORT_TYPES[g.group] || g.group, note: `${count(g.excluded)} excluded people`,
      values: Object.fromEntries(d.policies.map((p) => [POLICY_KEYS[p.code], asPercent(of(p.code, g.group).recall)])) })), d.policies.map((p) => ({ key: POLICY_KEYS[p.code], name: p.label })),
      { max: 100, ticks: [0, 25, 50, 75, 100], tick: whole, format: whole, note: TESTED, whiskers: true, values: true, first: "Group", label: "People found with three ways to set the cut-off" });
  });
  load(["slider-found", "slider-alarms"], () => get("thresholds", { outcome }), (d) => {
    const slider = $("cutoff"), own = d.cutoffs.reduce((a, c, i) => (Math.abs(c - d.model_cutoff) < Math.abs(d.cutoffs[a] - d.model_cutoff) ? i : a), 0);
    const title = `The model’s own cut-off is about ${d.model_cutoff}%`;
    $("slider-caption").textContent = `Model of ${outcome} exclusion. ${title}.`;
    slider.max = d.cutoffs.length - 1;
    slider.value = own;
    const show = () => {
      const i = Number(slider.value), text = `${d.cutoffs[i]}%`;
      $("cutoff-value").textContent = text;
      slider.setAttribute("aria-valuetext", text);
      $("cutoff-reset").hidden = i === own;
      for (const [id, key, name, people, of] of [["slider-found", "recall", "People found", "found", (g) => g.excluded], ["slider-alarms", "false_positive_rate", "False alarms", "false_alarms", (g) => g.n - g.excluded]]) {
        rowChart($(id), d.groups.map((g) => ({ label: SHORT_TYPES[g.type] || g.type, note: `${count(g.excluded)} excluded people`, values: { [g.type === "No disability" ? "non" : "pwd"]: { estimate: g[key][i] * 100, people: g[people][i], n: of(g) } } })), BOTH,
          { max: 100, format: whole, note: TESTED, oneValue: true, legend: false, first: "Type", title: `${name} at a cut-off of ${text}`, label: `${name} at a cut-off of ${text}` });
      }
    };
    slider.oninput = show;
    $("cutoff-reset").onclick = () => { slider.value = own; show(); slider.focus(); };
    show();
  });
}

/* ---------- Actions and model card ---------- */

function actions() {
  const ids = ["devices", "design", "identity", "transfers", "audit", "survey"];
  load(ids, () => Promise.all([get("indicators"), get("disability-types"), get("importance", { outcome: "financial" }), get("cash-transfers"), get("fairness", { outcome: "financial", model: "xgboost" }), get("summary")]),
    ([services, types, drivers, transfers, fairness, summary]) => {
      const rank = [...drivers.factors].sort((a, b) => b.permutation_pr_auc_drop - a.permutation_pr_auc_drop).findIndex((f) => f.factor === "ID card") + 1;
      const figures = {
        devices: [whole(services.indicators.find((i) => i.code === "d_smart").persons_with_disabilities.estimate), "of persons with disabilities own a smartphone"],
        design: [whole(types.types.find((x) => x.type.startsWith("Cognitive")).financially_excluded_percent.estimate), "of people with cognitive or communication difficulties use no financial service"],
        identity: [say(`No. ${rank}`, `Na. ${rank}`), "is where having an ID card ranks among the factors in the financial model"],
        transfers: [whole(transfers.bank_use_percent_among_persons_with_disabilities.receives_transfer), "of persons with disabilities who receive a transfer use a bank"],
        audit: [share(fairness.groups.find((g) => g.label === "Physical").recall.estimate), "of financially excluded people with physical disabilities are found by the model"],
        survey: [count(summary.sample.persons_with_disabilities), "persons with disabilities were interviewed"],
      };
      for (const id of ids) $(id).replaceChildren(el("p", { class: "value" }, figures[id][0]), el("p", { class: "unit" }, figures[id][1]));
    });
}

function card() {
  const lists = ["made_for", "not_for", "data", "limits", "safeguards"];
  load(["card-what", "card-table", ...lists], () => get("model-card"), (d) => {
    $("card-what").replaceChildren(el("dt", {}, d.name), el("dd", {}, `${d.type}.`));
    for (const id of lists) $(id).replaceChildren(...d[id].map((x) => el("li", {}, x)));
    const [digital, financial] = d.performance;
    const head = (...names) => names.map((n) => el("th", { scope: "col" }, n));
    $("card-table").replaceChildren(el("table", {}, el("thead", {}, el("tr", {}, ...head("Group", "Digital: found", "Digital: false alarms", "Financial: found", "Financial: false alarms"))),
      el("tbody", {}, ...digital.groups.map((g, i) => el("tr", {}, el("th", { scope: "row" }, g.group), ...[g.recall, g.false_positive_rate, financial.groups[i].recall, financial.groups[i].false_positive_rate].map((v) => el("td", {}, share(v))))))));
  });
}

/* ---------- Estimate ---------- */

const ACTIVITIES = { seeing: "Seeing", hearing: "Hearing", walking: "Walking or climbing steps", remembering: "Remembering or concentrating", self_care: "Washing or dressing", communicating: "Communicating" };
const LABELS = {
  Q1: "Poorest fifth", Q2: "Second fifth", Q3: "Middle fifth", Q4: "Fourth fifth", Q5: "Richest fifth", "<1km": "Under 1 km", "1-3km": "1–3 km", "3-5km": "3–5 km", ">5km": "Over 5 km",
  "Divorced/separated": "Divorced or separated", Casual: "Casual work", Dependent: "Depends on others", Unknown: "Not known",
};
const FIELDS = { gender: "Gender", education: "Education completed", marital_status: "Marital status", livelihood: "Main livelihood", wealth_quintile: "Household wealth", residence: "Area", county: "County", distance_to_service_point: "Nearest financial service" };
const EXAMPLE = { walking: 3, age: 62, gender: "Female", education: "Primary", marital_status: "Widowed", livelihood: "Agriculture", wealth_quintile: "Q2", residence: "Rural", county: 15, distance_to_service_point: "3-5km", has_id_card: true, financial_literacy: 1 };

function row(name, label, control, hint) {
  control.name = name;
  return el("label", { class: "row" }, el("span", {}, label, hint ? el("small", {}, hint) : null), control);
}
function menu(options, placeholder = "Choose") {
  const select = el("select", { required: true });
  if (placeholder) select.append(el("option", { value: "" }, placeholder));
  options.forEach(([value, label]) => select.append(el("option", { value }, label)));
  return select;
}

function estimate() {
  const form = $("person"), error = $("form-error"), submit = form.querySelector(".primary");
  const fail = (message) => { error.textContent = message; error.hidden = !message; };
  submit.disabled = true;
  load(["functioning", "background"], () => get("options"), (o) => {
    $("functioning").replaceChildren(...Object.entries(ACTIVITIES).map(([k, label]) => row(k, label, menu(Object.entries(o.functioning), null))));
    const choice = (k) => {
      const values = k === "county" ? Object.entries(o.county).sort((a, b) => a[1].localeCompare(b[1])) : o[k].map((v) => [v, LABELS[v] || v]);
      return row(k, FIELDS[k], menu(values));
    };
    const age = el("input", { type: "number", min: 18, max: 110, required: true, inputMode: "numeric", placeholder: "18 or over" });
    $("background").replaceChildren(row("age", "Age", age), ...Object.keys(FIELDS).map(choice),
      row("financial_literacy", "Financial literacy", menu([0, 1, 2, 3].map((n) => [n, `${n} of 3 correct`])), "Survey quiz questions answered correctly"),
      row("has_id_card", "Has an ID card", el("input", { type: "checkbox", class: "switch", role: "switch" })));
    submit.disabled = false;
  });

  $("example").addEventListener("click", () => {
    if (submit.disabled) return;
    for (const k of Object.keys(ACTIVITIES)) form.elements[k].value = EXAMPLE[k] || 1;
    for (const [k, v] of Object.entries(EXAMPLE)) if (k === "has_id_card") form.elements[k].checked = v; else form.elements[k].value = v;
    changed();
  });
  const changed = () => {
    fail("");
    form.querySelectorAll(".invalid").forEach((r) => r.classList.remove("invalid"));
    const body = $("result-body");
    if (body.querySelector(".empty") || body.querySelector(".stale")) return;
    body.querySelectorAll(".card").forEach((c) => c.classList.add("outdated"));
    body.prepend(el("p", { class: "stale" }, "The answers have changed. Select Estimate to update."));
  };
  form.addEventListener("input", (e) => { if (e.target.name !== "api_key") changed(); });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    fail("");
    const value = (k) => form.elements[k].value;
    const person = { functioning: Object.fromEntries(Object.keys(ACTIVITIES).map((k) => [k, Number(value(k))])), age: Number(value("age")),
      ...Object.fromEntries(Object.keys(FIELDS).map((k) => [k, k === "county" ? Number(value(k)) : value(k)])),
      financial_literacy: Number(value("financial_literacy")), has_id_card: form.elements.has_id_card.checked };
    const headers = { "Content-Type": "application/json" };
    if (value("api_key")) headers["X-API-Key"] = value("api_key");
    submit.disabled = true;
    submit.textContent = "Estimating…";
    try {
      const response = await fetch(`${API}predict/`, { method: "POST", headers, body: JSON.stringify(person) });
      const data = await response.json().catch(() => ({}));
      if (response.ok) showResult(data);
      else if (response.status === 403) {
        fail(value("api_key") ? "This access key is not correct." : "This server needs an access key for estimates. Enter it above.");
        $("key-row").hidden = false;
        form.elements.api_key.focus();
      } else if (response.status === 429) {
        const wait = response.headers.get("Retry-After");
        fail(`Too many estimates in a short time. Try again ${wait ? `in ${wait} seconds` : "in a minute"}.`);
      } else if (response.status === 400) {
        const names = Object.keys(data).flatMap((k) => (k === "functioning" ? Object.keys(data[k]) : [k]));
        names.forEach((k) => form.elements[k]?.closest(".row")?.classList.add("invalid"));
        fail("Some answers were not accepted. Check the items marked in red.");
      } else fail("The estimate could not be made. Try again.");
    } catch {
      fail("The server could not be reached. Check the connection and try again.");
    } finally {
      submit.disabled = false;
      submit.textContent = "Estimate";
    }
  });
}

function showResult(data) {
  const none = data.disability_type === "No disability";
  const group = none ? "people without disabilities" : { Multiple: "people with multiple disabilities" }[data.disability_type] || `people with ${data.disability_type.toLowerCase()} disabilities`;
  const cards = Object.entries(data.outcomes).map(([outcome, o]) => {
    const host = el("div", { class: "stat" }), reasons = el("div", { class: "chart" }), gap = Math.round(100 * o.risk_of_exclusion) - Math.round(100 * o.average_risk_in_survey);
    const card = el("section", { class: "card" }, el("h2", {}, outcome === "digital" ? "Digital exclusion" : "Financial exclusion"), host,
      el("h3", {}, "Strongest influences on this estimate"),
      reasons,
      el("p", { class: "reliability" }, `Reliability: when tested, the model found ${share(o.reliability_for_this_group.recall.estimate)} of ${EXCLUDED[outcome]} ${group} (${count(o.reliability_for_this_group.excluded_people_in_evaluation)} people).`));
    return [card, () => {
      stat(host, share(o.risk_of_exclusion), `estimated risk. ${o.flagged ? "Flagged" : "Not flagged"} by the model.`,
        (chart) => scaleChart(chart, [{ label: "Estimated risk", values: { pwd: { estimate: o.risk_of_exclusion * 100 }, national: { estimate: o.average_risk_in_survey * 100 } } }],
          [{ key: "pwd", name: "This person" }, { key: "national", name: "Survey average" }], { simple: true, low: 0, cuts: [25, 50, 75], high: 100, other: "national", tick: whole, format: whole, label: `Estimated risk of ${outcome} exclusion` }),
        gap === 0 ? "same as average" : `${Math.abs(gap)} points ${gap > 0 ? "above" : "below"} average`);
      pushChart(reasons, o.main_factors.map((f) => ({ label: f.factor, values: { [f.shap_log_odds > 0 ? "pwd" : "non"]: { estimate: f.shap_log_odds } } })), [{ key: "pwd", name: "Raises risk (log-odds)" }, { key: "non", name: "Lowers risk (log-odds)" }],
        { format: ratio, label: `Strongest influences on ${outcome} exclusion` });
    }];
  });
  const both = el("div", { class: "chart" }), likely = data.profile.reduce((a, b) => (b.probability > a.probability ? b : a)), order = ["digital_only", "both", "financial_only", "neither"], colour = SLICES.overlap;
  const profile = el("section", { class: "card" }, el("h2", {}, "Both kinds together"), el("p", { class: "description" }, `The joint model weighs four possible profiles. The most likely one here is “${likely.label.toLowerCase()}”.`), both);
  cards.unshift([profile, () => {
    const parts = order.map((code) => data.profile.find((p) => p.code === code));
    pieChart(both, [{ label: "Probability", values: Object.fromEntries(parts.map((p, i) => [colour[i], { estimate: p.probability * 100 }])) }], parts.map((p, i) => ({ key: colour[i], name: p.label })),
      { simple: true, format: whole, smallest: 0.03, centre: () => [colour[order.indexOf(likely.code)], "most likely"], label: "Probability of each profile" });
  }]);
  const line = (name, digital, financial) => el("tr", {}, el("th", { scope: "row" }, name), el("td", {}, share(digital)), el("td", {}, share(financial)));
  const similar = el("section", { class: "card" }, el("h2", {}, "Similar people"), el("p", { class: "description" }, "The estimate for someone with the same answers except one. This shows how the model works. It does not show what would happen if this person’s situation changed."),
    el("div", { class: "table-wrap" }, el("table", {}, el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Someone who"), el("th", { scope: "col" }, "Digital"), el("th", { scope: "col" }, "Financial"))),
      el("tbody", {}, line("Gives these answers", ...["digital", "financial"].map((k) => data.outcomes[k].risk_of_exclusion)), ...data.similar_people.map((p) => line(p.difference, p.digital, p.financial))))));
  if (data.similar_people.length) cards.push([similar, () => {}]);
  $("result-body").replaceChildren(...cards.map(([card]) => card), el("p", { class: "reliability" }, `Disability type from the answers: ${data.disability_type}. ${data.notice}`));
  cards.forEach(([card], i) => appear(card, i * 80));
  cards.forEach(([, fill]) => fill());
  $("result-title").focus({ preventScroll: true });
  $("result").scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

({ overview, inclusion, factors, models, estimate, actions, card })[document.body.dataset.page]();
