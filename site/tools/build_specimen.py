# SPDX-License-Identifier: Apache-2.0
"""Regenerate the complete public specimen from the verified current release."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import urllib.request
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from specimen_extensions import (
    EXTENSION_CODEPOINTS,
    REFERENCE_FILENAME,
    REFERENCE_SHA256,
    add_extension_blocks,
    load_extension_sources,
)
from specimen_reviews import (
    alternate_ddda_layout,
    check_extension_block_shaping,
    font_bytes,
    glyph_inventory,
    review_approved,
)

SITE = Path(__file__).resolve().parents[1]
REFERENCE_URL = (
    "https://github.com/notofonts/devanagari/releases/download/"
    f"NotoSerifDevanagari-v2.006/{REFERENCE_FILENAME}"
)
FONT_NAME = re.compile(r"Kruti-Devansh-([A-Za-z0-9-]+)\.ttf", re.ASCII)
DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def current_release(root):
    current = root / "current"
    lines = (current / "RELEASE.txt").read_text().splitlines()
    if len(lines) != 3:
        raise ValueError("Expected the current release tag, asset and checksum")
    keys = ("Release tag: ", "Asset: ", "SHA-256: ")
    if any(not line.startswith(key) for line, key in zip(lines, keys, strict=True)):
        raise ValueError("Malformed current release record")
    tag, asset, digest = (line[len(key) :] for line, key in zip(lines, keys, strict=True))
    if (
        not re.fullmatch(r"v[0-9A-Za-z.-]+", tag)
        or asset != f"Kruti-Devansh-{tag}.zip"
        or not DIGEST.fullmatch(digest)
    ):
        raise ValueError("Invalid current release identity")
    archive = root / "releases" / tag / asset
    if archive.is_symlink() or sha(archive.read_bytes()) != digest:
        raise ValueError("Current release archive checksum mismatch")
    sums = (current / "SHA256SUMS").read_bytes()
    fonts = {}
    for line in sums.decode().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./TTF/(Kruti-Devansh-[A-Za-z0-9-]+\.ttf)", line)
        if not match or match[2] in fonts:
            raise ValueError("Invalid or duplicate current TTF checksum entry")
        fonts[match[2]] = match[1]
    actual = {p.name for p in (current / "TTF").iterdir()}
    if not fonts or actual != fonts.keys():
        raise ValueError("Current TTF folder differs from SHA256SUMS")
    for name, expected in fonts.items():
        path = current / "TTF" / name
        if path.is_symlink() or sha(path.read_bytes()) != expected:
            raise ValueError(f"Current TTF checksum mismatch: {name}")
    with ZipFile(archive) as package:
        for name, expected in fonts.items():
            if sha(package.read(f"TTF/{name}")) != expected:
                raise ValueError(f"Current differs from its release archive: {name}")
    return {"release": tag, "releaseSha256": digest, "currentManifestSha256": sha(sums)}, fonts


def reference_archive():
    supplied = os.environ.get("NOTO_ARCHIVE")
    if supplied:
        return Path(supplied)
    cache = SITE / ".cache"
    cache.mkdir(exist_ok=True)
    destination = cache / REFERENCE_FILENAME
    if not destination.exists() or sha(destination.read_bytes()) != REFERENCE_SHA256:
        with urllib.request.urlopen(REFERENCE_URL, timeout=60) as response:
            data = response.read()
        if sha(data) != REFERENCE_SHA256:
            raise ValueError("Noto reference download checksum mismatch")
        temporary = destination.with_suffix(".download")
        temporary.write_bytes(data)
        temporary.replace(destination)
    return destination


def needs_preview_extensions(font, face):
    cmap = font.getBestCmap()
    missing = [cp for cp in EXTENSION_CODEPOINTS if cp not in cmap]
    if not missing:
        return False
    if len(missing) != len(EXTENSION_CODEPOINTS):
        raise ValueError(f"{face}: partial extension coverage, missing U+{missing[0]:04X}")
    # Import writes to every Unicode map. Reject secondary-only mappings
    # before that write can conceal an inconsistent source font.
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format != 14:
            existing = table.cmap.keys() & EXTENSION_CODEPOINTS
            if existing:
                raise ValueError(f"{face}: secondary extension mapping U+{min(existing):04X}")
    return True


def generate(root, output, reference, shaper):
    identity, fonts = current_release(root)
    catalog, audit, om_styles = [], [], []
    if output.is_symlink():
        raise ValueError("Specimen output cannot be a symlink")
    output = output.resolve()
    if (
        output == root.resolve()
        or root.resolve() in output.parents
        and "current" in output.relative_to(root.resolve()).parts
    ):
        raise ValueError("Specimen output must not replace the current release")
    if output.exists() and not (output / "specimen-manifest.json").is_file():
        raise ValueError("Refusing to replace a folder that is not generated specimen data")
    references = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".specimen-build-", dir=output.parent) as temporary:
            stage = Path(temporary) / "data"
            stage.mkdir()
            approved = stage / "approved"
            approved.mkdir()
            for filename, digest in sorted(fonts.items()):
                data = (root / "current/TTF" / filename).read_bytes()
                if sha(data) != digest:
                    raise ValueError(f"Current changed during generation: {filename}")
                face_id = FONT_NAME.fullmatch(filename)[1]
                face = face_id.replace("-", " ")
                with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
                    review = review_approved(font, data, face)
                    (approved / filename).write_bytes(data)
                    if needs_preview_extensions(font, face):
                        if not references:
                            references = load_extension_sources(reference or reference_archive())
                        add_extension_blocks(font, references)
                        extended = font_bytes(font)
                    else:
                        extended = data
                    check_extension_block_shaping(font, data, extended)
                inventory = glyph_inventory(extended)
                coverage = inventory["coverage"]
                if any(
                    coverage[k]
                    for k in ("missingDevanagari", "missingSymbols", "unicodeDisagreements")
                ):
                    raise ValueError(
                        f"{face}: incomplete glyph coverage or inconsistent Unicode maps"
                    )
                review["repairedMappings"] = [
                    f"U+{cp:04X}" for cp in sorted(review["repairedMappings"])
                ]
                inventory.update(review)
                font_path = stage / filename
                font_path.write_bytes(extended)
                inventory["alternateDDDA"] = alternate_ddda_layout(shaper, font_path, inventory)
                (stage / f"{face_id}.json").write_text(
                    json.dumps(inventory, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                catalog.append({"label": face, "id": face_id, "file": filename, "sha256": digest})
                audit.append(
                    {
                        "Face": face,
                        "Missing Devanagari": " ".join(coverage["missingDevanagari"]),
                        "Missing review symbols": " ".join(coverage["missingSymbols"]),
                        "Unicode cmap disagreements": " ".join(coverage["unicodeDisagreements"]),
                        "Repaired mapping outlines": " ".join(review["repairedMappings"]),
                        "Unencoded outlines": coverage["unencodedOutlines"],
                    }
                )
                if face_id.startswith("050-"):
                    om = next(g for g in inventory["glyphs"] if g["name"] == "uni0950")
                    om_styles.append(
                        {"id": face_id, "label": face.removeprefix("050 "), "glyph": om}
                    )
            catalog.sort(key=lambda entry: entry["label"])
            style_order = ("Regular", "Thin", "Bold", "Italic", "Bold Italic", "Condensed", "Wide")
            om_styles.sort(key=lambda entry: style_order.index(entry["label"]))
            (stage / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
            (stage / "om-review.json").write_text(json.dumps(om_styles, ensure_ascii=False) + "\n")
            with (stage / "coverage-audit.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(audit[0]))
                writer.writeheader()
                writer.writerows(audit)
            identity_after, fonts_after = current_release(root)
            if (identity, fonts) != (identity_after, fonts_after):
                raise ValueError("Current release changed during specimen generation")
            identity["usesPreviewExtensions"] = bool(references)
            identity["files"] = {
                p.name: sha(p.read_bytes()) for p in sorted(stage.iterdir()) if p.is_file()
            }
            (stage / "specimen-manifest.json").write_text(json.dumps(identity, indent=2) + "\n")
            if output.exists():
                output.rename(Path(temporary) / "previous")
            try:
                stage.rename(output)
            except OSError:
                previous = Path(temporary) / "previous"
                if previous.exists():
                    previous.rename(output)
                raise
    finally:
        for font in references.values():
            font.close()
    print(f"Regenerated {len(catalog)} fonts and glyph inventories from {identity['release']}")
    return identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=SITE.parent)
    parser.add_argument("--output", type=Path, default=SITE / "specimen-fonts")
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    shaper = shutil.which("hb-shape")
    if not shaper:
        raise SystemExit(
            "Install HarfBuzz with Unicode 18 data (14.5 or newer); see site/README.md."
        )
    generate(args.repo_root, args.output, args.reference, shaper)


if __name__ == "__main__":
    main()
