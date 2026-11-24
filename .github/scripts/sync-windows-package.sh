#!/usr/bin/env bash
set -euo pipefail

repo="${GITHUB_REPOSITORY:-t4sh/kruti-devansh}"
root="$(git rev-parse --show-toplevel)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

gh api --paginate "repos/$repo/releases?per_page=100" | jq -s 'add' > "$scratch/releases.json"
release_list="$scratch/releases.json"

sync_release() {
  local tag="$1"
  local expected_prerelease="$2"
  local details asset_name asset_digest asset_count destination workdir filename extracted report_dir font_dir font_file

  if [[ ! "$tag" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
    printf 'Invalid release tag: %s\n' "$tag" >&2
    return 1
  fi

  workdir="$scratch/$tag"
  mkdir -p "$workdir/download" "$workdir/extracted"
  details="$workdir/release.json"
  gh api "repos/$repo/releases/tags/$tag" > "$details"
  jq -e --arg tag "$tag" --argjson prerelease "$expected_prerelease" \
    '.tag_name == $tag and .draft == false and .prerelease == $prerelease' \
    "$details" >/dev/null

  asset_count="$(jq '[.assets[] | select(.name | startswith("Kruti-Devansh-") and endswith(".zip"))] | length' "$details")"
  if [[ "$asset_count" != 1 ]]; then
    printf 'Expected one Kruti Devansh Windows ZIP for %s, found %s\n' "$tag" "$asset_count" >&2
    return 1
  fi
  asset_name="$(jq -r '.assets[] | select(.name | startswith("Kruti-Devansh-") and endswith(".zip")) | .name' "$details")"
  asset_digest="$(jq -r --arg name "$asset_name" '.assets[] | select(.name == $name) | .digest // empty' "$details")"
  if [[ ! "$asset_digest" =~ ^sha256:[a-f0-9]{64}$ ]]; then
    printf 'Release asset has no trusted SHA-256 digest: %s\n' "$asset_name" >&2
    return 1
  fi

  if [[ "$expected_prerelease" == true ]]; then
    destination="$root/previews/$tag"
  else
    destination="$root/current"
  fi

  gh release download "$tag" --repo "$repo" --pattern "$asset_name" --dir "$workdir/download"
  filename="$workdir/download/$asset_name"
  if [[ ! -s "$filename" ]]; then
    printf 'Downloaded release asset is missing: %s\n' "$asset_name" >&2
    return 1
  fi
  if [[ "sha256:$(shasum -a 256 "$filename" | cut -d ' ' -f 1)" != "$asset_digest" ]]; then
    printf 'Release asset digest mismatch: %s\n' "$asset_name" >&2
    return 1
  fi

  unzip -q "$filename" -d "$workdir/extracted"
  extracted="$workdir/extracted"
  font_dir="$extracted/TTF"
  if [[ ! -d "$font_dir" ]]; then
    font_dir="$extracted/Fonts"
  fi
  font_file="$(find "$font_dir" -maxdepth 1 -type f -name '*.ttf' -print -quit 2>/dev/null || true)"
  if [[ ! -d "$font_dir" || -z "$font_file" ]]; then
    printf 'Release archive has no TTF fonts: %s\n' "$asset_name" >&2
    return 1
  fi

  mkdir -p "$(dirname "$destination")"
  if [[ -d "$destination" ]]; then
    find "$destination" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
  else
    mkdir -p "$destination"
  fi
  cp -R "$extracted/." "$destination/"
  if [[ ! -d "$destination/TTF" && -d "$destination/Fonts" ]]; then
    mv "$destination/Fonts" "$destination/TTF"
  fi
  if [[ ! -d "$destination/TTF" ]]; then
    printf 'Could not normalize TTF directory for release %s\n' "$tag" >&2
    return 1
  fi
  (
    cd "$destination"
    find . -type f \( -iname '*.ttf' -o -iname '*.ttc' \) -print0 \
      | LC_ALL=C sort -z | xargs -0 -r sha256sum -- > SHA256SUMS
  )
  printf 'Release tag: %s\nAsset: %s\nSHA-256: %s\n' "$tag" "$asset_name" "${asset_digest#sha256:}" > "$destination/RELEASE.txt"

  report_dir="$root/reports/completeness/$tag"
  python3 "$root/tools/grade_completeness.py" --fonts "$font_dir" \
    --output "$report_dir" --label "$tag"
}

latest_stable="$(gh api "repos/$repo/releases/latest" | jq -r '.tag_name')"
if [[ -z "$latest_stable" ]]; then
  printf 'No published stable release found\n' >&2
  exit 1
fi
sync_release "$latest_stable" false

while IFS= read -r tag; do
  if [[ -n "$tag" ]]; then
    sync_release "$tag" true
  fi
done < <(jq -r '.[] | select(.draft == false and .prerelease == true and (.assets | length > 0)) | .tag_name' "$release_list")
