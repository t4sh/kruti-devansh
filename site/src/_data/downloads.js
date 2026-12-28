import { readFileSync } from "node:fs";
export default function () {
  return JSON.parse(readFileSync("downloads/catalog.json", "utf8"));
}
