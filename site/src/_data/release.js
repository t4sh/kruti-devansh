import { readFileSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "../../data-paths.js";
import { assetRevision } from "../../asset-revision.js";
export default function () {
  const manifest = readFileSync(join(dataDir, "specimen-manifest.json"));
  const parts = [manifest, readFileSync("downloads/catalog.json"), ...[
    "specimen.bundle.js", "face-picker.bundle.js", "specimen.css",
  ].map((name) => readFileSync(join("src/assets", name)))];
  return { ...JSON.parse(manifest), revision: assetRevision(parts) };
}
