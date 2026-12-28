import { existsSync } from "node:fs";
import { join } from "node:path";
import { dataDir, outputDir, basePath } from "./data-paths.js";
import { ComputerIcon, Download04Icon, Moon02Icon, Sun03Icon } from "@hugeicons/core-free-icons";

export default function (config) {
  config.addGlobalData("downloadIcon", Download04Icon);
  config.addGlobalData("themeIcons", [
    { mode: "light dark", icon: ComputerIcon },
    { mode: "light", icon: Sun03Icon },
    { mode: "dark", icon: Moon02Icon },
  ]);
  config.addPassthroughCopy({ "src/assets": "assets" });
  config.addPassthroughCopy({ [dataDir]: "specimen-fonts" });
  if (!existsSync(join(dataDir, "approved"))) {
    config.addPassthroughCopy({ "../current/TTF": "specimen-fonts/approved" });
  }
  config.addPassthroughCopy({ "downloads": "downloads" });
  config.addPassthroughCopy({ "public": "." });
  config.addPassthroughCopy({
    "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2": "assets/inter.woff2",
  });
  return { pathPrefix: basePath, dir: { input: "src", output: outputDir } };
}
