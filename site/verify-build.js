import assert from "node:assert/strict";
import { assetRevision } from "./asset-revision.js";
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
const notices = readFileSync(join(outputDir, "licenses/index.html"), "utf8");
for (const [, value] of notices.matchAll(/(?:src|href)="([^"#]+)"/g)) checkAsset(value);
const footer = /<footer>([\s\S]*?)<\/footer>/.exec(html)?.[1];
assert.ok(footer?.includes("Font notices"));
assert.doesNotMatch(footer, /Noto/);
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
const snapshot = JSON.parse(readFileSync(join(outputDir, "specimen-fonts/specimen-manifest.json"), "utf8"));
assert.equal(notices.includes("NotoSerifDevanagari-OFL.txt"), snapshot.usesPreviewExtensions !== false);
const downloads = JSON.parse(readFileSync(join(outputDir, "downloads/catalog.json"), "utf8"));
for (const collection of Object.values(downloads.collections)) checkAsset(`downloads/TTC/${collection.file}`);
const revision = assetRevision([
  readFileSync(join(outputDir, "specimen-fonts/specimen-manifest.json")),
  readFileSync(join(outputDir, "downloads/catalog.json")),
  ...["specimen.bundle.js", "face-picker.bundle.js", "specimen.css"].map((name) => readFileSync(join(outputDir, "assets", name))),
]);
assert.ok(html.includes(`name="specimen-revision" content="${revision}"`));
for (const [, asset] of html.matchAll(/(?:src|href)="([^"]+(?:\.js|\.css|coverage-audit\.csv)\?v=[^"]+)"/g)) {
  assert.equal(new URL(asset, origin).searchParams.get("v"), revision);
}
for (const [, font] of html.matchAll(/url\("([^"#]+\.ttf\?v=[^"]+)"\)/g)) {
  checkAsset(font);
  assert.equal(new URL(font, origin).searchParams.get("v"), revision);
}
assert.ok(html.includes(snapshot.release), "The displayed version differs from the specimen data");
assert.ok(html.includes(snapshot.release.includes("-beta.") ? "Beta specimen" : "Stable release"),
  "The release channel label differs from the specimen data");
assert.ok(existsSync(join(outputDir, ".nojekyll")));
console.log(`Verified HTML, CSS, glyph inventories and ${catalog.length * 2} font URLs under ${basePath}`);
