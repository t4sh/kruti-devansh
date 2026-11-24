#!/usr/bin/env python3
"""Grade the current Kruti Devansh TTFs against the published coverage scope."""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_FONTS = REPOSITORY / "current" / "TTF"
COMPLETENESS_ROOT = REPOSITORY / "reports" / "completeness"
TEMPLATE_ROOT = Path(__file__).resolve().parent / "templates"
REQUIRED_MODERN_HINDI = tuple(
    sorted(
        {
            *range(0x0901, 0x0904),
            *range(0x0905, 0x090C),
            0x090D,
            0x090F,
            0x0910,
            0x0911,
            0x0913,
            0x0914,
            *(cp for cp in range(0x0915, 0x093A) if cp != 0x0934),
            0x093C,
            0x093D,
            *range(0x093E, 0x0944),
            0x0945,
            0x0947,
            0x0948,
            0x0949,
            0x094B,
            0x094C,
            0x094D,
            *range(0x0958, 0x0960),
            0x0964,
            0x0965,
            *range(0x0966, 0x0970),
            0x0970,
        }
    )
)
REQUIRED_SYMBOLS = (0x20B9,)
REQUIRED_CONTROLS = (0x200C, 0x200D)
SUPPLEMENTAL_SYMBOLS = (0x002A, 0x00F7, 0x25CC)


def required_codepoints() -> tuple[int, ...]:
    return tuple(sorted((*REQUIRED_MODERN_HINDI, *REQUIRED_SYMBOLS)))


def extended_codepoints() -> tuple[int, ...]:
    return tuple(
        codepoint
        for codepoint in range(0x0900, 0x0980)
        if codepoint not in REQUIRED_MODERN_HINDI
        and unicodedata.category(chr(codepoint)) != "Cn"
    )


def has_outline(font: TTFont, glyph_name: str, seen: set[str] | None = None) -> bool:
    glyph = font["glyf"][glyph_name]
    if glyph.numberOfContours > 0:
        return True
    if not glyph.isComposite():
        return False

    visited = seen or set()
    if glyph_name in visited:
        return False
    visited.add(glyph_name)
    return any(
        has_outline(font, component.glyphName, visited)
        for component in glyph.components
    )


def grade(score: float) -> str:
    if score == 100:
        return "Complete"
    if score >= 95:
        return "Near complete"
    if score >= 80:
        return "Partial"
    return "Limited"


def read_font(
    path: Path,
    expected: tuple[int, ...],
    extended: tuple[int, ...],
) -> dict[str, object]:
    digest = sha256(path.read_bytes()).hexdigest()
    with TTFont(path, lazy=False, recalcBBoxes=False, recalcTimestamp=False) as font:
        cmap = font.getBestCmap()
        missing = []
        blank = []
        for codepoint in expected:
            glyph_name = cmap.get(codepoint)
            if glyph_name is None or glyph_name == ".notdef":
                missing.append(codepoint)
            elif not has_outline(font, glyph_name):
                blank.append(codepoint)

        covered = len(expected) - len(missing) - len(blank)
        score = round(covered / len(expected) * 100, 1)
        missing_controls = [cp for cp in REQUIRED_CONTROLS if cp not in cmap]
        supplemental_present = [cp for cp in SUPPLEMENTAL_SYMBOLS if cp in cmap]
        extended_missing = []
        extended_blank = []
        for codepoint in extended:
            glyph_name = cmap.get(codepoint)
            if glyph_name is None or glyph_name == ".notdef":
                extended_missing.append(codepoint)
            elif not has_outline(font, glyph_name):
                extended_blank.append(codepoint)
        name_table = font["name"]
        family = name_table.getDebugName(1) or path.stem
        style = name_table.getDebugName(2) or "Unknown"
        return {
            "file": path.name,
            "family": family,
            "style": style,
            "sha256": digest,
            "grade": grade(score),
            "score": score,
            "covered": covered,
            "required": len(expected),
            "missing_codepoints": missing,
            "blank_codepoints": blank,
            "missing_control_codepoints": missing_controls,
            "supplemental_symbols_present": supplemental_present,
            "extended_covered": len(extended)
            - len(extended_missing)
            - len(extended_blank),
            "extended_required": len(extended),
            "extended_score": round(
                (len(extended) - len(extended_missing) - len(extended_blank))
                / len(extended)
                * 100,
                1,
            ),
            "extended_missing_codepoints": extended_missing,
            "extended_blank_codepoints": extended_blank,
            "glyph_count": font["maxp"].numGlyphs,
            "outline_count": sum(
                has_outline(font, glyph) for glyph in font.getGlyphOrder()
            ),
        }


def codepoint_label(codepoint: int) -> str:
    return f"U+{codepoint:04X} {chr(codepoint)}"


def report_data(font_dir: Path, label: str | None = None) -> dict[str, object]:
    paths = sorted(font_dir.glob("*.ttf"), key=lambda item: item.name.casefold())
    if not paths:
        raise ValueError(f"No TTF files found in {font_dir}")

    expected = required_codepoints()
    extended = extended_codepoints()
    faces = [read_font(path, expected, extended) for path in paths]
    counts = Counter(str(face["grade"]) for face in faces)
    if label:
        source = f"{label} Windows package TTFs"
    else:
        try:
            source = str(font_dir.relative_to(REPOSITORY))
        except ValueError:
            source = str(font_dir)

    return {
        "title": "Kruti Devansh font completeness",
        "snapshot": label or font_dir.parent.name,
        "source": source,
        "method": {
            "scope": (
                "Quolans REQUIRED_MODERN_HINDI plus the required Indian rupee sign. "
                "This is the basis of each completeness grade. Additional assigned "
                "code points in U+0900–U+097F are measured as extended coverage "
                "and are not required for a Complete core grade."
            ),
            "required_controls": [
                codepoint_label(codepoint) for codepoint in REQUIRED_CONTROLS
            ],
            "unicode_data_version": unicodedata.unidata_version,
            "supplemental_symbols": [
                codepoint_label(codepoint) for codepoint in SUPPLEMENTAL_SYMBOLS
            ],
            "extended_codepoints": [
                codepoint_label(codepoint) for codepoint in extended
            ],
            "required_codepoints": [
                codepoint_label(codepoint) for codepoint in expected
            ],
            "scoring": (
                "Each required Hindi or rupee code point counts when the best Unicode "
                "cmap maps it to a non-empty TrueType outline. The score is the "
                "percentage covered. Missing joiner control mappings and supplemental "
                "symbols are reported outside the score."
            ),
            "grades": {
                "Complete": "100%",
                "Near complete": "95%–99.9%",
                "Partial": "80%–94.9%",
                "Limited": "Below 80%",
            },
            "limits": (
                "This structural check measures the project's required modern Hindi "
                "coverage. It does not test shaping, visual correctness, application "
                "rendering, embedding, or copy-and-paste behavior. Separate Windows "
                "review records and manual testing remain the source for those checks."
            ),
        },
        "summary": {
            "fonts": len(faces),
            "grade_counts": {
                label: counts.get(label, 0)
                for label in ("Complete", "Near complete", "Partial", "Limited")
            },
            "average_score": round(
                sum(float(face["score"]) for face in faces) / len(faces), 1
            ),
            "average_extended_score": round(
                sum(float(face["extended_score"]) for face in faces) / len(faces), 1
            ),
            "missing_control_mappings": sum(
                len(face["missing_control_codepoints"]) for face in faces
            ),
            "supplemental_symbol_mappings": sum(
                len(face["supplemental_symbols_present"]) for face in faces
            ),
        },
        "faces": faces,
    }


def html_report(data: dict[str, object]) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    template = (TEMPLATE_ROOT / "completeness.html").read_text(encoding="utf-8")
    stylesheet = (TEMPLATE_ROOT / "completeness.css").read_text(encoding="utf-8")
    script = (TEMPLATE_ROOT / "completeness.js").read_text(encoding="utf-8")
    return (
        template.replace("{{REPORT_CSS}}", stylesheet)
        .replace("{{REPORT_JS}}", script)
        .replace("{{REPORT_DATA}}", payload)
    )


def overview_html() -> str:
    reports = []
    for path in sorted(COMPLETENESS_ROOT.glob("*/completeness.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        reports.append(
            {
                "snapshot": escape(data["snapshot"]),
                "href": f"{path.parent.name}/index.html",
                "fonts": data["summary"]["fonts"],
                "complete": data["summary"]["grade_counts"]["Complete"],
                "average_score": data["summary"]["average_score"],
                "average_extended": data["summary"]["average_extended_score"],
            }
        )
    cards = []
    for report in reports:
        cards.append(
            '<a class="card" href="{}">'
            "<h2>{}</h2>"
            "<p>{} faces · {} core-complete · {}% average core · "
            "{}% average extended coverage</p>"
            "<span>Open the face-by-face report →</span></a>".format(
                escape(report["href"], quote=True),
                report["snapshot"],
                report["fonts"],
                report["complete"],
                report["average_score"],
                report["average_extended"],
            )
        )
    template = (TEMPLATE_ROOT / "overview.html").read_text(encoding="utf-8")
    stylesheet = (TEMPLATE_ROOT / "overview.css").read_text(encoding="utf-8")
    return template.replace("{{OVERVIEW_CSS}}", stylesheet).replace(
        "{{REPORT_CARDS}}", "\n".join(cards)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=DEFAULT_FONTS)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--label", help="release tag or snapshot name shown in the report"
    )
    arguments = parser.parse_args()

    try:
        font_dir = arguments.fonts.resolve()
        label = arguments.label
        if not label and font_dir == DEFAULT_FONTS:
            marker = (font_dir.parent / "RELEASE.txt").read_text(encoding="utf-8")
            label = next(
                (
                    line.removeprefix("Release tag: ")
                    for line in marker.splitlines()
                    if line.startswith("Release tag: ")
                ),
                None,
            )
            if not label:
                raise ValueError("Missing release tag in current/RELEASE.txt")
        label = label or font_dir.parent.name
        if not arguments.output and (label in {".", ".."} or Path(label).name != label):
            raise ValueError("Supply --output for a release label containing a path")
        output = arguments.output or COMPLETENESS_ROOT / label
        data = report_data(font_dir, label)
    except (OSError, ValueError, KeyError) as error:
        print(f"Completeness report failed: {error}", file=sys.stderr)
        return 1

    output.mkdir(parents=True, exist_ok=True)
    (output / "completeness.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "index.html").write_text(html_report(data), encoding="utf-8")
    if output.resolve().parent == COMPLETENESS_ROOT.resolve():
        (COMPLETENESS_ROOT / "index.html").write_text(overview_html(), encoding="utf-8")
    print(f"Wrote report for {data['summary']['fonts']} fonts to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
