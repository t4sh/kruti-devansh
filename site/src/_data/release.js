import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "../../data-paths.js";
export default function () {
  const manifest = readFileSync(join(dataDir, "specimen-manifest.json"), "utf8");
  return { ...JSON.parse(manifest), revision: createHash("sha256").update(manifest).digest("hex") };
}
