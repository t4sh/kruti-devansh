import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { outputDir, basePath } from "./data-paths.js";

const origin = new URL(`https://example.test${basePath}`);
const html = readFileSync(join(outputDir, "index.html"), "utf8");
function checkAsset(url, base = origin) {
  const absolute = new URL(url, base);
  assert.equal(absolute.origin, origin.origin);
  assert.ok(absolute.pathname.startsWith(basePath), `Asset escapes the site prefix: ${absolute}`);
  assert.ok(existsSync(join(outputDir, decodeURIComponent(absolute.pathname.slice(basePath.length)))), absolute.href);
}
for (const [, value] of html.matchAll(/(?:src|href)="([^"#]+)"/g)) checkAsset(value);
const css = readFileSync(join(outputDir, "assets/specimen.css"), "utf8");
for (const [, value] of css.matchAll(/url\("([^"#]+)"\)/g)) {
  checkAsset(value, new URL("assets/specimen.css", origin));
}
const catalog = JSON.parse(readFileSync(join(outputDir, "specimen-fonts/catalog.json"), "utf8"));
for (const { id, file } of catalog) {
  for (const asset of [file, `approved/${file}`, `${id}.json`]) {
    checkAsset(`specimen-fonts/${asset}`);
  }
}
for (const script of ["specimen.js", "glyph-viewer.js"]) {
  assert.doesNotMatch(readFileSync(join(outputDir, "assets", script), "utf8"), /["'`]\/(?:assets|specimen-fonts)\//);
}
assert.ok(existsSync(join(outputDir, ".nojekyll")));
console.log(`Verified HTML, CSS, glyph inventories and 558 font URLs under ${basePath}`);
