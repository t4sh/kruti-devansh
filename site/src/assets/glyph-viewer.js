import { specimenUrl } from "./font-url.js";
const grid = document.querySelector("#glyph-grid");
const stage = document.querySelector("#glyph-stage");
const search = document.querySelector("#glyph-search");
const count = document.querySelector("#glyph-count");
const coverage = document.querySelector("#glyph-coverage");
const coverageSummary = document.querySelector("#glyph-coverage-summary");
const missingCodes = document.querySelector("#glyph-missing");
const face = document.querySelector("#glyph-face");
const name = document.querySelector("#glyph-name");
const unicode = document.querySelector("#glyph-unicode");
const metrics = document.querySelector("#glyph-metrics");
const symbols = document.querySelector("#glyph-symbols");
const review = document.querySelector("#glyph-review");
const reviewResult = document.querySelector("#glyph-review-result");
const trialGrid = document.querySelector("#glyph-trial-grid");
const lSignReview = document.querySelector("#l-sign-review");
const lSignResult = document.querySelector("#l-sign-result");
const lSignGrid = document.querySelector("#l-sign-grid");
const shortVowelSigns = document.querySelector("#short-vowel-signs");
const oeVowelSigns = document.querySelector("#oe-vowel-signs");
const awVowelSigns = document.querySelector("#aw-vowel-signs");
const ueVowelSigns = document.querySelector("#ue-vowel-signs");
const aNasalMarks = document.querySelector("#a-vowel-nasals");
const candraEReview = document.querySelector("#candra-e-review");
const candraESamples = document.querySelector("#candra-e-samples");
const devanagariCoverage = document.querySelector("#devanagari-coverage-review");
const devanagariCoverageGrid = document.querySelector("#devanagari-coverage-grid");
const dottedCircle = document.querySelector("#dotted-circle");
const dottedCircleResult = document.querySelector("#dotted-circle-result");
const dottedCircleGrid = document.querySelector("#dotted-circle-grid");
const omReview = document.querySelector("#om-review");
const omReviewStatus = document.querySelector("#om-review-status");
const omGrid = document.querySelector("#om-grid");
const lllaReview = document.querySelector("#llla-review");
const lllaReviewResult = document.querySelector("#llla-review-result");
const lllaComparison = document.querySelector("#llla-comparison");
const letterPairs = [
  { section: "#rr-letter-review", comparison: "#rr-letter-comparison", codes: ["U+090B", "U+0960"], titles: ["Vocalic R", "Vocalic RR"] },
  { section: "#ll-letter-review", comparison: "#ll-letter-comparison", codes: ["U+090C", "U+0961"], titles: ["Vocalic L", "Vocalic LL"] },
  {
    section: "#short-vowel-review", comparison: "#short-vowel-letters",
    codes: ["U+090E", "U+0912"], titles: ["Short E", "Short O"],
    layout: { language: "mai", size: 72, baseline: 68, height: 86 },
  },
  {
    section: "#oe-vowel-review", comparison: "#oe-vowel-letters",
    codes: ["U+0973", "U+0974"], titles: ["OE", "OOE"],
    layout: { language: "mai", size: 72, baseline: 68, height: 86 },
  },
  {
    section: "#aw-vowel-review", comparison: "#aw-vowel-letters",
    codes: ["U+0914", "U+0975"], titles: ["AU", "AW"],
    layout: { language: "mai", size: 72, baseline: 68, height: 86 },
  },
  {
    section: "#ue-vowel-review", comparison: "#ue-vowel-letters",
    codes: ["U+0976", "U+0977"], titles: ["UE", "UUE"],
    layout: { language: "ks", size: 82, baseline: 52, height: 82 },
  },
  {
    section: "#a-vowel-review", comparison: "#a-vowel-letters",
    codes: ["U+0904", "U+0972"], titles: ["Short A", "Candra A"],
    layout: { language: "hi", size: 72, baseline: 68, height: 86 },
  },
].map(({ section, comparison, ...pair }) => ({
  ...pair,
  section: document.querySelector(section),
  comparison: document.querySelector(comparison),
}));

const cache = new Map();
let omStyles;
let inventory;
let selected;
let request;
let buttons = [];
let overlayId = 0;
const initialSection = document.getElementById(location.hash.slice(1));
let pendingReviewAnchor = initialSection?.matches("#glyph-viewer > .glyph-review") ? initialSection : null;

export function svgElement(tag, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [attribute, value] of Object.entries(attributes)) {
    element.setAttribute(attribute, value);
  }
  return element;
}

function runFrame(baseline, height) {
  const svg = svgElement("svg", { viewBox: `0 0 88 ${height}`, "aria-hidden": "true" });
  svg.append(svgElement("path", { class: "glyph-baseline", d: `M0 ${baseline}H88` }));
  return svg;
}

export function runPaths(byId, positions, center, scale, baseline, highlightedId) {
  return positions.map(([id, x, y]) => svgElement("path", {
    d: byId.get(id).path,
    transform: `translate(${center + x * scale} ${baseline - y * scale}) scale(${scale} ${-scale})`,
    fill: "currentColor",
    class: id === highlightedId ? "glyph-trial-mark" : "",
  }));
}

function drawRun(byId, positions, center, scale, baseline, height, highlightedId) {
  const svg = runFrame(baseline, height);
  svg.append(...runPaths(byId, positions, center, scale, baseline, highlightedId));
  return svg;
}

function overlayPanel(byId, before, after, center, scale, baseline, height) {
  const svg = runFrame(baseline, height);
  const beforeInk = svgElement("g", { class: "glyph-overlay-before" });
  const afterInk = svgElement("g", { class: "glyph-overlay-after" });
  beforeInk.append(...runPaths(byId, before, center, scale, baseline));
  afterInk.append(...runPaths(byId, after, center, scale, baseline));

  // Paint the intersection in the default ink color using the original silhouette.
  const id = `glyph-overlay-clip-${++overlayId}`;
  const clip = svgElement("clipPath", { id });
  clip.append(...Array.from(beforeInk.children, (path) => path.cloneNode()));
  const sharedInk = afterInk.cloneNode(true);
  sharedInk.removeAttribute("class");
  sharedInk.setAttribute("clip-path", `url(#${id})`);
  svg.append(clip, beforeInk, afterInk, sharedInk);

  const panel = document.createElement("div");
  const label = document.createElement("span");
  label.textContent = "Overlay";
  panel.append(svg, label);
  return panel;
}

function runCenter(byId, positions, scale) {
  const left = Math.min(...positions.map(([id, x]) => x + byId.get(id).bounds[0]));
  const right = Math.max(...positions.map(([id, x]) => x + byId.get(id).bounds[2]));
  return 44 - (left + right) / 2 * scale;
}

function renderReview(samples) {
  review.hidden = !samples;
  trialGrid.replaceChildren();
  if (!samples) return;

  const { unitsPerEm, glyphs } = inventory;
  const byId = new Map(glyphs.map((glyph) => [glyph.id, glyph]));
  const markId = glyphs.find((glyph) => glyph.codes.some(({ code }) => code === "U+0944")).id;
  reviewResult.textContent = `In all ${samples.length} samples, mark advance went from ${samples[0].before.mark[0]} to 0 font units. The base advance stayed the same.`;

  const scale = 64 / unitsPerEm;
  const tiles = samples.map(({ text, before, after }) => {
    const center = runCenter(byId, [...before.glyphs, ...after.glyphs], scale);
    const tile = document.createElement("li");
    const caption = document.createElement("span");
    caption.className = "glyph-trial-caption";
    caption.lang = "hi";
    caption.textContent = text;
    tile.append(caption);
    for (const [label, run] of [["Before", before], ["After", after]]) {
      const variant = document.createElement("div");
      const variantLabel = document.createElement("span");
      variantLabel.textContent = label;
      variant.append(drawRun(byId, run.glyphs, center, scale, 48, 84, markId), variantLabel);
      tile.append(variant);
    }
    tile.append(overlayPanel(byId, before.glyphs, after.glyphs, center, scale, 48, 84));
    return tile;
  });
  trialGrid.replaceChildren(...tiles);
}

function renderCoverage() {
  coverage.hidden = !inventory;
  coverage.open = false;
  symbols.hidden = !inventory;
  if (!inventory) return;
  const mapped = new Set(inventory.glyphs.flatMap(({ codes }) => codes.map(({ code }) => code)));
  const { missingDevanagari, missingSymbols, unicodeDisagreements } = inventory.coverage;
  const missing = [...missingDevanagari, ...missingSymbols];
  coverageSummary.textContent = `Devanagari ${128 - missingDevanagari.length}/128 · Review symbols ${4 - missingSymbols.length}/4`;
  const coverageStatus = missing.length
    ? `Missing ${missing.join(", ")}`
    : "All Devanagari code points and review symbols are mapped.";
  const repaired = inventory.repairedMappings;
  missingCodes.textContent = [
    coverageStatus,
    unicodeDisagreements.length && `Unicode tables disagree on ${unicodeDisagreements.join(", ")}.`,
    repaired.length && `Corrected outlines for ${repaired.join(", ")}.`,
  ].filter(Boolean).join(" ");
  for (const button of symbols.querySelectorAll("button[data-code]")) {
    button.hidden = !mapped.has(button.dataset.code);
  }
  for (const link of symbols.querySelectorAll("a[href]")) {
    link.hidden = document.querySelector(link.hash).hidden;
  }
}

function renderDottedCircle(samples) {
  dottedCircle.hidden = !samples;
  dottedCircleGrid.replaceChildren();
  if (!samples) return;

  dottedCircleResult.textContent = `All ${samples.length} standalone marks shaped with the same dotted circle and placement as the explicit ◌ sequences.`;
  const { unitsPerEm, glyphs } = inventory;
  const byId = new Map(glyphs.map((glyph) => [glyph.id, glyph]));
  const circleId = glyphs.find((glyph) => glyph.codes.some(({ code }) => code === "U+25CC")).id;
  const scale = 64 / unitsPerEm;
  const tiles = samples.map(({ code, text, glyphs: positions }) => {
    const tile = document.createElement("li");
    const markId = positions.find(([id]) => id !== circleId)[0];
    const markName = byId.get(markId).codes.find((entry) => entry.code === code).name;
    const label = document.createElement("span");
    label.textContent = code;
    const accessibleLabel = document.createElement("span");
    accessibleLabel.className = "sr-only";
    accessibleLabel.textContent = `${markName} (◌${text})`;
    const center = runCenter(byId, positions, scale);
    tile.append(drawRun(byId, positions, center, scale, 54, 80, markId), label, accessibleLabel);
    return tile;
  });
  dottedCircleGrid.replaceChildren(...tiles);
}

function renderVocalicLSigns(samples) {
  lSignReview.hidden = !samples;
  lSignGrid.replaceChildren();
  if (!samples) return;

  lSignResult.textContent = `Both signs attach below all ${samples.length - 1} consonant and conjunct samples without changing their advance. The dotted circle shows each sign on its own.`;
  renderSignSamples(lSignGrid, samples, "sa", 49);
}

function renderSignSamples(container, samples, language, baseline, originalGlyph) {
  if (!samples) {
    container.replaceChildren();
    return;
  }
  const { unitsPerEm, glyphs } = inventory;
  const byId = new Map(glyphs.map((glyph) => [glyph.id, glyph]));
  if (originalGlyph) byId.set(originalGlyph.id, originalGlyph);
  const scale = 64 / unitsPerEm;
  const tiles = samples.map(({ base, label: sampleLabel, variants }) => {
    const tile = document.createElement("li");
    const caption = document.createElement("span");
    caption.className = "glyph-trial-caption";
    if (!sampleLabel) caption.lang = language;
    caption.textContent = sampleLabel ?? base;
    tile.append(caption);
    const center = runCenter(byId, variants.flatMap(({ glyphs }) => glyphs), scale);
    for (const { text, glyphs: positions, mark, label: variantLabel } of variants) {
      const variant = document.createElement("div");
      const label = document.createElement("span");
      const character = document.createElement("span");
      label.textContent = variantLabel ?? byId.get(mark).codes[0].code;
      character.className = "sr-only";
      character.lang = language;
      character.textContent = text;
      variant.append(drawRun(byId, positions, center, scale, baseline, 88, mark), label, character);
      tile.append(variant);
    }
    if (originalGlyph) {
      const [before, after] = variants;
      tile.append(overlayPanel(byId, before.glyphs, after.glyphs, center, scale, baseline, 88));
    }
    return tile;
  });
  container.replaceChildren(...tiles);
}

function renderCandraE(review) {
  candraEReview.hidden = !review;
  renderSignSamples(candraESamples, review?.samples, "hi", 72, review?.originalGlyph);
}

function renderDevanagariCoverage(codes) {
  devanagariCoverage.hidden = !codes;
  devanagariCoverageGrid.replaceChildren();
  if (!codes) return;

  const codeSet = new Set(codes);
  const tiles = inventory.glyphs.flatMap((glyph) => {
    const entry = glyph.codes.find(({ code }) => codeSet.has(code));
    if (!entry) return [];
    const item = document.createElement("li");
    const button = document.createElement("button");
    const caption = document.createElement("span");
    button.type = "button";
    button.dataset.code = entry.code;
    button.setAttribute("aria-label", `Inspect ${entry.name}, ${entry.code}`);
    caption.textContent = entry.code;
    button.append(drawGlyph(glyph), caption);
    item.append(button);
    return [item];
  });
  devanagariCoverageGrid.replaceChildren(...tiles);
}

devanagariCoverageGrid.addEventListener("click", (event) => {
  const code = event.target.closest("button[data-code]")?.dataset.code;
  if (!code) return;
  search.value = code;
  renderGlyphs(code);
  search.focus();
  document.querySelector("#glyph-viewer").scrollIntoView();
});

function renderGlyphPair(
  container, forms, { language = "hi", size = 90, baseline = 57, height = 80 } = {},
) {
  const byId = new Map(inventory.glyphs.map((glyph) => [glyph.id, glyph]));
  const positions = forms.flatMap((form) => form.positions);
  const bounds = positions.map(([id, x, y]) => {
    const [left, bottom, right, top] = byId.get(id).bounds;
    return [left + x, bottom + y, right + x, top + y];
  });
  const width = Math.max(...bounds.map((box) => box[2])) - Math.min(...bounds.map((box) => box[0]));
  const top = Math.max(1, ...bounds.map((box) => box[3]));
  const depth = Math.max(1, ...bounds.map((box) => -box[1]));
  const scale = Math.min(size / inventory.unitsPerEm, 80 / width,
    (baseline - 4) / top, (height - baseline - 4) / depth);
  const center = runCenter(byId, positions, scale);
  for (const { title, code, text, positions } of forms) {
    const tile = document.createElement("li");
    const label = document.createElement("strong");
    const caption = document.createElement("code");
    const character = document.createElement("span");
    label.textContent = title;
    caption.textContent = code;
    character.lang = language;
    character.className = "sr-only";
    character.textContent = text;
    tile.append(label, drawRun(byId, positions, center, scale, baseline, height), caption, character);
    container.append(tile);
  }
}

function renderLlla(sample) {
  lllaReview.hidden = !sample;
  lllaComparison.replaceChildren();
  if (!sample) return;

  lllaReviewResult.textContent = `Both forms shape with the same positions and ${sample.advance}-unit advance.`;
  renderGlyphPair(lllaComparison, [
    { title: "Precomposed", code: "U+0934", text: "ऴ", positions: [[sample.composite, 0, 0]] },
    { title: "Decomposed", code: "U+0933 + U+093C", text: "ऴ", positions: sample.glyphs },
  ]);
}

function renderLetterPairs() {
  for (const { section, comparison, codes, titles, layout = { language: "sa" } } of letterPairs) {
    comparison.replaceChildren();
    const glyphs = codes.map((code) => inventory?.glyphs.find(
      (glyph) => glyph.codes.some((entry) => entry.code === code),
    ));
    section.hidden = !glyphs.every(Boolean);
    if (section.hidden) continue;
    renderGlyphPair(comparison, glyphs.map((glyph, i) => ({
      title: titles[i],
      code: codes[i],
      text: glyph.codes.find(({ code }) => code === codes[i]).char,
      positions: [[glyph.id, 0, 0]],
    })), layout);
  }
}

async function renderOmReview(id, signal) {
  if (!omStyles) {
    omStyles = fetch(specimenUrl("om-review.json")).then((response) => {
      if (!response.ok) throw new Error(`Om styles: ${response.status}`);
      return response.json();
    }).catch((error) => {
      omStyles = undefined;
      throw error;
    });
  }
  omReview.hidden = false;
  try {
    const styles = await omStyles;
    if (signal.aborted) return;
    const tiles = styles.map(({ id: styleId, label, glyph }) => {
      const tile = document.createElement("li");
      const button = document.createElement("button");
      const caption = document.createElement("span");
      caption.textContent = label;
      button.type = "button";
      button.dataset.face = styleId;
      button.setAttribute("aria-pressed", String(styleId === id));
      button.append(drawGlyph(glyph), caption);
      tile.append(button);
      return tile;
    });
    omReviewStatus.textContent = "Select a style to inspect its outline.";
    omGrid.replaceChildren(...tiles);
  } catch {
    if (!signal.aborted) omReviewStatus.textContent = "Could not load the 050 Om comparison.";
  }
}

omGrid.addEventListener("click", (event) => {
  const styleId = event.target.closest("button[data-face]")?.dataset.face;
  if (!styleId) return;
  search.value = "U+0950";
  const body = document.querySelector("#body-face");
  if (body.value === styleId) renderGlyphs("U+0950");
  else {
    body.value = styleId;
    body.dispatchEvent(new Event("change"));
  }
  search.focus({ preventScroll: true });
  document.querySelector("#glyph-viewer").scrollIntoView();
});

function drawGlyph(glyph, large = false) {
  const { unitsPerEm, ascent, descent } = inventory;
  const width = large ? 400 : 72;
  const height = large ? 260 : 52;
  const [left, bottom, right, top] = glyph.bounds ?? [0, 0, glyph.advance, 0];
  const high = Math.max(ascent, top);
  const low = Math.min(descent, bottom);
  const scale = Math.min(
    (width - (large ? 64 : 14)) / Math.max(right - left, unitsPerEm * 0.5),
    (height - (large ? 46 : 8)) / (high - low),
  );
  const x = width / 2 - (left + right) / 2 * scale;
  const baseline = height / 2 + (high + low) / 2 * scale;
  const svg = svgElement("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });
  if (large) {
    svg.append(svgElement("path", { class: "glyph-baseline", d: `M0 ${baseline}H${width}` }));
    const label = svgElement("text", { class: "glyph-baseline-label", x: 12, y: baseline + 16 });
    label.textContent = "Baseline";
    svg.append(label);
  }
  if (glyph.path) {
    svg.append(svgElement("path", {
      d: glyph.path,
      transform: `translate(${x} ${baseline}) scale(${scale} ${-scale})`,
      fill: "currentColor",
    }));
  }
  return svg;
}

function setDetails(glyph) {
  selected = glyph;
  name.textContent = glyph?.codes[0]?.name ?? glyph?.name ?? "No glyph selected";
  unicode.textContent = glyph
    ? glyph.codes.map((entry) => entry.code).join(" · ") || "No Unicode mapping"
    : "";
  metrics.replaceChildren();
  stage.replaceChildren();
  if (!glyph) return;

  stage.append(drawGlyph(glyph, true));
  if (!glyph.path) {
    const empty = document.createElement("span");
    empty.className = "glyph-no-outline";
    empty.textContent = "No visible outline";
    stage.append(empty);
  }
  const rows = [
    ["Glyph name", glyph.name],
    ["Glyph ID", glyph.id],
    ["Advance", `${glyph.advance} units`],
    ["Left sidebearing", `${glyph.lsb} units`],
    ["Units per em", inventory.unitsPerEm],
  ];
  if (glyph.bounds) rows.push(["Ink bounds", glyph.bounds.join(", ")]);
  for (const [label, value] of rows) {
    const row = document.createElement("div");
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = label;
    detail.textContent = value;
    row.append(term, detail);
    metrics.append(row);
  }
}

function chooseGlyph(index, focus = false) {
  for (const [i, { button }] of buttons.entries()) {
    button.tabIndex = i === index ? 0 : -1;
    button.setAttribute("aria-selected", String(i === index));
  }
  const choice = buttons[index];
  setDetails(choice?.glyph);
  if (focus && choice) choice.button.focus();
}

function renderGlyphs(preferredCode) {
  const query = search.value.trim().toLowerCase();
  const matches = inventory.glyphs.filter((glyph) =>
    !query || glyph.name.toLowerCase().includes(query) ||
    `gid ${glyph.id}`.includes(query) ||
    glyph.codes.some(({ code, name, char }) =>
      code.toLowerCase().includes(query) || name.toLowerCase().includes(query) || char === query),
  );
  buttons = matches.map((glyph, index) => {
    const button = document.createElement("button");
    const code = glyph.codes[0];
    const caption = document.createElement("span");
    button.type = "button";
    button.setAttribute("role", "option");
    button.setAttribute("aria-label", code
      ? `${code.name}, ${code.code}`
      : `${glyph.name}, glyph ${glyph.id}, no Unicode mapping`);
    caption.textContent = code?.code ?? `GID ${glyph.id}`;
    button.append(drawGlyph(glyph), caption);
    if (!glyph.path) button.classList.add("glyph-empty");
    button.addEventListener("click", () => chooseGlyph(index));
    return { button, glyph };
  });

  grid.replaceChildren(...buttons.map(({ button }) => button));
  grid.scrollTop = 0;
  count.textContent = matches.length === 0
    ? "No matching glyphs"
    : `${matches.length} of ${inventory.glyphs.length} glyphs`;
  const preferred = matches.findIndex((glyph) => glyph.codes.some(({ code }) => code === preferredCode));
  const index = Math.max(0, preferred);
  chooseGlyph(index);
  const button = buttons[index]?.button;
  if (button) grid.scrollTop = Math.max(0, button.offsetTop + button.offsetHeight - grid.clientHeight);
}

grid.addEventListener("keydown", (event) => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  const index = buttons.findIndex(({ button }) => button === event.target);
  if (index < 0) return;
  const columns = getComputedStyle(grid).gridTemplateColumns.split(" ").length;
  const targets = {
    ArrowLeft: index % columns ? index - 1 : -1,
    ArrowRight: (index + 1) % columns ? index + 1 : -1,
    ArrowUp: index - columns,
    ArrowDown: index + columns,
    Home: 0,
    End: buttons.length - 1,
  };
  const next = targets[event.key];
  if (!buttons[next] || next === index) return;
  event.preventDefault();
  chooseGlyph(next, true);
  buttons[next].button.scrollIntoView({ block: "nearest", inline: "nearest" });
});

search.addEventListener("input", () => {
  if (inventory) renderGlyphs(selected?.codes[0]?.code);
});

symbols.addEventListener("click", (event) => {
  const code = event.target.closest("button[data-code]")?.dataset.code;
  if (!code) return;
  search.value = code;
  renderGlyphs(code);
  search.focus();
});

export async function loadGlyphInventory(id, signal) {
  if (!cache.has(id)) {
    const response = await fetch(specimenUrl(`${encodeURIComponent(id)}.json`), { signal });
    if (!response.ok) throw new Error(`Glyph inventory: ${response.status}`);
    cache.set(id, await response.json());
  }
  return cache.get(id);
}

export async function showGlyphFace(id, label) {
  if (face.dataset.id === id && inventory) return;
  request?.abort();
  const controller = new AbortController();
  request = controller;
  const preferredCode = selected?.codes[0]?.code ?? "U+0915";
  inventory = undefined;
  renderCoverage();
  face.dataset.id = id;
  face.textContent = label;
  grid.setAttribute("aria-busy", "true");
  grid.replaceChildren();
  buttons = [];
  setDetails();
  renderReview();
  renderVocalicLSigns();
  renderDottedCircle();
  renderLlla();
  renderLetterPairs();
  renderSignSamples(shortVowelSigns);
  renderSignSamples(oeVowelSigns);
  renderSignSamples(awVowelSigns);
  renderSignSamples(ueVowelSigns);
  renderSignSamples(aNasalMarks);
  renderCandraE();
  renderDevanagariCoverage();
  omReview.hidden = true;
  omGrid.replaceChildren();
  count.textContent = "Loading glyphs…";
  try {
    const nextInventory = await loadGlyphInventory(id, controller.signal);
    if (controller.signal.aborted) return;
    inventory = nextInventory;
    inventory.glyphs.sort((a, b) => {
      const codeValue = (glyph) => glyph.codes[0]
        ? Number.parseInt(glyph.codes[0].code.slice(2), 16)
        : Infinity;
      return codeValue(a) - codeValue(b) || a.id - b.id;
    });
    renderGlyphs(preferredCode);
    renderReview(inventory.vocalicRR);
    renderVocalicLSigns(inventory.vocalicLSigns);
    renderDottedCircle(inventory.dottedCircle);
    renderLlla(inventory.llla);
    renderLetterPairs();
    renderSignSamples(shortVowelSigns, inventory.shortVowelSigns, "mai", 62);
    renderSignSamples(oeVowelSigns, inventory.oeVowelSigns, "mai", 62);
    renderSignSamples(awVowelSigns, inventory.awVowelSigns, "mai", 62);
    renderSignSamples(ueVowelSigns, inventory.ueVowelSigns, "ks", 49);
    renderSignSamples(aNasalMarks, inventory.aNasalMarks, "hi", 72);
    renderCandraE(inventory.candraE);
    renderDevanagariCoverage([...inventory.extensionCodes, ...inventory.repairedMappings]);
    const compareOm = id.startsWith("050-") && Boolean(inventory.dottedCircle);
    if (compareOm) renderOmReview(id, controller.signal);
    renderCoverage();
    if (pendingReviewAnchor) {
      const section = pendingReviewAnchor;
      pendingReviewAnchor = null;
      document.fonts.ready.then(() => {
        if (!section.hidden && location.hash === `#${section.id}`) section.scrollIntoView();
      });
    }
    grid.removeAttribute("aria-busy");
  } catch {
    if (controller.signal.aborted) return;
    count.textContent = `Could not load glyphs for ${label}.`;
    grid.removeAttribute("aria-busy");
  }
}
