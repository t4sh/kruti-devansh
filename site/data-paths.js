import { resolve } from "node:path";
export const dataDir = resolve(process.env.SPECIMEN_DATA_DIR || "specimen-fonts");
export const outputDir = resolve(process.env.SPECIMEN_OUTPUT_DIR || "dist");
export const basePath = process.env.SITE_BASE_PATH || "/";
if (!/^\/(?:[a-zA-Z0-9_-]+\/)*$/.test(basePath)) {
  throw new Error("SITE_BASE_PATH must be a path starting and ending in a slash.");
}
