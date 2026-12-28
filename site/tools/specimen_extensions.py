# SPDX-License-Identifier: Apache-2.0
"""Add specimen-only Unicode blocks without modifying current/TTF."""

from collections import Counter
from collections.abc import Iterable
from functools import cache
from hashlib import sha256
from io import BytesIO
from math import radians, tan
from pathlib import Path
from zipfile import ZipFile

from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import (
    MarkMarkPosBuilder,
    buildAnchor,
    buildLookup,
    buildMarkBasePosSubtable,
    buildMarkLigPosSubtable,
)
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from specimen_geometry import _bar, _bounds, _copy_consonant_anchors, _polygon, _register, headline

REFERENCE_FILENAME = "NotoSerifDevanagari-v2.006.zip"
REFERENCE_SHA256 = "b823456dfaf6ef8b438eeb906da42effe01927add1e3416ecc86c99c5f1cf098"
REFERENCE_STYLES = {
    100: "Thin",
    200: "ExtraLight",
    300: "Light",
    400: "Regular",
    500: "Medium",
    600: "SemiBold",
    700: "Bold",
    800: "ExtraBold",
    900: "Black",
}
REFERENCE_NOTICE = "Extension outlines adapted from Noto Serif Devanagari. "

EXTENDED_A_CODEPOINTS = range(0x11B00, 0x11B0B)
ALTERNATE_DDDA = 0x11B0A
DDDA_VOWEL_LIGATURES = {"ां": "word_cluster_uni093E_uni0902", "ीं": "lig_0940_0902"}
EXTENSION_CODEPOINTS = (*range(0xA8E0, 0xA900), *range(0x1CD0, 0x1CFB), *EXTENDED_A_CODEPOINTS)
ATIKRAMA = 0x1CF7
DOUBLE_ANTARGOMUKHA = 0x1CFA
DEVANAGARI_CARET = 0xA8FA
MIDLINE_SVARITA = 0x1CD4
UPPER_MARKS = (
    *range(0xA8E0, 0xA8F2),
    0xA8FF,
    0x1CD0,
    0x1CD1,
    0x1CD2,
    0x1CDA,
    0x1CDB,
    0x1CF4,
    0x1CF8,
    0x1CF9,
)
LOWER_MARKS = (*range(0x1CD5, 0x1CDA), *range(0x1CDC, 0x1CE0), 0x1CED)
# Where the stroke meets the midpoint of the two native visarga dots.
VISARGA_MARKS = {
    0x1CE2: (0.5, 0.5),  # svarita
    0x1CE3: (0.2, 0),  # right, up
    0x1CE4: (0.8, 0),  # left, up
    0x1CE5: (0.8, 1),  # left, down
    0x1CE6: (0.2, 1),  # right, down
    0x1CE7: (0.2, 0),  # right, long up
    0x1CE8: (0.8, 1),  # left, long down
}
ATTACHED_MARKS = frozenset((*UPPER_MARKS, *LOWER_MARKS, MIDLINE_SVARITA, *VISARGA_MARKS))
NASAL_BASES = (*range(0x1CE9, 0x1CED), DOUBLE_ANTARGOMUKHA)


def ddda_glyphs_match(
    text: str,
    glyph_ids: Iterable[int],
    ids_by_codepoint: dict[int, int],
    ids_by_name: dict[str, int],
) -> bool:
    if any(ord(character) not in ids_by_codepoint for character in text):
        return False
    actual = Counter(glyph_ids)
    expected = Counter(ids_by_codepoint[ord(character)] for character in text)
    if text.endswith("ौँ") and "uni0901.au" in ids_by_name:
        # All r4 faces substitute a smaller chandrabindu after au.
        expected[ids_by_codepoint[0x0901]] -= 1
        expected[ids_by_name["uni0901.au"]] += 1
    if actual == expected:
        return True

    suffix = text[-2:]
    ligature = DDDA_VOWEL_LIGATURES.get(suffix)
    if ligature is None or ligature not in ids_by_name:
        return False
    expected -= Counter(ids_by_codepoint[ord(character)] for character in suffix)
    expected[ids_by_name[ligature]] += 1
    return actual == expected


def load_extension_sources(path: Path) -> dict[int, TTFont]:
    if not path.is_file():
        raise SystemExit(f"Place {REFERENCE_FILENAME} at {path}. See site/README.md.")
    data = path.read_bytes()
    if sha256(data).hexdigest() != REFERENCE_SHA256:
        raise SystemExit(f"{REFERENCE_FILENAME} checksum mismatch")
    with ZipFile(BytesIO(data)) as archive:
        return {
            weight: TTFont(
                BytesIO(
                    archive.read(f"NotoSerifDevanagari/full/ttf/NotoSerifDevanagari-{style}.ttf")
                )
            )
            for weight, style in REFERENCE_STYLES.items()
        }


def _draw_atikrama(font, cmap, thickness):
    # L2/15-160 distinguishes this from U+1CE1 by the straight lower terminal.
    model = cmap[0x1CE1]
    left, bottom, right, top = _bounds(font.getGlyphSet(), model)
    width = right - left
    start = left + width * 0.18
    end = right - thickness * 1.6
    bend = top - thickness * 1.3
    pen = TTGlyphPen()
    _polygon(
        pen,
        [
            (start, bottom),
            (start - thickness, bottom),
            (end - thickness, bend),
            (right - thickness, top),
            (right, top - thickness * 0.15),
            (end, bend),
        ],
    )
    return pen, font["hmtx"][model][0]


def _draw_double_antargomukha(font, cmap):
    # L2/17-117 describes this as two vertically stacked U+1CE9 signs.
    glyph_set = font.getGlyphSet()
    source = cmap[0x1CE9]
    left, bottom, right, top = _bounds(glyph_set, source)
    height = top - bottom
    scale_x, scale_y = 0.78, 0.46
    pen = TTGlyphPen(glyph_set)
    for y in (bottom, bottom + height * 0.54):
        pen.addComponent(
            source,
            (
                scale_x,
                0,
                0,
                scale_y,
                left * (1 - scale_x),
                y - bottom * scale_y,
            ),
        )
    advance = font["hmtx"][source][0] - (right - left) * (1 - scale_x)
    return pen, otRound(advance)


def _add_full_unicode_cmaps(font):
    cmap = font["cmap"]
    mappings = font.getBestCmap().copy()
    for platform, encoding in ((0, 4), (3, 10)):
        if (table := cmap.getcmap(platform, encoding)) is not None:
            if table.format != 12:
                raise ValueError(f"Expected a format 12 Unicode subtable for {platform}/{encoding}")
            continue
        table = CmapSubtable.newSubtable(12)
        table.platformID, table.platEncID, table.language = platform, encoding, 0
        table.cmap = mappings.copy()
        cmap.tables.append(table)
    os2 = font["OS/2"]
    os2.setUnicodeRanges(os2.getUnicodeRanges() | {57})  # Non-Plane 0


def _add_alternate_ddda(font, thickness, slant):
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    glyf = font["glyf"]
    da = cmap[0x0926]
    left, bottom, right, _ = _bounds(glyph_set, da)
    coordinates, _, _ = glyf[da].getCoordinates(glyf)
    tail = max(x for x, y in coordinates if y <= bottom + thickness / 3)
    bar_left = min(left + (right - left) * 0.15, tail - 2.5 * thickness)
    bar_top = bottom + thickness * 0.32
    area = AreaPen(glyph_set)
    glyph_set[da].draw(area)

    # L2/25-022 shows the underline joined to the foot of the native da.
    pen = TTGlyphPen(glyph_set)
    pen.addComponent(da, (1, 0, 0, 1, 0, 0))
    _bar(
        pen,
        bar_left,
        tail + thickness * 0.4,
        bar_top - thickness,
        bar_top,
        slant,
        clockwise=area.value < 0,
    )
    name = _register(font, ALTERNATE_DDDA, pen, font["hmtx"][da][0], 1)
    below = (*range(0x0941, 0x0945), 0x094D, 0x0952, 0x0956, 0x0957, 0x0962, 0x0963)
    _copy_consonant_anchors(font, da, name, clear_below={cmap[cp] for cp in below})


def add_extension_blocks(font: TTFont, references: dict[int, TTFont]) -> None:
    _add_full_unicode_cmaps(font)
    weight = min(references, key=lambda value: abs(value - font["OS/2"].usWeightClass))
    reference = references[weight]
    ref_glyphs = reference.getGlyphSet()
    ref_cmap = reference.getBestCmap()
    cmap = font.getBestCmap()
    lower, upper = headline(font)
    source_headline = reference["glyf"][ref_cmap[0x093E]].yMax
    scale_y = upper / source_headline
    scale_x = font["hmtx"][cmap[0x0915]][0] / reference["hmtx"][ref_cmap[0x0915]][0]
    slant = tan(radians(-font["post"].italicAngle))
    shear = slant * scale_y

    for cp in EXTENSION_CODEPOINTS:
        if cp in (ATIKRAMA, DOUBLE_ANTARGOMUKHA, ALTERNATE_DDDA):
            continue
        source = ref_cmap[cp]
        recording = DecomposingRecordingPen(ref_glyphs)
        ref_glyphs[source].draw(recording)
        advance = otRound(reference["hmtx"][source][0] * scale_x)
        shift_x = 0
        if cp == DEVANAGARI_CARET:
            # The editorial caret marks an insertion without advancing the line.
            left, _, right, top = _bounds(ref_glyphs, source)
            shift_x = -(left + right) / 2 * scale_x - top * shear
            advance = 0
        pen = TTGlyphPen()
        recording.replay(TransformPen(pen, (scale_x, 0, shear, scale_y, shift_x, 0)))
        attached = cp in ATTACHED_MARKS
        _register(font, cp, pen, 0 if attached else advance, 3 if attached else 1)

    cmap = font.getBestCmap()
    pen, advance = _draw_atikrama(font, cmap, (upper - lower) * 0.8)
    _register(font, ATIKRAMA, pen, advance, 1)
    pen, advance = _draw_double_antargomukha(font, cmap)
    _register(font, DOUBLE_ANTARGOMUKHA, pen, advance, 1)
    _add_alternate_ddda(font, (upper - lower) * 0.8, slant)
    _attach_vedic_marks(font)

    # Retain the legacy copyright and record the origin of the added outlines.
    names = font["name"]
    notice = REFERENCE_NOTICE + reference["name"].getDebugName(0)
    for record in tuple(names.names):
        if record.nameID == 0:
            names.setName(
                f"{record.toUnicode()}\n{notice}",
                0,
                record.platformID,
                record.platEncID,
                record.langID,
            )


def _attach_vedic_marks(font):
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    glyph_map = font.getReverseGlyphMap()
    gpos = font["GPOS"].table
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    features = {record.FeatureTag: record.Feature for record in gpos.FeatureList.FeatureRecord}
    lookups = gpos.LookupList.Lookup
    gap = otRound(font["head"].unitsPerEm * 0.026)

    @cache
    def bounds(name):
        return _bounds(glyph_set, name)

    def anchor(name, x, y, dy=0):
        left, bottom, right, top = bounds(name)
        return buildAnchor(
            otRound(left + x * (right - left)), otRound(bottom + y * (top - bottom) + dy)
        )

    def append(feature, lookup):
        features[feature].LookupListIndex.append(len(lookups))
        lookups.append(lookup)

    def mark_base(marks, bases):
        append("mark", buildLookup([buildMarkBasePosSubtable(marks, bases, glyph_map)]))

    def mark_stack(marks, bases):
        builder = MarkMarkPosBuilder(font, None)
        builder.marks = marks
        builder.baseMarks = bases
        append("mkmk", builder.build())

    bases = {
        cmap[cp]
        for cp in (*range(0x0904, 0x0980), *NASAL_BASES, 0xA8FE, 0x25CC, ALTERNATE_DDDA)
        if cp in cmap and classes.get(cmap[cp]) == 1 and bounds(cmap[cp])
    }
    ligatures = [
        name
        for name, kind in classes.items()
        if kind == 2 and name.startswith("lig_") and bounds(name)
    ]
    stacks = (
        (
            UPPER_MARKS,
            (
                0x0900,
                0x0901,
                0x0902,
                0x093A,
                *range(0x0945, 0x0949),
                0x0951,
                0x0953,
                0x0954,
                0x0955,
            ),
            1,
        ),
        (LOWER_MARKS, (0x093C, *range(0x0941, 0x0945), 0x0952, 0x0956, 0x0957, 0x0962, 0x0963), 0),
    )
    os2 = font["OS/2"]
    for marks, native, side in stacks:
        clearance = gap if side else -gap
        mark_records = {cmap[cp]: (0, anchor(cmap[cp], 0.5, 1 - side)) for cp in marks}
        stack_bases = {cmap[cp] for cp in (*native, *marks)}
        anchors = {
            name: {0: anchor(name, 0.5, side, clearance)}
            for name in bases | set(ligatures) | stack_bases
        }
        mark_base(mark_records, {name: anchors[name] for name in bases})
        lig_records = {name: [anchors[name]] for name in ligatures}
        append("mark", buildLookup([buildMarkLigPosSubtable(mark_records, lig_records, glyph_map)]))
        mark_stack(mark_records, {name: anchors[name] for name in stack_bases})
        all_bases = bases | set(ligatures) | {cmap[cp] for cp in native}
        tallest = max(bounds(cmap[cp])[3] - bounds(cmap[cp])[1] for cp in marks)
        if side:
            top = max(bounds(name)[3] for name in all_bases)
            os2.usWinAscent = max(os2.usWinAscent, otRound(top + 2 * (gap + tallest)))
        else:
            bottom = min(bounds(name)[1] for name in all_bases)
            os2.usWinDescent = max(os2.usWinDescent, otRound(-bottom + 2 * (gap + tallest)))

    midline = cmap[MIDLINE_SVARITA]
    midline_mark = {midline: (0, anchor(midline, 0.35, 0.5))}
    mark_base(midline_mark, {name: {0: anchor(name, 1, 0.58)} for name in bases})
    append(
        "mark",
        buildLookup(
            [
                buildMarkLigPosSubtable(
                    midline_mark,
                    {name: [{0: anchor(name, 1, 0.58)}] for name in ligatures},
                    glyph_map,
                )
            ]
        ),
    )
    visarga = cmap[0x0903]
    mark_base(
        {cmap[cp]: (0, anchor(cmap[cp], x, y)) for cp, (x, y) in VISARGA_MARKS.items()},
        {visarga: {0: anchor(visarga, 0.5, 0.5)}},
    )
    nasals = {cmap[cp]: (0, anchor(cmap[cp], 0.5, 0)) for cp in (0x0901, 0x0902)}
    mark_base(nasals, {cmap[cp]: {0: anchor(cmap[cp], 0.5, 1, gap)} for cp in NASAL_BASES})
