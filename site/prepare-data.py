"""Extract the pinned public specimen snapshot with Python's standard library."""

import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parent
if "SPECIMEN_DATA_DIR" not in os.environ:
    metadata = json.loads((root / "specimen-release.json").read_text())
    archive = root / "specimen-data.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != metadata["sha256"]:
        raise SystemExit("Specimen data archive checksum mismatch")
    destination = root / "specimen-fonts"
    destination.mkdir(exist_ok=True)
    with ZipFile(archive) as source:
        names = source.namelist()
        if len(names) != len(set(names)) or any(
            Path(name).name != name or name.startswith(".") for name in names
        ):
            raise SystemExit("Unexpected paths in the public specimen archive")
        if source.testzip() is not None:
            raise SystemExit("Specimen data archive is corrupt")
        for name in names:
            (destination / name).write_bytes(source.read(name))
