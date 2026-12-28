# SPDX-License-Identifier: Apache-2.0
"""Stage exact family collections from the current approved release for download."""

import io
import json
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from build_specimen import SITE, current_release, sha
from fontTools.ttLib import TTCollection, TTFont

COLLECTION = re.compile(r"TTC/(Kruti-Devansh-([A-Za-z0-9-]+)\.ttc)", re.ASCII)


def build_downloads(root, output):
    identity, fonts = current_release(root)
    by_postscript, faces = {}, {}
    for filename, digest in sorted(fonts.items()):
        face_id = filename.removeprefix("Kruti-Devansh-").removesuffix(".ttf")
        with TTFont(root / "current/TTF" / filename, lazy=True) as font:
            postscript = font["name"].getDebugName(6)
        if not postscript or postscript in by_postscript:
            raise ValueError("Current TTFs must have unique PostScript names")
        by_postscript[postscript] = face_id
        faces[face_id] = {"ttf": filename, "sha256": digest, "collection": None}
    if output.is_symlink():
        raise ValueError("Download output cannot be a symlink")
    if output.exists() and not (output / "catalog.json").is_file():
        raise ValueError("Refusing to replace a folder that is not generated downloads")
    output.parent.mkdir(parents=True, exist_ok=True)
    collections = {}
    with tempfile.TemporaryDirectory(prefix=".downloads-build-", dir=output.parent) as temporary:
        stage = Path(temporary) / "data"
        (stage / "TTC").mkdir(parents=True)
        lines = (root / "current/RELEASE.txt").read_text().splitlines()
        archive = root / "releases" / identity["release"] / lines[1].removeprefix("Asset: ")
        with ZipFile(archive) as package:
            for member in package.namelist():
                if not member.lower().endswith(".ttc"):
                    continue
                match = COLLECTION.fullmatch(member)
                if not match or match[1] in collections:
                    raise ValueError(f"Unexpected or duplicate collection path: {member}")
                data = package.read(member)
                with TTCollection(io.BytesIO(data)) as collection:
                    members = []
                    for font in collection.fonts:
                        postscript = font["name"].getDebugName(6)
                        face_id = by_postscript.get(postscript)
                        if face_id is None or faces[face_id]["collection"] is not None:
                            raise ValueError(f"Unknown or repeated face in {member}: {postscript}")
                        faces[face_id]["collection"] = match[1]
                        members.append(face_id)
                if not members:
                    raise ValueError(f"Empty family collection: {member}")
                (stage / member).write_bytes(data)
                collections[match[1]] = {
                    "file": match[1],
                    "label": match[2].replace("-", " "),
                    "sha256": sha(data),
                    "faces": members,
                    "styleCount": len(members),
                }
        after, fonts_after = current_release(root)
        if identity != after or fonts != fonts_after:
            raise ValueError("Current release changed while staging downloads")
        manifest = {**identity, "faces": faces, "collections": collections}
        (stage / "catalog.json").write_text(json.dumps(manifest, indent=2) + "\n")
        if output.exists():
            output.rename(Path(temporary) / "previous")
        try:
            stage.rename(output)
        except OSError:
            previous = Path(temporary) / "previous"
            if previous.exists():
                previous.rename(output)
            raise
    print(
        f"Verified downloads for {len(faces)} TTFs and {len(collections)} family TTCs "
        f"from {identity['release']}"
    )
    return manifest


if __name__ == "__main__":
    build_downloads(SITE.parent, SITE / "downloads")
