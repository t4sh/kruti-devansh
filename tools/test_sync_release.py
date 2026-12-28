import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import sync_release as sync


def release(tag, *, draft=False, prerelease=True):
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease}


class ReleaseTests(unittest.TestCase):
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
                    sync.unpack(path, Path(tmp))
