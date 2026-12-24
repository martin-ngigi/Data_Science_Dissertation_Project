/* Light or dark appearance. Follows the device until the reader chooses; the choice is kept in this browser only.
   Loaded before the page is drawn so that the wrong theme never flashes. */
(() => {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  let choice = null;
  try { choice = localStorage.getItem("theme"); } catch { /* storage may be blocked */ }
  if (choice !== "light" && choice !== "dark") choice = null;

  // easy read and language are set here too, so that the page never changes after it is drawn (reading.js connects the controls)
  try {
    if (localStorage.getItem("easy") === "1") root.dataset.easy = "";
    if (localStorage.getItem("language") === "sw") root.lang = "sw";
  } catch { /* storage may be blocked */ }

  const apply = () => {
    const theme = choice || (system.matches ? "dark" : "light");
    root.dataset.theme = theme;
    const bar = document.querySelector('meta[name="theme-color"]');
    if (bar) bar.content = theme === "dark" ? "#000000" : "#f2f2f7";
    const input = document.querySelector(`input[name="theme"][value="${theme}"]`);
    if (input) input.checked = true;
  };
  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelectorAll('input[name="theme"]').forEach((i) => i.addEventListener("change", () => {
      choice = i.value;
      try { localStorage.setItem("theme", choice); } catch { /* the choice lasts for this page only */ }
      apply();
    }));
  });
})();
