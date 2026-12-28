"""Prepare current glyph data and exact release downloads."""

import os
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
scripts = ["tools/build_downloads.py"]
if "SPECIMEN_DATA_DIR" not in os.environ:
    scripts.insert(0, "tools/build_specimen.py")
for script in scripts:
    subprocess.run(["uv", "run", "--locked", "python", script], cwd=root, check=True)
