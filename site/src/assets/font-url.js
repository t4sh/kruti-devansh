export function specimenUrl(filename) {
  return new URL(`../specimen-fonts/${filename}`, import.meta.url).href;
}
