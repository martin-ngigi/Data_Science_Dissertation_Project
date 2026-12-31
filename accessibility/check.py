"""Accessibility test of every dashboard page with axe-core (WCAG 2.2, levels A and AA) and a keyboard check.

    pip install -r accessibility/requirements.txt && playwright install chromium
    python manage.py runserver            # in another terminal
    python accessibility/check.py [http://127.0.0.1:8000] [--chrome]

--chrome uses the installed Google Chrome. Writes accessibility/results.json and stops with an error if a rule is broken."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

base = next((a for a in sys.argv[1:] if a.startswith("http")), "http://127.0.0.1:8000").rstrip("/")
PAGES = ["/", "/inclusion/", "/factors/", "/models/", "/estimate/", "/actions/", "/model-card/"]
VIEWS = [("light", {"theme": "light"}, 1280), ("dark", {"theme": "dark"}, 1280), ("easy read", {"theme": "light", "easy": "1"}, 1280),
         ("Kiswahili", {"theme": "light", "language": "sw"}, 1280), ("phone", {"theme": "light"}, 390), ("zoom 400%", {"theme": "light"}, 320)]
RULES = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}}
STOPS = """() => { const a = document.activeElement; if (!a || a === document.body) return null;
  const r = a.getBoundingClientRect(), box = a.matches('.segmented input') ? a.nextElementSibling : a, s = getComputedStyle(box);
  return { name: a.outerHTML.slice(0, 90), outline: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0, size: [Math.round(r.width), Math.round(r.height)] }; }"""



def check(view):
    """Tests all pages in one view, in its own browser."""
    name, saved, width = view
    part = {"tool": "", "runs": 0, "violations": [], "needs_review": [], "keyboard": {}, "sideways_scroll": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome" if "--chrome" in sys.argv else None)
        context = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce", bypass_csp=True)
        context.add_init_script("".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in saved.items()))
        page = context.new_page()
        for path in PAGES:
            page.goto(base + path, wait_until="networkidle")
            if path == "/estimate/":  # test the filled form and its result too
                page.click("#example")
                page.click("button.primary")
                page.wait_for_selector("#result-body .stat")
            page.wait_for_function("!document.querySelector('.skeleton, .loading')")
            result = Axe().run(page, options=RULES).response
            part["tool"] = f"axe-core {result['testEngine']['version']}"
            part["runs"] += 1
            for kind, target in (("violations", "violations"), ("incomplete", "needs_review")):
                for rule in result[kind]:
                    part[target].append({"page": path, "view": name, "rule": rule["id"], "impact": rule["impact"], "elements": len(rule["nodes"]), "example": rule["nodes"][0]["html"][:160],
                                         "why": (rule["nodes"][0].get("failureSummary") or "")[:260],
                                         "reasons": sorted({c["data"]["messageKey"] or "" for n in rule["nodes"] for c in n["any"] if isinstance(c.get("data"), dict) and "messageKey" in c["data"]})})
            if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                part["sideways_scroll"].append(f"{path} ({name})")
            if name == "light":  # every control must be reachable with Tab, show where it is, and let the reader leave again
                page.goto(base + path, wait_until="networkidle")
                seen, stop = [], None
                for _ in range(400):
                    page.keyboard.press("Tab")
                    stop = page.evaluate(STOPS)
                    if stop is None:
                        break
                    seen.append(stop)
                part["keyboard"][path] = {"stops": len(seen), "left_the_page": stop is None, "without_visible_focus": [s["name"] for s in seen if not s["outline"]],
                                          "smaller_than_24px": [s["name"] for s in seen if min(s["size"]) < 24 and "skip" not in s["name"]]}
        browser.close()
    return part


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        parts = list(pool.map(check, VIEWS))
    report = {"tool": parts[0]["tool"], "pages": len(PAGES), "views": [v[0] for v in VIEWS], "runs": sum(p["runs"] for p in parts)}
    for key in ("violations", "needs_review", "sideways_scroll"):
        report[key] = [x for p in parts for x in p[key]]
    report["keyboard"] = parts[0]["keyboard"]
    Path(__file__).with_name("results.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    keyboard = [k for k, v in report["keyboard"].items() if v["without_visible_focus"] or not v["left_the_page"]]
    print(f"{report['tool']}: {report['runs']} runs, {len(report['violations'])} rules broken, {len(report['needs_review'])} to check by hand; "
          f"keyboard problems on {len(keyboard)} pages; sideways scrolling on {len(report['sideways_scroll'])}")
    for v in report["violations"]:
        print(f"  {v['page']} [{v['view']}] {v['rule']} ({v['impact']}, {v['elements']}): {v['example']}\n     {v['why']}")
    for where in report["sideways_scroll"]:
        print(f"  {where} scrolls sideways")
    sys.exit(bool(report["violations"] or keyboard or report["sideways_scroll"]))
