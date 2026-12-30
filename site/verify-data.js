import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "./data-paths.js";

const digest = (data) => createHash("sha256").update(data).digest("hex");
const snapshot = JSON.parse(readFileSync(join(dataDir, "specimen-manifest.json"), "utf8"));
const catalog = JSON.parse(readFileSync(join(dataDir, "catalog.json"), "utf8"));
const current = readFileSync("../current/RELEASE.txt", "utf8").replaceAll("\r\n", "\n");
assert.ok(current.includes(`Release tag: ${snapshot.release}\n`), "Specimen release differs from current fonts");
assert.ok(current.includes(`SHA-256: ${snapshot.releaseSha256}\n`), "Approved release checksum differs");
const sums = readFileSync("../current/SHA256SUMS");
if (snapshot.currentManifestSha256) {
  assert.equal(digest(sums), snapshot.currentManifestSha256, "Current font manifest changed");
}
const checksums = new Map(sums.toString().trim().split(/\r?\n/).map((line) => {
  const match = /^([0-9a-f]{64})  \.\/TTF\/(Kruti-Devansh-[A-Za-z0-9-]+\.ttf)$/.exec(line);
  assert.ok(match, "Malformed current checksum entry");
  return [match[2], match[1]];
}));
assert.ok(catalog.length > 0, "No current faces");
assert.equal(new Set(catalog.map(({ id }) => id)).size, catalog.length);
assert.deepEqual(new Set(catalog.map(({ file }) => file)), new Set(checksums.keys()));
assert.deepEqual(new Set(readdirSync("../current/TTF")), new Set(checksums.keys()));
const expected = new Set(["catalog.json", "coverage-audit.csv", "om-review.json"]);
for (const entry of catalog) {
  assert.match(entry.id, /^[A-Za-z0-9-]+$/);
  assert.equal(entry.file, `Kruti-Devansh-${entry.id}.ttf`);
  expected.add(entry.file);
  expected.add(`${entry.id}.json`);
  assert.equal(entry.sha256, checksums.get(entry.file), "Stale catalog font checksum");
  for (const folder of ["../current/TTF", join(dataDir, "approved")]) {
    assert.equal(digest(readFileSync(join(folder, entry.file))), entry.sha256, entry.file);
  }
}
assert.deepEqual(new Set(Object.keys(snapshot.files)), expected);
if (snapshot.usesPreviewExtensions !== undefined) {
  const hasPreviewCopies = catalog.some(({ file, sha256 }) => snapshot.files[file] !== sha256);
  assert.equal(snapshot.usesPreviewExtensions, hasPreviewCopies, "Specimen extension notice differs from font assets");
}
for (const [name, hash] of Object.entries(snapshot.files)) {
  assert.match(name, /^[A-Za-z0-9.-]+$/, "Snapshot entries must be plain filenames");
  assert.equal(digest(readFileSync(join(dataDir, name))), hash, name);
}
console.log(`Verified ${catalog.length} current faces and ${expected.size} regenerated specimen files from ${snapshot.release}`);

const downloads = JSON.parse(readFileSync("downloads/catalog.json", "utf8"));
assert.equal(downloads.release, snapshot.release, "Download release differs from the specimen");
assert.equal(downloads.releaseSha256, snapshot.releaseSha256);
assert.equal(downloads.currentManifestSha256, digest(sums));
assert.deepEqual(new Set(Object.keys(downloads.faces)), new Set(catalog.map(({ id }) => id)));
const members = new Set();
for (const [filename, collection] of Object.entries(downloads.collections)) {
  assert.match(filename, /^Kruti-Devansh-[A-Za-z0-9-]+\.ttc$/);
  assert.equal(collection.file, filename);
  assert.ok(collection.faces.length > 0);
  assert.equal(collection.styleCount, collection.faces.length);
  assert.equal(digest(readFileSync(join("downloads/TTC", filename))), collection.sha256, filename);
  for (const id of collection.faces) {
    assert.ok(downloads.faces[id], "Collection includes a face outside current");
    assert.ok(!members.has(id), "Face belongs to multiple collections");
    members.add(id);
    assert.equal(downloads.faces[id].collection, filename);
  }
}
for (const entry of catalog) {
  const face = downloads.faces[entry.id];
  assert.equal(face.ttf, entry.file);
  assert.equal(face.sha256, entry.sha256);
  assert.equal(Boolean(face.collection), members.has(entry.id));
}
console.log(`Verified download membership and hashes for ${Object.keys(downloads.collections).length} family TTCs`);
