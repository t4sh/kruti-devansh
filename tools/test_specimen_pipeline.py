"""Contracts for current-driven glyph regeneration and release-to-Pages wiring."""

import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(SITE / "tools"))
import build_specimen as specimen  # noqa: E402 -- load the sibling specimen tool directory
from build_downloads import build_downloads  # noqa: E402


def candidate(root, *, tag="v0.1.0-beta.2.specimen-test", advance_delta=0):
    """A new beta fixture, using one public approved face with a real metric edit."""
    filename = "Kruti-Devansh-010-Regular.ttf"
    with TTFont(ROOT / "current/TTF" / filename, recalcTimestamp=False) as font:
        rupee = font.getBestCmap()[0x20B9]
        advance, bearing = font["hmtx"][rupee]
        font["hmtx"][rupee] = (advance + advance_delta, bearing)
        stream = io.BytesIO()
        font.save(stream)
    write_candidate(root, tag, filename, stream.getvalue())
    return filename, advance + advance_delta


def write_candidate(root, tag, filename, payload):
    (root / "current/TTF").mkdir(parents=True)
    (root / "current/TTF" / filename).write_bytes(payload)
    (root / "current/SHA256SUMS").write_text(f"{specimen.sha(payload)}  ./TTF/{filename}\n")
    asset = f"Kruti-Devansh-{tag}.zip"
    folder = root / "releases" / tag
    folder.mkdir(parents=True)
    with ZipFile(folder / asset, "w") as package:
        package.writestr(f"TTF/{filename}", payload)
    digest = specimen.sha((folder / asset).read_bytes())
    (root / "current/RELEASE.txt").write_text(
        f"Release tag: {tag}\nAsset: {asset}\nSHA-256: {digest}\n"
    )


class CurrentTests(unittest.TestCase):
    def test_secondary_extension_mapping_prevents_preview_import(self):
        with TTFont(ROOT / "current/TTF/Kruti-Devansh-010-Regular.ttf") as font:
            for table in font["cmap"].tables:
                if table.isUnicode() and table.format != 14:
                    table.cmap = {
                        cp: name for cp, name in table.cmap.items()
                        if cp not in specimen.EXTENSION_CODEPOINTS
                    }
            self.assertTrue(specimen.needs_preview_extensions(font, "010 Regular"))
            font["cmap"].getcmap(0, 3).cmap[0xA8E0] = font.getBestCmap()[0x0926]
            with self.assertRaisesRegex(ValueError, "U[+]A8E0"):
                specimen.needs_preview_extensions(font, "010 Regular")

    def test_checked_in_current_is_complete_and_hash_verified(self):
        identity, fonts = specimen.current_release(ROOT)
        self.assertTrue(fonts)
        self.assertEqual(len(fonts), len(list((ROOT / "current/TTF").glob("*.ttf"))))
        self.assertIn(identity["release"], (ROOT / "current/RELEASE.txt").read_text())

    def test_bad_font_checksum_leaves_previous_generated_data_intact(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            name, _ = candidate(root)
            (root / "current/TTF" / name).write_bytes(b"corrupted")
            output = root / "site/specimen-fonts"
            output.mkdir(parents=True)
            sentinel = output / "previous.json"
            sentinel.write_text("keep the last successful data")
            with self.assertRaisesRegex(ValueError, "Current TTF checksum mismatch"):
                specimen.generate(root, output, Path("not-needed.zip"), "not-needed")
            self.assertEqual(sentinel.read_text(), "keep the last successful data")

    def test_valid_font_checksum_cannot_hide_a_release_archive_mismatch(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            name, _ = candidate(root)
            path = root / "current/TTF" / name
            path.write_bytes(path.read_bytes() + b"changed")
            (root / "current/SHA256SUMS").write_text(
                f"{specimen.sha(path.read_bytes())}  ./TTF/{name}\n"
            )
            with self.assertRaisesRegex(ValueError, "differs from its release archive"):
                specimen.current_release(root)

    def test_current_folder_cannot_include_unmanaged_fonts(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            candidate(root)
            (root / "current/TTF/unmanaged.ttf").write_bytes(b"font")
            with self.assertRaisesRegex(ValueError, "differs from SHA256SUMS"):
                specimen.current_release(root)


class RegenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.filename, cls.advance = candidate(cls.root, advance_delta=17)
        cls.output = cls.root / "site/specimen-fonts"
        shaper = shutil.which("hb-shape")
        if not shaper:
            raise RuntimeError("Install HarfBuzz with Unicode 18 data before running these tests")
        cls.shaper = shaper
        specimen.generate(cls.root, cls.output, None, shaper)
        build_downloads(cls.root, cls.root / "site/downloads")

    def test_complete_extensions_preserve_release_bytes_without_reference(self):
        # Reuse a fully mapped fixture so this also runs before the first native release.
        data = (self.output / self.filename).read_bytes()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            write_candidate(root, "v0.1.0-beta.2.native-test", self.filename, data)
            output = root / "site/specimen-fonts"
            manifest = specimen.generate(root, output, root / "missing.zip", self.shaper)
            self.assertFalse(manifest["usesPreviewExtensions"])
            self.assertEqual((output / self.filename).read_bytes(), data)
            self.assertEqual((output / "approved" / self.filename).read_bytes(), data)
            inventory = json.loads((output / "010-Regular.json").read_text())
            self.assertEqual(len(inventory["alternateDDDA"]), 112)

    def test_partial_extensions_fail_before_import_or_replacement(self):
        with TTFont(self.output / self.filename) as font:
            for table in font["cmap"].tables:
                table.cmap.pop(0xA8E0, None)
            data = specimen.font_bytes(font)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            write_candidate(root, "v0.1.0-beta.2.partial-test", self.filename, data)
            output = root / "site/specimen-fonts"
            with self.assertRaisesRegex(ValueError, "partial extension coverage, missing U[+]A8E0"):
                specimen.generate(root, output, root / "missing.zip", self.shaper)
            self.assertFalse(output.exists())

    def test_empty_native_extension_stops_generation(self):
        with TTFont(self.output / self.filename) as font:
            font["glyf"][font.getBestCmap()[0x11B0A]] = TTGlyphPen(None).glyph()
            data = specimen.font_bytes(font)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            write_candidate(root, "v0.1.0-beta.2.empty-test", self.filename, data)
            output = root / "site/specimen-fonts"
            with self.assertRaisesRegex(ValueError, "U[+]11B0A"):
                specimen.generate(root, output, None, self.shaper)
            self.assertFalse(output.exists())

    def test_new_release_regenerates_version_glyph_metrics_outlines_and_layouts(self):
        snapshot = json.loads((self.output / "specimen-manifest.json").read_text())
        catalog = json.loads((self.output / "catalog.json").read_text())
        glyphs = json.loads((self.output / "010-Regular.json").read_text())
        self.assertEqual(snapshot["release"], "v0.1.0-beta.2.specimen-test")
        self.assertEqual(
            catalog[0]["sha256"],
            specimen.sha((self.root / "current/TTF" / self.filename).read_bytes()),
        )
        rupee = next(g for g in glyphs["glyphs"] if any(c["char"] == "₹" for c in g["codes"]))
        self.assertEqual(rupee["advance"], self.advance)
        self.assertTrue(rupee["path"])
        self.assertTrue(glyphs["dottedCircle"])
        self.assertEqual(len(glyphs["alternateDDDA"]), 112)
        self.assertFalse(glyphs["coverage"]["missingDevanagari"])
        self.assertEqual(
            (self.output / "approved" / self.filename).read_bytes(),
            (self.root / "current/TTF" / self.filename).read_bytes(),
        )

    def test_javascript_verifier_rejects_a_stale_glyph_inventory(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(self.root / "current", root / "current")
            site = root / "site"
            shutil.copytree(self.output, site / "specimen-fonts")
            shutil.copytree(self.root / "site/downloads", site / "downloads")
            for name in ("package.json", "data-paths.js", "verify-data.js"):
                shutil.copyfile(SITE / name, site / name)
            node = os.environ.get("NODE_BINARY") or shutil.which("node")
            result = subprocess.run([node, "verify-data.js"], cwd=site, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            inventory = site / "specimen-fonts/010-Regular.json"
            inventory.write_text(inventory.read_text() + "\n")
            result = subprocess.run([node, "verify-data.js"], cwd=site, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"010-Regular.json", result.stderr)


class DownloadTests(unittest.TestCase):
    def test_exact_collection_bytes_and_membership_come_from_current_archive(self):
        with TemporaryDirectory() as folder:
            output = Path(folder) / "downloads"
            manifest = build_downloads(ROOT, output)
            self.assertEqual(
                set(manifest["faces"]),
                {
                    p.stem.removeprefix("Kruti-Devansh-")
                    for p in (ROOT / "current/TTF").glob("*.ttf")
                },
            )
            collection = manifest["faces"]["010-Wide"]["collection"]
            self.assertEqual(collection, "Kruti-Devansh-010.ttc")
            self.assertTrue(
                {"010-Regular", "010-Bold", "010-Wide"}
                <= set(manifest["collections"][collection]["faces"])
            )
            asset = (
                (ROOT / "current/RELEASE.txt").read_text().splitlines()[1].removeprefix("Asset: ")
            )
            with ZipFile(ROOT / "releases" / manifest["release"] / asset) as package:
                for filename in manifest["collections"]:
                    self.assertEqual(
                        (output / "TTC" / filename).read_bytes(), package.read(f"TTC/{filename}")
                    )

    def test_face_without_collection_has_no_ttc_download(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            candidate(root)
            manifest = build_downloads(root, root / "site/downloads")
            self.assertIsNone(manifest["faces"]["010-Regular"]["collection"])
            self.assertEqual(manifest["collections"], {})

    def test_collection_cannot_link_a_face_outside_current(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            candidate(root)
            tag = "v0.1.0-beta.2.specimen-test"
            asset = f"Kruti-Devansh-{tag}.zip"
            archive = root / "releases" / tag / asset
            current_asset = (
                (ROOT / "current/RELEASE.txt").read_text().splitlines()[1].removeprefix("Asset: ")
            )
            current_tag = (
                (ROOT / "current/RELEASE.txt")
                .read_text()
                .splitlines()[0]
                .removeprefix("Release tag: ")
            )
            with (
                ZipFile(ROOT / "releases" / current_tag / current_asset) as source,
                ZipFile(archive, "a") as target,
            ):
                target.writestr(
                    "TTC/Kruti-Devansh-050.ttc", source.read("TTC/Kruti-Devansh-050.ttc")
                )
            (root / "current/RELEASE.txt").write_text(
                f"Release tag: {tag}\nAsset: {asset}\n"
                f"SHA-256: {specimen.sha(archive.read_bytes())}\n"
            )
            with self.assertRaisesRegex(ValueError, "Unknown or repeated face"):
                build_downloads(root, root / "site/downloads")


if __name__ == "__main__":
    unittest.main()
