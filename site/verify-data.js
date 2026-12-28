import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "./data-paths.js";

const snapshot = JSON.parse(readFileSync(join(dataDir, "specimen-manifest.json"), "utf8"));
const catalog = JSON.parse(readFileSync(join(dataDir, "catalog.json"), "utf8"));
const current = readFileSync("../current/RELEASE.txt", "utf8");
assert.ok(current.includes(`Release tag: ${snapshot.release}\n`), "Specimen release differs from current fonts");
assert.ok(current.includes(`SHA-256: ${snapshot.releaseSha256}\n`), "Approved release checksum differs");
assert.equal(catalog.length, 279);
assert.equal(new Set(catalog.map(({ id }) => id)).size, 279);
const expected = new Set(["catalog.json", "coverage-audit.csv", "om-review.json"]);
for (const entry of catalog) {
  expected.add(entry.file);
  expected.add(`${entry.id}.json`);
  const font = readFileSync(join("../current/TTF", entry.file));
  assert.equal(createHash("sha256").update(font).digest("hex"), entry.sha256, entry.file);
}
assert.deepEqual(new Set(Object.keys(snapshot.files)), expected);
for (const [name, digest] of Object.entries(snapshot.files)) {
  assert.equal(name.split("/").length, 1, "Snapshot entries must be plain filenames");
  assert.equal(createHash("sha256").update(readFileSync(join(dataDir, name))).digest("hex"), digest, name);
}
console.log(`Verified ${catalog.length} approved faces and ${expected.size} specimen files from ${snapshot.release}`);
