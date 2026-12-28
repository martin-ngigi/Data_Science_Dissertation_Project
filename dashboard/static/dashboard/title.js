/* The page title moves into the top bar as the reader scrolls. The stylesheet does the drawing;
   this file only says how far the move has gone: --p runs from 0 (large title) to 1 (small title in the bar). */
export function connectTitle() {
  const bar = document.querySelector(".topbar"), title = document.querySelector("h1");
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  let distance = 1, waiting = false;

  const draw = () => {
    waiting = false;
    let p = distance ? Math.min(1, Math.max(0, scrollY / distance)) : 0;
    if (still.matches) p = Math.round(p); // no gliding for readers who ask for less movement
    for (const node of [bar, title]) node.style.setProperty("--p", p.toFixed(3));
    title.classList.toggle("docked", p === 1);
  };
  const measure = () => {
    const style = getComputedStyle(title);
    // the title does not stick in very low windows, where the bar would hide the page
    distance = style.position === "sticky" ? Math.max(56, bar.offsetHeight + parseFloat(style.marginTop) - parseFloat(style.top)) : 0;
    draw();
  };
  addEventListener("scroll", () => { if (!waiting) { waiting = true; requestAnimationFrame(draw); } }, { passive: true });
  still.addEventListener("change", draw);
  new ResizeObserver(measure).observe(bar);
  addEventListener("resize", measure);
  measure();
}
