"""Regenerate from current unless the private engineering audit supplies its own data."""

import os
import subprocess
from pathlib import Path

if "SPECIMEN_DATA_DIR" not in os.environ:
    raise SystemExit(
        subprocess.run(
            ["uv", "run", "--locked", "python", "tools/build_specimen.py"],
            cwd=Path(__file__).resolve().parent,
        ).returncode
    )
