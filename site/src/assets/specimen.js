import { specimenUrl } from "./font-url.js";
import { loadGlyphInventory, runPaths, showGlyphFace, svgElement } from "./glyph-viewer.js";

const scheme = document.querySelector('meta[name="color-scheme"]');
const themeToggle = document.querySelector("#theme-toggle");
const themeLabel = themeToggle.querySelector("#theme-label");
const themeIcons = themeToggle.querySelectorAll("[data-theme-icon]");
const themes = ["light dark", "light", "dark"];
const themeNames = { "light dark": "System", light: "Light", dark: "Dark" };
const nextTheme = () => themes[(themes.indexOf(scheme.content) + 1) % themes.length];

function applyTheme(value) {
  scheme.content = themes.includes(value) ? value : themes[0];
  themeLabel.textContent = `Theme · ${themeNames[scheme.content]}`;
  for (const icon of themeIcons) {
    icon.toggleAttribute("hidden", icon.dataset.themeIcon !== scheme.content);
  }
  themeToggle.setAttribute("aria-label", `Theme: ${themeNames[scheme.content]}. Switch to ${themeNames[nextTheme()]}`);
}

applyTheme(scheme.content);
themeToggle.hidden = false;
themeToggle.addEventListener("click", () => {
  applyTheme(nextTheme());
  try {
    if (scheme.content === themes[0]) localStorage.removeItem(scheme.dataset.storageKey);
    else localStorage.setItem(scheme.dataset.storageKey, scheme.content);
  } catch { /* Keep the selected theme for this page. */ }
});
window.addEventListener("storage", (event) => {
  if (event.key === scheme.dataset.storageKey || event.key === null) applyTheme(event.newValue);
});

const controls = document.querySelector("#controls");
const reading = document.querySelector("#reading");
const ranges = [...controls.querySelectorAll('input[type="range"]')];
const selects = [...controls.querySelectorAll("select")];
const fontStatus = document.querySelector("#font-status");
const characterFace = document.querySelector("#character-face");
const loaded = new Map();
const statusBySelect = new Map();
const builtIn = new Set(["010-Regular", "050-Bold"]);
const activeFaces = Object.fromEntries(selects.map((select) =>
  [select.dataset.face, select.selectedOptions[0]]));

function loadFace(option) {
  const id = option.value;
  const family = `Specimen ${id}`;
  if (!loaded.has(id)) {
    const pending = builtIn.has(id)
      ? document.fonts.load(`1em "${family}"`, "अ")
      : new FontFace(family, `url("${specimenUrl(option.dataset.file)}") format("truetype")`)
          .load().then((font) => document.fonts.add(font));
    loaded.set(id, pending.catch((error) => {
      loaded.delete(id);
      throw error;
    }));
  }
  return loaded.get(id);
}

function showStatus(select, request, message) {
  statusBySelect.set(select, { request, message });
  fontStatus.textContent = [...statusBySelect.values()].map((status) => status.message).filter(Boolean).join(" ");
}

function updateDownloads(select, option) {
  const group = document.querySelector(`[data-downloads="${select.dataset.face}"]`);
  const ttf = group.querySelector("[data-download-ttf]");
  const ttc = group.querySelector("[data-download-ttc]");
  ttf.href = specimenUrl(`approved/${option.dataset.file}`);
  ttf.download = option.dataset.file;
  ttf.setAttribute("aria-label", `Download ${option.label} TTF`);
  const collection = option.dataset.collection;
  if (collection) {
    const url = new URL(`../../downloads/TTC/${collection}`, ttf.href);
    url.search = new URL(ttf.href).search;
    ttc.href = url.href;
    ttc.download = collection;
    ttc.removeAttribute("aria-disabled");
    ttc.removeAttribute("tabindex");
    const family = collection.replace("Kruti-Devansh-", "").replace(".ttc", "").replaceAll("-", " ");
    ttc.setAttribute("aria-label", `Download ${family} family TTC`);
  } else {
    ttc.removeAttribute("href");
    ttc.removeAttribute("download");
    ttc.setAttribute("aria-disabled", "true");
    ttc.setAttribute("tabindex", "-1");
    ttc.setAttribute("aria-label", "Family TTC unavailable for this face");
  }
  const note = document.querySelector(`#${select.dataset.face}-download-note`);
  const styles = option.dataset.collectionStyles;
  note.textContent = `${collection ? `${styles} styles in TTC` : "TTF only in this release"} · ${group.dataset.release}`;
}

async function updateFace(select) {
  const option = select.selectedOptions[0];
  updateDownloads(select, option);
  const request = Symbol();
  showStatus(select, request, `Loading ${option.label}…`);
  try {
    await loadFace(option);
    if (statusBySelect.get(select).request !== request) return;
    document.documentElement.style.setProperty(`--face-${select.dataset.face}`, `"Specimen ${option.value}"`);
    activeFaces[select.dataset.face] = option;
    if (select.dataset.face === "body") {
      characterFace.textContent = option.label;
      showGlyphFace(option.value, option.label);
    }
    if (dddaWithMark.test(customText.value)) updateSample();
    showStatus(select, request, "");
  } catch {
    if (statusBySelect.get(select).request !== request) return;
    showStatus(select, request, `Could not load ${option.label}. The previous face is still shown.`);
  }
}

function updateSlider(input) {
  const value = input.value + input.dataset.unit;
  input.labels[0].nextElementSibling.value = value;
  input.setAttribute("aria-valuetext", value);
  reading.style.setProperty(`--${input.name}`, value);
}

const customText = document.querySelector("#custom-text");
const defaultSample = document.querySelector("#default-sample");
const customSample = document.querySelector("#custom-sample");
const dddaWithMark = /\u{11B0A}\p{Mark}/u;
const dddaLayouts = new Map();
let sampleRevision;

function dddaLayout(option) {
  const id = option.value;
  if (!dddaLayouts.has(id)) {
    const pending = loadFace(option).then(() => loadGlyphInventory(id)).then((inventory) => {
      const { unitsPerEm, glyphs, alternateDDDA } = inventory;
      const measure = document.createElement("canvas").getContext("2d");
      const fontSize = 64;
      measure.font = `${fontSize}px "Specimen ${id}"`;
      const needsOutlines = Object.entries(alternateDDDA).some(([sequence, { advance }]) =>
        Math.abs(measure.measureText(sequence).width - advance * fontSize / unitsPerEm) >= 2);
      if (!needsOutlines) return null;
      return { unitsPerEm, alternateDDDA, byId: new Map(glyphs.map((glyph) => [glyph.id, glyph])) };
    }).catch((error) => {
      dddaLayouts.delete(id);
      throw error;
    });
    dddaLayouts.set(id, pending);
  }
  return dddaLayouts.get(id);
}

function paintDddaVowels(element, { unitsPerEm, alternateDDDA, byId }) {
  const text = element.textContent;
  const nodes = [];
  let end = 0;
  for (const { 0: sequence, index } of text.matchAll(/\u{11B0A}\p{Mark}+/gu)) {
    const run = alternateDDDA[sequence];
    if (!run) continue;
    const cluster = document.createElement("span");
    cluster.className = "ddda-cluster";
    cluster.style.inlineSize = `${run.advance / unitsPerEm}em`;
    const original = document.createElement("span");
    original.className = "ddda-original";
    original.textContent = sequence;
    const origin = document.createElement("span");
    origin.className = "ddda-origin";
    const svg = svgElement("svg", {
      viewBox: `0 0 ${unitsPerEm} ${unitsPerEm}`, "aria-hidden": "true",
    });
    svg.append(...runPaths(byId, run.glyphs, 0, 1, unitsPerEm));
    origin.append(svg);
    cluster.append(origin, original);
    nodes.push(text.slice(end, index), cluster);
    end = index + sequence.length;
  }
  if (nodes.length) element.replaceChildren(...nodes, text.slice(end));
}

async function updateSample() {
  const revision = Symbol();
  sampleRevision = revision;
  const text = customText.value;
  const hasText = Boolean(text.trim());
  defaultSample.hidden = hasText;
  customSample.hidden = !hasText;
  const [heading, ...body] = text.split("\n");
  customSample.firstElementChild.textContent = heading;
  // Keep the original line and paragraph separators as text between the blocks.
  customSample.lastElementChild.replaceChildren(
    body.length ? "\n" : "",
    ...body.join("\n").split(/(\n\s*\n)/).map((paragraph, index) => {
      if (index % 2 || !paragraph) return paragraph;
      const element = document.createElement("p");
      element.textContent = paragraph;
      return element;
    }),
  );
  if (!dddaWithMark.test(text)) {
    customSample.removeAttribute("aria-busy");
    return;
  }
  customSample.setAttribute("aria-busy", "true");
  try {
    await Promise.all([
      [activeFaces.heading, [customSample.firstElementChild]],
      [activeFaces.body, [...customSample.lastElementChild.children]],
    ].map(async ([option, elements]) => {
      const targets = elements.filter((element) => dddaWithMark.test(element.textContent));
      if (!targets.length) return;
      const layout = await dddaLayout(option);
      if (layout && sampleRevision === revision) {
        for (const target of targets) paintDddaVowels(target, layout);
      }
    }));
  } catch (error) {
    if (sampleRevision === revision) console.error("Could not load Alternate DDDA outlines", error);
  } finally {
    if (sampleRevision === revision) customSample.removeAttribute("aria-busy");
  }
}

ranges.forEach((input) => {
  updateSlider(input);
  input.addEventListener("input", () => updateSlider(input));
});
selects.forEach((select) => select.addEventListener("change", () => updateFace(select)));
const bodyFace = document.querySelector("#body-face");
const requestedFace = new URLSearchParams(location.search).get("face");
if ([...bodyFace.options].some((option) => option.value === requestedFace)) bodyFace.value = requestedFace;
selects.forEach((select) => updateDownloads(select, select.selectedOptions[0]));
updateFace(bodyFace);
customText.addEventListener("input", updateSample);
controls.addEventListener("reset", () => {
  requestAnimationFrame(() => {
    ranges.forEach(updateSlider);
    selects.forEach((select) => select.dispatchEvent(new Event("change")));
    updateSample();
  });
});

const links = [...document.querySelectorAll(".sidebar nav a")];
function updateNavigation() {
  const target = document.getElementById(location.hash.slice(1));
  const hash = target?.closest("#glyph-viewer") ? "#glyph-viewer" : location.hash || "#specimen";
  for (const link of links) {
    if (link.hash === hash) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}
window.addEventListener("hashchange", updateNavigation);
updateNavigation();
