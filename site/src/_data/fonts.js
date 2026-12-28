import { readFileSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "../../data-paths.js";
export default function () {
  return JSON.parse(readFileSync(join(dataDir, "catalog.json"), "utf8"));
}
