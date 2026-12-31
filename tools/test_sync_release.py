import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2FlavorData

import sync_release as sync


def release(tag, *, draft=False, prerelease=True):
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease}


class ReleaseTests(unittest.TestCase):
    def test_release_inventory_changes_only_from_beta_three(self):
        for tag in ("v0.1.0-beta.1", "v0.1.0-beta.2.native-outlines"):
            self.assertEqual(sync.inventory(tag), (279, 238))
        for tag in ("v0.1.0-beta.3.hardening", "v0.1.0-beta.10", "v1.0.0"):
            self.assertEqual(sync.inventory(tag), (282, 241))

    def test_published_stable_wins_numerically_and_cannot_be_downgraded(self):
        winner = release("v1.10.0", prerelease=False)
        beta = release("v0.99.0-beta.42")
        self.assertEqual(sync.latest([
            beta, winner, release("v1.9.99", prerelease=False),
            release("v2.0.0", draft=True, prerelease=False),
            release("v3.0.0"), release("v4.0.0-rc.1"), release("v0.1.0-beta.3", prerelease=False),
        ]), winner)
        self.assertEqual(sync.latest([beta, release("v1.0.0", prerelease=False)])["tag_name"], "v1.0.0")
        for tag in ("v01.0.0", "v1.01.0", "v1.0.00", "v0.0.2", "v1.0", "v1.0.0-rc.1"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                sync.version(tag)
        with TemporaryDirectory() as directory, patch.object(sync, "ROOT", Path(directory)):
            marker = Path(directory) / "current/RELEASE.txt"
            marker.parent.mkdir()
            marker.write_text("Release tag: v1.0.0\n")
            sync.promote(beta["tag_name"], None, None, None)
            self.assertEqual(marker.read_text(), "Release tag: v1.0.0\n")

    def test_stable_requires_final_version_in_all_names(self):
        with TTFont(sync.ROOT / "current/TTF/Kruti-Devansh-010-Regular.ttf") as font:
            font["head"].fontRevision = 1.0
            versions = [n for n in font["name"].names if n.nameID == 5]
            for record in versions:
                record.string = "Version 1.000"
            sync.verify_stable_identity(font)
            for label in ("Version 1.000; Beta 3", "Version 0.300", "Version 1.000; RC1"):
                versions[-1].string = label
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Non-stable"):
                    sync.verify_stable_identity(font)
            versions[-1].string = "Version 1.000"
            font["head"].fontRevision = 0.3
            with self.assertRaisesRegex(ValueError, "Non-stable"):
                sync.verify_stable_identity(font)

    def test_webfonts_must_match_their_desktop_fonts(self):
        face = "TTF/Kruti-Devansh-010-Regular.ttf"
        web = "WOFF2/Kruti-Devansh-010-Regular.woff2"
        data = (sync.ROOT / "current" / face).read_bytes()
        with TTFont(BytesIO(data), recalcTimestamp=False) as font:
            font.flavor = "woff2"
            font.flavorData = WOFF2FlavorData(transformedTables=set())
            stream = BytesIO()
            font.save(stream)
        with ZipFile(BytesIO(), "w") as archive:
            archive.writestr(face, data)
            with self.assertRaisesRegex(ValueError, "WOFF2"):
                sync.verify_webfonts(archive, required=True)
            sync.verify_webfonts(archive, required=False)
            archive.writestr(web, stream.getvalue())
            sync.verify_webfonts(archive, required=True)
        with ZipFile(BytesIO(), "w") as archive:
            archive.writestr(face, (sync.ROOT / "current/TTF/Kruti-Devansh-010-Bold.ttf").read_bytes())
            archive.writestr(web, stream.getvalue())
            with self.assertRaisesRegex(ValueError, "WOFF2"):
                sync.verify_webfonts(archive, required=True)

    def test_older_edit_and_draft_cannot_override_latest_beta(self):
        winner = release("v0.1.0-beta.10.spacing")
        candidates = [
            winner,
            release("v0.1.0-beta.11.reph", draft=True),
            release("v0.1.0-beta.9"),
            release("v0.0.3-vowel-spacing-review-r4"),
            release("v0.0.2", prerelease=False),
        ]
        self.assertEqual(sync.latest(candidates), winner)
        self.assertIsNone(sync.latest(candidates[-2:]))

    def test_same_number_cannot_be_reused(self):
        with self.assertRaisesRegex(ValueError, "Conflicting beta"):
            sync.latest([release("v0.1.0-beta.2.one"), release("v0.1.0-beta.2.two")])

    def test_wrong_digest_cannot_replace_active_package(self):
        with TemporaryDirectory() as directory, patch.object(sync, "ROOT", Path(directory)):
            stage = Path(directory)
            (stage / "current").mkdir()
            (stage / "current/RELEASE.txt").write_text("Release tag: v0.1.0-beta.1\n")
            archive = stage / "Kruti-Devansh-v0.1.0-beta.1.zip"
            archive.write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "digest"):
                sync.promote("v0.1.0-beta.1", archive, "0" * 64, stage)

    def test_unsafe_duplicate_and_incomplete_packages_fail(self):
        for entries in [
            ["TTF/../outside.ttf"],
            ["TTF/Kruti-Devansh-A.ttf", "TTF/Kruti-Devansh-a.ttf"],
            ["Test-text.txt"],
        ]:
            with self.subTest(entries=entries), TemporaryDirectory() as tmp:
                path = Path(tmp) / "test.zip"
                with ZipFile(path, "w") as archive:
                    for member in entries:
                        archive.writestr(member, b"invalid")
                with self.assertRaises(ValueError):
                    sync.unpack(path, Path(tmp), tag="v0.1.0-beta.3.hardening")
