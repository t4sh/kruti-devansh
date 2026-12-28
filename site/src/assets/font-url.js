export function specimenUrl(filename) {
  const url = new URL(`../specimen-fonts/${filename}`, import.meta.url);
  url.searchParams.set("v", document.querySelector('meta[name="specimen-revision"]').content);
  return url.href;
}
