/* Easy read, reading aloud and Kiswahili. theme.js sets the saved choice before the page is drawn; this file connects the controls. */
import kiswahili from "./sw.js";

const root = document.documentElement;
export const language = root.lang === "sw" ? "sw" : "en";
const translated = ["overview", "inclusion", "actions"].includes(document.body.dataset.page);

/* The Kiswahili for a text, or the text itself. Used for every label that a script writes. */
export const t = (text) => (language === "sw" && typeof text === "string" && kiswahili[text]) || text;

const remember = (key, value) => { try { localStorage.setItem(key, value); } catch { /* the choice lasts for this page only */ } };

function translatePage() {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const node = walk.currentNode, text = node.data.trim(), other = kiswahili[text];
    if (other && !node.parentElement.closest("script, .language")) node.data = node.data.replace(text, other);
  }
  // whatever stays in English is marked, so that a screen reader pronounces it correctly
  document.querySelectorAll("main p, main dd, main dt, main li, main h2, main h3").forEach((n) => {
    const text = n.textContent.trim();
    if (text && !n.id && !n.children.length && !Object.values(kiswahili).includes(text)) n.lang = "en";
  });
  document.title = `${t(document.querySelector("h1").textContent)} – Ujumuishi wa kidijitali na kifedha Kenya`;
  if (!translated) {
    const note = document.getElementById("english-only");
    note.textContent = "Ukurasa huu bado uko kwa Kiingereza. Muhtasari, Ujumuishi na Hatua zinapatikana kwa Kiswahili.";
    note.hidden = false;
    document.querySelector(".lead").after(note);
    document.getElementById("content").lang = "en";
    note.lang = "sw";
    document.querySelector(".reading").lang = "sw";
  }
}

/* A Listen button on every card that has a short explanation. */
let speaking = null;
function stop() {
  speechSynthesis.cancel();
  if (speaking) { speaking.textContent = t("Listen"); speaking.setAttribute("aria-pressed", "false"); }
  speaking = null;
}
function addListen() {
  if (!("speechSynthesis" in window)) return;
  const voice = () => speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith(language));
  const place = () => {
    if (language === "sw" && !voice()) return; // many devices have no Kiswahili voice; an English voice would mispronounce it
    document.querySelectorAll("main .card").forEach((card) => {
      const title = card.querySelector("h2"), text = [...card.querySelectorAll(".easy")];
      if (!title || !text.length || card.querySelector(".listen")) return;
      const button = Object.assign(document.createElement("button"), { type: "button", className: "plain listen", textContent: t("Listen") });
      button.setAttribute("aria-pressed", "false");
      button.setAttribute("aria-describedby", title.id || (title.id = `t${Math.random().toString(36).slice(2)}`));
      button.addEventListener("click", () => {
        const again = speaking === button;
        stop();
        if (again) return;
        const words = new SpeechSynthesisUtterance([title.textContent, ...text.map((p) => p.textContent)].join(". "));
        words.lang = language === "sw" ? "sw-KE" : "en-GB";
        if (voice() && language === "sw") words.voice = voice();
        words.rate = 0.9;
        words.onend = words.onerror = () => { if (speaking === button) stop(); };
        speaking = button;
        button.textContent = t("Stop");
        button.setAttribute("aria-pressed", "true");
        speechSynthesis.speak(words);
      });
      text.at(-1).after(button);
    });
  };
  place();
  speechSynthesis.addEventListener("voiceschanged", place);
  addEventListener("pagehide", stop);
}

export function connectReading() {
  const easy = document.getElementById("easy-read");
  easy.checked = "easy" in root.dataset;
  easy.addEventListener("change", () => {
    if (easy.checked) root.dataset.easy = ""; else { delete root.dataset.easy; if ("speechSynthesis" in window) stop(); }
    remember("easy", easy.checked ? "1" : "0");
  });
  document.querySelectorAll('input[name="language"]').forEach((i) => {
    i.checked = i.value === language;
    i.addEventListener("change", () => { remember("language", i.value); location.reload(); });
  });
  if (language === "sw") translatePage();
  if (language === "sw" && translated) root.dataset.short = ""; // the short explanations are the translated ones
  addListen();
}
