"""Promote a verified beta or stable release without expanding historical packages."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import grade_completeness as grades
from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parents[1]
REPO = "t4sh/kruti-devansh"
BETA = re.compile(r"v0\.([1-9]\d*)\.(0|[1-9]\d*)-beta\.([1-9]\d*)(?:\.[a-z][a-z0-9-]*)?", re.ASCII)
STABLE = re.compile(r"v([1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", re.ASCII)
FONT = re.compile(r"(TTF/Kruti-Devansh-[A-Za-z0-9-]+\.ttf|TTC/Kruti-Devansh-[A-Za-z0-9-]+\.ttc)")
WEB = re.compile(r"WOFF2/Kruti-Devansh-[A-Za-z0-9-]+\.woff2")


def version(tag):
    match = STABLE.fullmatch(tag)
    if match:
        return tuple(map(int, match.groups()))
    match = BETA.fullmatch(tag)
    if not match:
        raise ValueError(f"Invalid release tag {tag}")
    return (0, *map(int, match.groups()))


def latest(releases):
    found = {}
    for release in releases:
        tag = release["tag_name"]
        pattern = BETA if release["prerelease"] else STABLE
        if release["draft"] or not pattern.fullmatch(tag):
            continue
        key = version(tag)
        if key in found and found[key]["tag_name"] != tag:
            raise ValueError(f"Conflicting beta number for {tag}")
        found[key] = release
    return found[max(found)] if found else None


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_stable_identity(font):
    """A renamed beta archive must never become a stable desktop or web release."""
    versions = [record.toUnicode() for record in font["name"].names if record.nameID == 5]
    if (
        font["head"].fontRevision < 1
        or not versions
        or any(
            not re.match(r"Version [1-9][0-9]*\.[0-9]+\b", value)
            or re.search(r"alpha|beta|candidate|private|review|\brc\b|\brc[0-9]", value, re.I)
            for value in versions
        )
    ):
        raise ValueError(f"Non-stable version in {font['name'].getDebugName(6)}")


def verify_webfonts(package, *, required):
    """Match the lossless web package to its desktop tables before promotion."""
    names = package.namelist()
    web = {name for name in names if WEB.fullmatch(name)}
    if not web and not required:
        return
    pairs = {
        f"WOFF2/{PurePosixPath(name).stem}.woff2": name
        for name in names if name.startswith("TTF/") and FONT.fullmatch(name)
    }
    if not pairs or web != pairs.keys():
        raise ValueError("Incomplete or unexpected WOFF2 set")
    for name, desktop in pairs.items():
        with (
            TTFont(io.BytesIO(package.read(desktop)), lazy=True) as ttf,
            TTFont(io.BytesIO(package.read(name)), lazy=True) as font,
        ):
            if (
                font.flavor != "woff2"
                or ttf.flavor
                or font.reader.tables.keys() != ttf.reader.tables.keys()
            ):
                raise ValueError(f"Invalid WOFF2 tables in {name}")
            for tag in ttf.reader.tables:
                a, b = ttf.reader[tag], font.reader[tag]
                if tag == "head":
                    # Ignore the checksum adjustment and lossless compression bit.
                    a, b = (
                        value[:8] + value[12:16] + bytes([value[16] | 8]) + value[17:]
                        for value in (a, b)
                    )
                if a != b:
                    raise ValueError(f"WOFF2 differs from desktop {tag} in {name}")


UPRIGHTS = {
    "Kruti-Devansh-040.ttc": "KrutiDevansh040-Bold",
    "Kruti-Devansh-500.ttc": "KrutiDevansh500-Regular",
    "Kruti-Devansh-540.ttc": "KrutiDevansh540-Regular",
}


def inventory(tag):
    """Return desktop faces and collection members for this release generation."""
    return (282, 241) if version(tag) >= version("v0.1.0-beta.3") else (279, 238)


def unpack(archive, dest, *, tag):
    stable = bool(STABLE.fullmatch(tag))
    face_count, member_count = inventory(tag)
    required = UPRIGHTS.copy() if face_count == 282 else {}
    seen = set()
    with ZipFile(archive) as package:
        for info in package.infolist():
            name = info.filename
            path = PurePosixPath(name)
            if (
                path.is_absolute()
                or ".." in path.parts
                or "\\" in name
                or ":" in name
                or name.casefold() in seen
                or info.orig_filename != name
            ):
                raise ValueError(f"Unsafe or duplicate ZIP entry {name}")
            seen.add(name.casefold())
            if name.lower().endswith((".woff", ".woff2")) and not WEB.fullmatch(name):
                raise ValueError(f"Unexpected web font path {name}")
            if name.lower().endswith((".ttf", ".ttc", ".otf")) and not FONT.fullmatch(name):
                raise ValueError(f"Unexpected font path {name}")
            if FONT.fullmatch(name) or name == "Test-text.txt":
                target = dest / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(package.read(info))
        if (
            package.testzip()
            or not {"test-text.txt", "windows-review.csv", "ttc-review.csv"} <= seen
        ):
            raise ValueError("Corrupt or incomplete Windows package")
        verify_webfonts(package, required=stable or bool(required))
    fonts = sorted((dest / "TTF").glob("*.ttf"))
    collections = sorted((dest / "TTC").glob("*.ttc"))
    if (len(fonts), len(collections)) != (face_count, 49):
        raise ValueError(f"Expected {face_count} TTFs and 49 TTCs")
    names, members = set(), []
    for path in fonts:
        with TTFont(path, lazy=True) as font:
            if stable:
                verify_stable_identity(font)
            names.add(font["name"].getDebugName(6))
    for path in collections:
        with TTCollection(path, lazy=True) as collection:
            for font in collection:
                if stable:
                    verify_stable_identity(font)
                ps = font["name"].getDebugName(6)
                members.append(ps)
                if path.name in required and required[path.name] == ps:
                    del required[path.name]
    if (
        None in names
        or len(names) != len(fonts)
        or len(set(members)) != len(members)
        or len(members) != member_count
        or required
        or not set(members) <= names
    ):
        raise ValueError("Unexpected PostScript names or collection membership")
    return fonts


def promote(tag, archive, digest, stage):
    current = ROOT / "current"
    marker = current / "RELEASE.txt"
    active = marker.read_text().splitlines()[0].removeprefix("Release tag: ")
    new = version(tag)
    if new < version(active):
        print(f"Keeping newer {active}")
        return
    if new == version(active) and active != tag:
        raise ValueError("Beta number already assigned")
    name = f"Kruti-Devansh-{tag}.zip"
    if archive.name != name or sha(archive) != digest:
        raise ValueError(f"Unexpected asset or digest for {tag}")
    releases = ROOT / "releases"
    target = releases / tag / name
    if target.exists() and sha(target) != digest:
        raise ValueError(f"Refusing to replace {target}")
    if active == tag and marker.read_text().splitlines()[-1] != f"SHA-256: {digest}":
        raise ValueError("Published release changed in place")
    fonts = unpack(archive, stage, tag=tag)
    sums = "".join(f"{sha(p)}  ./TTF/{p.name}\n" for p in fonts)
    record = f"Release tag: {tag}\nAsset: {name}\nSHA-256: {digest}\n"
    index = releases / "index.csv"
    with index.open(newline="") as stream:
        rows = list(csv.reader(stream))
    row = [tag, "published", name, name, digest, str(len(fonts)), "49"]
    existing = [item for item in rows if item[0] == tag]
    if existing and existing != [row]:
        raise ValueError("Release index conflicts with candidate")
    old = {}
    for line in (current / "SHA256SUMS").read_text().splitlines():
        checksum, filename = line.split("  ./")
        if FONT.fullmatch(filename) and filename.startswith("TTF/"):
            old[Path(filename).name] = checksum
    for path in (current / "TTF").glob("*.ttf"):
        if path.is_symlink() or old.get(path.name) != sha(path):
            raise ValueError(f"Unmanaged or modified file {path}")
    data = grades.report_data(stage / "TTF", tag)
    if data["summary"]["grade_counts"]["Complete"] != len(fonts):
        raise ValueError("Incomplete font coverage")
    report = grades.COMPLETENESS_ROOT / tag
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    checks = target.with_suffix(".zip.sha256")
    if active == tag:
        if (
            not existing
            or not target.is_file()
            or not checks.is_file()
            or checks.read_text() != f"{digest}  {name}\n"
            or marker.read_text() != record
            or (current / "SHA256SUMS").read_text() != sums
            or any(not (current / "TTF" / p.name).is_file() for p in fonts)
            or (current / "Test-text.txt").read_bytes() != (stage / "Test-text.txt").read_bytes()
            or (report / "completeness.json").read_text(encoding="utf-8") != payload
        ):
            raise ValueError("Active release differs from the archive")
        print(f"Verified {tag} already active with {len(fonts)} faces")
        return
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        shutil.copyfile(archive, target)
    checks.write_text(f"{digest}  {name}\n")
    if not existing:
        with index.open("a", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerow(row)
    report.mkdir(parents=True, exist_ok=True)
    (report / "completeness.json").write_text(payload, encoding="utf-8")
    (report / "index.html").write_text(grades.html_report(data), encoding="utf-8")
    (report.parent / "index.html").write_text(grades.overview_html(), encoding="utf-8")
    for p in fonts:
        p.replace(current / "TTF" / p.name)
    for obsolete in old.keys() - {p.name for p in fonts}:
        (current / "TTF" / obsolete).unlink(missing_ok=True)
    (stage / "Test-text.txt").replace(current / "Test-text.txt")
    (current / "SHA256SUMS").write_text(sums)
    marker.write_text(record)
    print(f"Activated {tag} with {len(fonts)} faces")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", nargs=3, metavar=("TAG", "ZIP", "SHA256"))
    args = parser.parse_args()
    with TemporaryDirectory(prefix=".sync-", dir=ROOT) as tmp:
        stage = Path(tmp)
        if args.local:
            tag, filename, digest = args.local
            archive = Path(filename)
        else:
            if os.environ.get("GITHUB_REPOSITORY", REPO) != REPO:
                raise ValueError("Unexpected repository")
            response = subprocess.check_output(
                ["gh", "api", "--paginate", "--slurp", f"repos/{REPO}/releases?per_page=100"]
            )
            release = latest(item for page in json.loads(response) for item in page)
            if release is None:
                print("No eligible published release to sync")
                return
            tag = release["tag_name"]
            name = f"Kruti-Devansh-{tag}.zip"
            (asset,) = [a for a in release["assets"] if a["name"] == name]
            digest = (asset.get("digest") or "").removeprefix("sha256:")
            archive = stage / name
            subprocess.run(
                ["gh", "release", "download", tag, "--repo", REPO, "--pattern", name, "--dir", tmp],
                check=True,
            )
        promote(tag, archive, digest, stage)


if __name__ == "__main__":
    main()
