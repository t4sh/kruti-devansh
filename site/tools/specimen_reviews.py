# SPDX-License-Identifier: Apache-2.0
"""Regenerate glyph data and comparison panels from approved TTFs.

Adapted from the independently authored kruti-setup specimen code. Legacy source
font repair and package-building code are excluded.
"""

import io
import json
import unicodedata
from collections import defaultdict
from pathlib import Path
from subprocess import run

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from specimen_extensions import (
    ALTERNATE_DDDA,
    ATTACHED_MARKS,
    EXTENDED_A_CODEPOINTS,
    EXTENSION_CODEPOINTS,
    VISARGA_MARKS,
    ddda_glyphs_match,
)

PREVIEW = Path(__file__).resolve().parent
DOTTED_CIRCLE = 0x25CC
OM = 0x0950
ANUDATTA, HIGH_DOT, PRISHTHAMATRA_E = 0x0952, 0x0971, 0x094E
EXTENSION_CONSONANTS = tuple(range(0x0978, 0x0980))
EXTENSION_SIGNS = (0x0900, 0x0951, 0x0953, 0x0954, 0x0955, ANUDATTA, PRISHTHAMATRA_E)
AU_SIGN, AW, AW_SIGN = 0x094C, 0x0975, 0x094F
CANDRA_A, CANDRA_E = 0x0972, 0x090D
OE, OE_SIGN, OOE, OOE_SIGN = 0x0973, 0x093A, 0x0974, 0x093B
SHORT_A, SHORT_E, SHORT_E_SIGN, SHORT_O, SHORT_O_SIGN = 0x0904, 0x090E, 0x0946, 0x0912, 0x094A
UE, UE_SIGN, UUE, UUE_SIGN = 0x0976, 0x0956, 0x0977, 0x0957
VOCALIC_L, VOCALIC_LL, VOCALIC_RR_LETTER = 0x090C, 0x0961, 0x0960
VOCALIC_L_SIGNS = (0x0962, 0x0963)
DEVANAGARI = range(0x0900, 0x0980)
REVIEW_SYMBOLS = (0x002A, 0x00F7, 0x20B9, DOTTED_CIRCLE)
REGRESSION_SAMPLES = (
    "भारत एक विशाल देश है।",
    "हिन्दी और मनुष्य",
    "₹१२३.४५",
    "₹ २०",
    "₹१००",
    "क्रिया और स्वतंत्रता",
    "कृ कू कु किं कँ क़",
)
LLLA, LLLA_SEQUENCE = 0x0934, "\u0933\u093c"

RR_CLEARANCE = 12

RR_FACES = frozenset(
    {
        "010-Regular",
        "010-Wide",
        "050-Regular",
        "050-Bold",
        "050-Bold-Italic",
        "050-Italic",
        "050-Thin",
        "050-Wide",
        "050-Condensed",
    }
)

GHA = {
    "080-Condensed": 172,
    "080-Italic": 230,
    "080-Regular": 230,
    "080-Wide": 287,
    "140-Bold": 271,
    "140-Bold-Italic": 271,
    "140-Condensed": 203,
    "140-Italic": 271,
    "140-Regular": 271,
    "140-Thin": 231,
    "140-Wide": 339,
    "160-Bold-Italic": 212,
    "160-Condensed": 159,
    "160-Italic": 212,
    "160-Regular": 212,
    "160-Thin": 180,
    "160-Wide": 265,
    "180-Italic": 205,
    "180-Regular": 205,
    "180-Thin": 174,
}

BHA = {"730-Regular": 310, "732-Regular": 310, "734-Regular": 247}

YA = {
    "110-Regular": 173,
    "110-Bold": 173,
    "110-Italic": 173,
    "110-Condensed": 130,
    "110-Thin": 146,
    "110-Wide": 216,
}

HMA = {
    "150-Regular": 189,
    "150-Bold": 189,
    "150-Bold-Italic": 189,
    "150-Condensed": 142,
    "150-Thin": 161,
}

BASE_SIGNS = {
    "050-Bold": "ॾु",
    "390-Bold-Italic": "य़ृ",
    "Display-440-Regular": "फ़ू",
    "570-Bold-Italic": "भॅ",
}

LIGATURE_SIGNS = {
    "330-Regular": ("lig_091F_094D_0920", "ु"),  # ट्ठु
    "350-Bold": ("lig_0922_094D_0930", "ू"),  # ढ्रू
    "370-Regular": ("uni0921094D0922", "ॄ"),  # ड्ढॄ
}

RAKAR = {"530-Bold": "ह्रॄ", "Display-460-Regular": "प्रॕ"}

SPACING_FACES = frozenset(
    {
        *GHA,
        *BHA,
        *YA,
        *HMA,
        *BASE_SIGNS,
        *LIGATURE_SIGNS,
        *RAKAR,
        "Display-430-Regular",
        "Display-450-Regular",
    }
)

WIDE_CIRCLE_POSITIONS = {0x0942: (1, -282, 45), 0x0948: (1, -68, -45), 0x093C: (1, -57, 102)}


def _shape(shaper: hb.Font, text: str, language: str) -> list[tuple[int, int, int, int]]:
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = language
    hb.shape(shaper, buffer)
    return [
        (info.codepoint, position.x_advance, position.x_offset, position.y_offset)
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
    ]


def check_llla(baseline: bytes, revised: bytes) -> None:
    original = hb.Font(hb.Face(baseline))
    current = hb.Font(hb.Face(revised))
    for language in ("mr", "hi"):
        for context in ("{}", "{}ि", "{}ु", "{}्", "{}्क", "क्{}", "अ{}ं", "{}ॄ"):
            decomposed = context.format(LLLA_SEQUENCE)
            precomposed = context.format(chr(LLLA))
            expected = _shape(original, decomposed, language)
            if (
                any(glyph_id == 0 for glyph_id, *_ in expected)
                or _shape(current, decomposed, language) != expected
                or _shape(current, precomposed, language) != expected
            ):
                raise ValueError(f"U+0934 and its decomposition differ in {precomposed}")


def font_bytes(font: TTFont) -> bytes:
    output = io.BytesIO()
    font.save(output)
    return output.getvalue()


def shape_run(shaper, text, language):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.script = "Deva"
    buffer.language = language
    hb.shape(shaper, buffer)
    return [
        (info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
        for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
    ]


def mark_sample(run, text, mark_id):
    x = 0
    positions = []
    for gid, advance, x_offset, y_offset in run:
        positions.append([gid, x + x_offset, y_offset])
        x += advance
    return {"text": text, "glyphs": positions, "mark": mark_id}


def vowel_sign_bases(cmap):
    return [
        chr(DOTTED_CIRCLE),
        *(chr(cp) for cp in range(0x0915, 0x093A) if cp in cmap),
        "क्ष",
        "त्र",
        "ज्ञ",
        "श्र",
    ]


def review_upper_vowel_signs(
    font: TTFont, data: bytes, references, *, show_reference=False
) -> list[dict]:
    cmap = font.getBestCmap()
    shaper = hb.Font(hb.Face(data))
    samples = []
    for base in vowel_sign_bases(cmap):
        variants = []
        for codepoint, original in references:
            text = base + chr(codepoint)
            mark = font.getGlyphID(cmap[codepoint])
            # In 570, the double loops move clear of the consonant's upper bowl.
            # Require the matching contextual glyph when the face provides it.
            if codepoint == AW_SIGN and base in ("घ", "भ", "श्र"):
                suffix = "_".join(f"{ord(ch):04X}" for ch in base)
                alternate = f"{cmap[codepoint]}.after_{suffix}"
                if alternate in font["glyf"]:
                    mark = font.getGlyphID(alternate)
            run = shape_run(shaper, text, "mai")
            reference = shape_run(shaper, base + chr(original), "mai")
            if not run or run[-1][0] != mark or any(not gid for gid, *_ in run):
                raise ValueError(f"Missing 050 vowel sign in {text}")
            if run[:-1] != reference[:-1]:
                raise ValueError(f"Vowel sign changed the base shaping in {text}")
            if codepoint in (SHORT_E_SIGN, OE_SIGN):
                if run[-1][1] or (base == chr(DOTTED_CIRCLE) and not any(run[-1][2:])):
                    raise ValueError(f"Vowel sign did not attach at zero advance in {text}")
            elif run[-1][1:] != reference[-1][1:]:
                raise ValueError(f"Vowel sign changed the stem spacing in {text}")
            if show_reference:
                variants.append(mark_sample(reference, base + chr(original), reference[-1][0]))
            variants.append(mark_sample(run, text, mark))
        samples.append({"base": base, "variants": variants})
    return samples


def checked_nasal_sample(font, shaper, base, nasal, language):
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    text = base + nasal
    run = shape_run(shaper, text, language)
    base_id = font.getGlyphID(cmap[ord(base[-1])])
    mark_id = font.getGlyphID(cmap[ord(nasal)])
    if [glyph for glyph, *_ in run[-2:]] != [base_id, mark_id] or any(not g for g, *_ in run):
        raise ValueError(f"Unexpected 050 nasal mark shaping in {text}")
    base_top = run[-2][3] + glyf[font.getGlyphName(base_id)].yMax
    nasal_y = run[-1][3]
    mark = glyf[font.getGlyphName(mark_id)]
    if base_top >= nasal_y + mark.yMin or nasal_y + mark.yMax > font["OS/2"].usWinAscent:
        raise ValueError(f"050 nasal mark overlaps or clips in {text}")
    return mark_sample(run, text, mark_id)


def check_vowel_nasal_marks(font: TTFont, data: bytes) -> None:
    shaper = hb.Font(hb.Face(data))
    sequences = ("ॳ", "ॴ", "कऺ", "कऻ", "◌ऺ", "◌ऻ", "ॵ", "कॏ", "◌ॏ")
    for base in sequences:
        for nasal in ("ं", "ँ"):
            checked_nasal_sample(font, shaper, base, nasal, "mai")


def review_a_nasal_marks(font: TTFont, data: bytes) -> list[dict]:
    shaper = hb.Font(hb.Face(data))
    samples = []
    for cp in (SHORT_A, CANDRA_A):
        base = chr(cp)
        variants = []
        for nasal, label in (("ं", "Anusvara"), ("ँ", "Candrabindu")):
            sample = checked_nasal_sample(font, shaper, base, nasal, "hi")
            for language in ("awa", "mr"):
                checked_nasal_sample(font, shaper, base, nasal, language)
            variants.append({**sample, "label": label})
        samples.append({"base": base, "variants": variants})
    return samples


def review_below_vowel_signs(
    font: TTFont,
    data: bytes,
    codepoints,
    language,
    *,
    extra_bases=(),
) -> list[dict]:
    cmap = font.getBestCmap()
    shaper = hb.Font(hb.Face(data))
    glyph_set = font.getGlyphSet()
    bounds = {}

    def ink_bounds(glyph_id):
        if glyph_id not in bounds:
            pen = BoundsPen(glyph_set)
            glyph_set[font.getGlyphName(glyph_id)].draw(pen)
            bounds[glyph_id] = pen.bounds
        return bounds[glyph_id]

    samples = []
    for base in [*vowel_sign_bases(cmap), *extra_bases]:
        unmarked = shape_run(shaper, base, language)
        base_advance = sum(advance for _, advance, _, _ in unmarked)
        variants = []
        for cp in codepoints:
            text = base + chr(cp)
            mark_id = font.getGlyphID(cmap[cp])
            run = shape_run(shaper, text, language)
            if not run or run[-1][0] != mark_id or any(not gid for gid, *_ in run):
                raise ValueError(f"Missing 050 below-base vowel sign for {text}")
            _, mark_advance, dx, dy = run[-1]
            marked_advance = sum(advance for _, advance, _, _ in run)
            if mark_advance or not (dx or dy) or marked_advance != base_advance:
                raise ValueError(f"Vowel sign did not attach at zero advance in {text}")
            if ink_bounds(mark_id)[3] + dy >= min(
                ink_bounds(gid)[1] + y for gid, _, _, y in run[:-1]
            ):
                raise ValueError(f"Vowel sign overlaps the base vertically in {text}")

            variants.append(mark_sample(run, text, mark_id))
        samples.append({"base": base, "variants": variants})
    return samples


def shape_vocalic_rr(font: TTFont, data: bytes) -> dict[str, dict]:
    """Record the glyph positions HarfBuzz uses for each consonant and conjunct."""
    shaper = hb.Font(hb.Face(data))
    mark_id = font.getGlyphID(font.getBestCmap()[0x0944])
    cmap = font.getBestCmap()
    bases = [chr(cp) for cp in (*range(0x0915, 0x093A), *EXTENSION_CONSONANTS) if cp in cmap]
    samples = {}
    for base in [*bases, "क्ष", "त्र", "ज्ञ", "श्र"]:
        text = base + "\u0944"
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        buffer.language = "hi"
        hb.shape(shaper, buffer)
        if any(not info.codepoint for info in buffer.glyph_infos):
            raise ValueError(f"Missing glyph in the 050 vocalic RR trial for {text}")
        x = 0
        glyphs = []
        mark = None
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            glyphs.append([info.codepoint, x + position.x_offset, position.y_offset])
            x += position.x_advance
            if info.codepoint == mark_id:
                mark = [position.x_advance, position.x_offset, position.y_offset]
        if mark is None:
            raise ValueError(f"The 050 vocalic RR candidate did not shape in {text}")
        samples[text] = {"glyphs": glyphs, "mark": mark, "advance": x}
    return samples


def review_dotted_circle(font: TTFont, data: bytes) -> list[dict]:
    shaper = hb.Font(hb.Face(data))
    cmap = font.getBestCmap()
    circle_id = font.getGlyphID(cmap[DOTTED_CIRCLE])
    wide = font["name"].getDebugName(6) == "KrutiDevansh010-Wide"
    classes = font["GDEF"].table.GlyphClassDef.classDefs

    samples = []
    for cp in (
        *range(0x093E, 0x094D),
        0x093C,
        *VOCALIC_L_SIGNS,
        OE_SIGN,
        OOE_SIGN,
        AW_SIGN,
        UE_SIGN,
        UUE_SIGN,
        *EXTENSION_SIGNS,
    ):
        if cp not in cmap:
            continue
        char = chr(cp)
        automatic = shape_run(shaper, char, "hi")
        mark_id = font.getGlyphID(cmap[cp])
        expected = [mark_id, circle_id] if cp in (0x093F, PRISHTHAMATRA_E) else [circle_id, mark_id]
        explicit = shape_run(shaper, chr(DOTTED_CIRCLE) + char, "hi")
        if automatic != explicit or [g[0] for g in automatic] != expected:
            raise ValueError(f"Inconsistent dotted circle shaping for U+{cp:04X}")
        x = 0
        positions = []
        for glyph, advance, dx, dy in automatic:
            if glyph == mark_id and classes.get(cmap[cp]) == 3:
                if wide and cp in WIDE_CIRCLE_POSITIONS:
                    if (advance, dx, dy) != WIDE_CIRCLE_POSITIONS[cp]:
                        raise ValueError(f"Changed 010 Wide dotted circle position for U+{cp:04X}")
                elif advance or not (dx or dy):
                    raise ValueError(f"Unattached dotted circle mark for U+{cp:04X}")
            positions.append([glyph, x + dx, dy])
            x += advance
        samples.append({"code": f"U+{cp:04X}", "text": char, "glyphs": positions})
    return samples


def check_devanagari_coverage(font, data):
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    shaper = hb.Font(hb.Face(data))
    for cp in range(0x0900, 0x0980):
        run = shape_run(shaper, chr(cp), "hi")
        if cp not in cmap or not glyf[cmap[cp]].numberOfContours or any(not gid for gid, *_ in run):
            raise ValueError(f"Incomplete Devanagari coverage for U+{cp:04X}")

    check_extension_signs(font, shaper)
    check_extension_consonants(font, shaper)


def check_extension_consonants(font, shaper):
    cmap = font.getBestCmap()
    for cp in EXTENSION_CONSONANTS:
        glyph_id = font.getGlyphID(cmap[cp])
        for text in (
            chr(cp),
            f"{chr(cp)}ि",
            f"{chr(cp)}ु",
            f"{chr(cp)}ू",
            f"{chr(cp)}्क",
            f"क्{chr(cp)}",
            f"{chr(cp)}ं",
        ):
            run = shape_run(shaper, text, "hi")
            if glyph_id not in [gid for gid, *_ in run] or any(not gid for gid, *_ in run):
                raise ValueError(f"Missing extension consonant in {text}")


def check_extension_signs(font, shaper):
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    circle = chr(DOTTED_CIRCLE)
    for base in vowel_sign_bases(cmap):
        unmarked = shape_run(shaper, base, "hi")
        for cp in EXTENSION_SIGNS:
            text = base + chr(cp)
            run = shape_run(shaper, text, "hi")
            name = cmap[cp]
            glyph_id = font.getGlyphID(name)
            if cp == PRISHTHAMATRA_E:
                if (
                    len(run) < 2
                    or run[0][0] != glyph_id
                    or run[0][1] <= 0
                    or any(not gid for gid, *_ in run)
                    or sum(g[1] for g in run[1:]) != sum(g[1] for g in unmarked)
                ):
                    raise ValueError(f"Incorrect pre-base position in {text}")
                continue
            if run[-1][0] != glyph_id or run[-1][1] or any(not gid for gid, *_ in run):
                raise ValueError(f"Incorrect 050 mark advance in {text}")
            if sum(g[1] for g in run) != sum(g[1] for g in unmarked):
                raise ValueError(f"050 mark changes the base advance in {text}")
            mark = glyf[name]
            y = run[-1][3]
            base_bounds = [(glyf[font.getGlyphName(gid)], dy) for gid, _, _, dy in run[:-1]]
            if cp == ANUDATTA:
                clears_base = mark.yMax + y < min(g.yMin + dy for g, dy in base_bounds)
            else:
                clears_base = mark.yMin + y > max(g.yMax + dy for g, dy in base_bounds)
            if not clears_base:
                raise ValueError(f"050 extension sign overlaps its base in {text}")

    stacked = ["कँ॑", "कु॒", "कॕं", "कॎा", "कॎे", "कॎो", "कॎौ"]
    if SHORT_E_SIGN in cmap:
        stacked.append("कॆ॑")
    for text in stacked:
        run = shape_run(shaper, text, "sa")
        if any(not gid for gid, *_ in run):
            raise ValueError(f"Missing glyph in Devanagari sequence {text}")
        if text[-1] in "॒॑ं":
            (base, _, _, base_y), (mark, _, _, mark_y) = run[-2:]
            g, m = (glyf[font.getGlyphName(gid)] for gid in (base, mark))
            clears_mark = (
                m.yMax + mark_y < g.yMin + base_y
                if text[-1] == "॒"
                else m.yMin + mark_y > g.yMax + base_y
            )
            if not clears_mark:
                raise ValueError(f"050 stacked marks overlap in {text}")
    high_dot = shape_run(shaper, f"{circle}{chr(HIGH_DOT)}", "hi")
    if len(high_dot) != 2 or not all(gid and advance > 0 for gid, advance, *_ in high_dot):
        raise ValueError("The 050 high spacing dot has no advance")


def check_independent_glyph(
    font: TTFont, data: bytes, codepoint: int, suffixes: tuple[str, ...], language: str
) -> None:
    glyph_id = font.getGlyphID(font.getBestCmap()[codepoint])
    shaper = hb.Font(hb.Face(data))
    for suffix in suffixes:
        text = chr(codepoint) + suffix
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        buffer.language = language
        hb.shape(shaper, buffer)
        glyphs = [info.codepoint for info in buffer.glyph_infos]
        if not glyphs or glyphs[0] != glyph_id or 0 in glyphs:
            raise ValueError(f"U+{codepoint:04X} did not shape with the 050 face in {text}")


def check_extension_block_shaping(font, original, revised):
    old, shaper = (hb.Font(hb.Face(data)) for data in (original, revised))
    for text in (*REGRESSION_SAMPLES, "ॾॄ", "ऴॄ", "ऴॄ"):
        if shape_run(old, text, "hi") != shape_run(shaper, text, "hi"):
            raise ValueError(f"Extension glyphs changed existing shaping for {text}")

    cmap = font.getBestCmap()
    for platform, encoding in ((0, 4), (3, 10)):
        table = font["cmap"].getcmap(platform, encoding)
        if table is None or table.format != 12 or table.cmap != cmap:
            raise ValueError(f"Incomplete format 12 Unicode mapping for {platform}/{encoding}")

    def check_sample(base, cp, *, attach=False):
        text = base + chr(cp)
        run = shape_run(shaper, text, "sa")
        gid = font.getGlyphID(cmap[cp])
        matches = [pos for glyph, *pos in run if glyph == gid]
        if len(matches) != 1 or any(not glyph for glyph, *_ in run):
            raise ValueError(f"Incomplete extension shaping for {text} (U+{cp:04X})")
        advance, dx, dy = matches[0]
        if (attach or cp in ATTACHED_MARKS) and not (dx or dy):
            raise ValueError(f"Unattached extension mark in {text} (U+{cp:04X})")
        if cp in ATTACHED_MARKS:
            unmarked = shape_run(shaper, base, "sa")
            if advance or sum(g[1] for g in run) != sum(g[1] for g in unmarked):
                raise ValueError(f"Unexpected extension mark advance in {text} (U+{cp:04X})")

    for cp in EXTENSION_CODEPOINTS:
        if any(
            table.cmap.get(cp) != cmap.get(cp)
            for table in font["cmap"].tables
            if table.isUnicode()
            and table.format != 14
            and (cp <= 0xFFFF or table.format in (10, 12, 13))
        ):
            raise ValueError(f"Inconsistent Unicode mapping for U+{cp:04X}")
        if cp in VISARGA_MARKS:
            base = "अः"
        else:
            base = "क" if unicodedata.category(chr(cp)).startswith("M") else ""
        check_sample(base, cp)

    for text in ("के꣡", "कु᳝", "क्ष꣢", "क꣠꣬", "ᳺँ", "ᳩ᳭", "क्ष᳔"):
        check_sample(text[:-1], ord(text[-1]), attach=True)

    for text in ("𑬀𑬂𑬉॥", "𑬁𑬆०॥"):
        expected = [font.getGlyphID(cmap[ord(character)]) for character in text]
        if [gid for gid, *_ in shape_run(shaper, text, "sa")] != expected:
            raise ValueError(f"Incorrect Extended-A sign sequence {text}")

    for cp in EXTENDED_A_CODEPOINTS:
        if font["hmtx"][cmap[cp]][0] <= 0:
            raise ValueError(f"Expected a spacing glyph for U+{cp:X}")
    alternate = chr(ALTERNATE_DDDA)
    alternate_id = font.getGlyphID(cmap[ALTERNATE_DDDA])
    for vowel in ("ा", "ि", "ु", "ू", "े"):
        text = alternate + vowel
        glyphs = [gid for gid, *_ in shape_run(shaper, text, "sd")]
        if alternate_id not in glyphs or 0 in glyphs:
            raise ValueError(f"Incomplete Alternate DDDA shaping for {text}")


def alternate_ddda_samples():
    matrix = json.loads((PREVIEW / "alternate-ddda-samples.json").read_text(encoding="utf-8"))
    return [
        chr(ALTERNATE_DDDA) + vowel + suffix
        for vowel in matrix["vowels"]
        for suffix in matrix["suffixes"]
    ]


def shape_samples(shaper, path, sequences, *, script="Deva", language="sd"):
    command = [
        shaper,
        str(path),
        "--shapers=ot",
        "--output-format=json",
        "--no-glyph-names",
        f"--language={language}",
    ]
    if script:
        command.append(f"--script={script}")
    output = run(
        command,
        input="\n".join(sequences) + "\n",
        encoding="utf-8",
        capture_output=True,
        check=True,
    )
    return dict(zip(sequences, map(json.loads, output.stdout.splitlines()), strict=True))


def alternate_ddda_layout(shaper, path, inventory):
    """Shape the original Unicode sequences with a shaper that knows U+11B0A."""
    ids_by_codepoint = {
        ord(entry["char"]): glyph["id"] for glyph in inventory["glyphs"] for entry in glyph["codes"]
    }
    ids_by_name = {glyph["name"]: glyph["id"] for glyph in inventory["glyphs"]}
    forbidden = {0, ids_by_codepoint[DOTTED_CIRCLE]}
    result = {}
    for text, shaped in shape_samples(shaper, path, alternate_ddda_samples()).items():
        glyph_ids = [glyph["g"] for glyph in shaped]
        if (
            forbidden.intersection(glyph_ids)
            or any(glyph["cl"] != 0 for glyph in shaped)
            or not ddda_glyphs_match(text, glyph_ids, ids_by_codepoint, ids_by_name)
        ):
            raise ValueError(f"{path.name} cannot shape {text}. Use hb-shape with Unicode 18 data.")
        advance = 0
        positions = []
        for glyph in shaped:
            positions.append([glyph["g"], advance + glyph["dx"], glyph["dy"]])
            advance += glyph["ax"]
        result[text] = {"advance": advance, "glyphs": positions}
    return result


def glyph_inventory(data: bytes) -> dict:
    with TTFont(io.BytesIO(data)) as font:
        cmap = font.getBestCmap()
        codepoints = defaultdict(list)
        for codepoint, name in sorted(cmap.items()):
            character = chr(codepoint)
            category = unicodedata.category(character)
            fallback_name = {
                "Cc": "Control character",
                "Co": "Private-use character",
            }.get(category, "Unnamed character")
            if codepoint == ALTERNATE_DDDA:
                fallback_name = "DEVANAGARI LETTER ALTERNATE DDDA"
            codepoints[name].append(
                {
                    "code": f"U+{codepoint:04X}",
                    "char": character,
                    "name": unicodedata.name(character, fallback_name),
                }
            )

        glyphs = []
        covered = set()
        outlines = font.getGlyphSet()
        for glyph_id, name in enumerate(font.getGlyphOrder()):
            outline = SVGPathPen(outlines)
            bounds = BoundsPen(outlines)
            outlines[name].draw(outline)
            outlines[name].draw(bounds)
            advance, lsb = font["hmtx"][name]
            if bounds.bounds:
                covered.update(ord(entry["char"]) for entry in codepoints[name])
            glyphs.append(
                {
                    "id": glyph_id,
                    "name": name,
                    "codes": codepoints[name],
                    "path": outline.getCommands(),
                    "bounds": [round(value, 2) for value in bounds.bounds]
                    if bounds.bounds
                    else None,
                    "advance": advance,
                    "lsb": lsb,
                }
            )

        for cp in EXTENSION_CODEPOINTS:
            if cp in cmap and cp not in covered:
                raise ValueError(f"Empty extension outline for U+{cp:04X} in {cmap[cp]}")

        mapping_disagreements = {
            cp
            for table in font["cmap"].tables
            if table.isUnicode() and table.format != 14
            for cp in cmap.keys() | table.cmap.keys()
            if (cp <= 0xFFFF or table.format in (10, 12, 13)) and cmap.get(cp) != table.cmap.get(cp)
        }
        return {
            "unitsPerEm": font["head"].unitsPerEm,
            "ascent": font["hhea"].ascent,
            "descent": font["hhea"].descent,
            "glyphs": glyphs,
            "coverage": {
                "missingDevanagari": [f"U+{cp:04X}" for cp in DEVANAGARI if cp not in covered],
                "missingSymbols": [f"U+{cp:04X}" for cp in REVIEW_SYMBOLS if cp not in covered],
                "unicodeDisagreements": [f"U+{cp:04X}" for cp in sorted(mapping_disagreements)],
                "unencodedOutlines": sum(bool(g["path"]) and not g["codes"] for g in glyphs),
            },
        }


def check_reviewed_rr(font, shaper):
    """Measure positioned ink in the approved Windows TTF, including the nukta."""
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    for text, letters in (("ॾॄ", "ॾॄ"), ("ऴॄ", "ऴॄ")):
        run = shape_run(shaper, text, "hi")
        names = [font.getGlyphName(gid) for gid, *_ in run]
        if names != [cmap[ord(ch)] for ch in letters] or run[-1][1]:
            raise ValueError(f"Unexpected vocalic RR glyphs or advance in {text}")
        bottom = min(
            glyf[name].yMin + pos[3] for name, pos in zip(names[:-1], run[:-1], strict=True)
        )
        sign = glyf[names[-1]]
        gap = bottom - (sign.yMax + run[-1][3])
        if gap != RR_CLEARANCE:
            raise ValueError(f"{text} clearance is {gap} units, expected {RR_CLEARANCE}")
        if sign.yMin + run[-1][3] < -font["OS/2"].usWinDescent:
            raise ValueError(f"Windows descent clips {text}")


def check_vowel_spacing(font, shaper, face):
    """Test the actual shaped pairs, including pre-base I and both nasal stacks."""
    if face == "110-Condensed":
        (gha,) = shape_run(shaper, "घ", "hi")
        (cluster,) = shape_run(shaper, "घिं", "hi")
        parts = font["glyf"][font.getGlyphName(gha[0])].components
        if [part.glyphName for part in parts] != ["lig_0918_094D", "uni093E"] or (
            gha[1],
            cluster[1],
        ) != (302, 443):
            raise ValueError("Wrong 110 Condensed घ construction or घिं width")
    if face in GHA or face in BHA or face in YA or face in HMA or face == "Display-450-Regular":
        if face in GHA:
            pairs = {"घ": GHA[face]}
        elif face in BHA:
            pairs = {"भ": BHA[face]}
        elif face in YA:
            pairs = {ch + "्य": YA[face] for ch in "छटठडढ"}
        elif face in HMA:
            pairs = {"ह्म": HMA[face]}
            base, nasal = shape_run(shaper, "ह्मां", "hi")
            (plain,) = shape_run(shaper, "ह्म", "hi")
            if (
                base[0] != plain[0]
                or base[1] - plain[1] != HMA[face]
                or font.getGlyphName(nasal[0]) != "word_cluster_uni093E_uni0902"
            ):
                raise ValueError(f"Wrong nasal AA spacing in ब्रह्मांड for {face}")
        else:
            pairs = {"ग": 235, "ॻ": 235, "ग़": 234, "ग्र": 234}
            if font["glyf"]["lig_0917_094D_0930"].isComposite():
                raise ValueError("Display 450 needs the joined ग्र sweep")
        for base, delta in pairs.items():
            (plain,) = shape_run(shaper, base, "hi")
            first, sign = shape_run(shaper, base + "ा", "hi")
            if (
                first[0] != plain[0]
                or first[1] - plain[1] != delta
                or sign[0] != font.getGlyphID(font.getBestCmap()[0x093E])
                or sign[2:] != (0, 0)
            ):
                raise ValueError(f"Wrong AA spacing after {base} in {face}")
        return
    if face == "Display-430-Regular":
        for text in ("मि", "ह्मि"):
            run = shape_run(shaper, text, "hi")
            if run[-1][2] - run[-2][2] != 400:
                raise ValueError(f"Wrong pre-base I spacing in {text}")
        return
    targets = {
        **BASE_SIGNS,
        **RAKAR,
        "330-Regular": "ट्ठु",
        "350-Bold": "ढ्रू",
        "370-Regular": "ड्ढॄ",
    }
    samples = [targets[face]]
    if face == "570-Bold-Italic":
        samples.extend(("भॅं", "भॅँ"))
    for text in samples:
        bounds = []
        for gid, _, _, y in shape_run(shaper, text, "hi"):
            g = font["glyf"][font.getGlyphName(gid)]
            bounds.append((g.yMin + y, g.yMax + y))
        if face in ("570-Bold-Italic", "Display-460-Regular"):
            gap = bounds[-1][0] - max(top for _, top in bounds[:-1])
        else:
            gap = min(bottom for bottom, _ in bounds[:-1]) - bounds[-1][1]
        if gap != RR_CLEARANCE:
            raise ValueError(f"Wrong gap in {text} for {face}: {gap}")
        if bounds[-1][0] < -font["OS/2"].usWinDescent or bounds[-1][1] > font["OS/2"].usWinAscent:
            raise ValueError(f"Windows metrics clip {text} in {face}")


def review_approved(font, data, face):
    """Check the released glyphs in place. Core coverage repairs are already present."""
    check_devanagari_coverage(font, data)
    check_llla(data, data)
    check_vowel_nasal_marks(font, data)
    check_independent_glyph(font, data, OM, ("", "।", " शान्तिः"), "hi")
    for letters, language, context in (
        ((0x090B, VOCALIC_RR_LETTER), "sa", " ऋ"),
        ((VOCALIC_L, VOCALIC_LL), "sa", " ऌ ॡ"),
        ((SHORT_E, SHORT_O), "mai", " ऎ ऒ"),
        ((OE, OOE), "mai", " ॳ ॴ"),
        ((AW,), "mai", " औ ॵ"),
        ((UE, UUE), "ks", " ॶ ॷ"),
    ):
        for cp in letters:
            check_independent_glyph(font, data, cp, ("", "।", "ं", "ँ", "ः", context), language)
    shaper = hb.Font(hb.Face(data))
    # Check both restored punctuation marks after the contextual chandrabindu.
    for symbol in "?!":
        text = "काठमाडौँ" + symbol
        run = shape_run(shaper, text, "ne")
        if (
            any(not gid for gid, *_ in run)
            or font.getGlyphName(run[-2][0]) != "uni0901.au"
            or font.getGlyphName(run[-1][0]) != font.getBestCmap().get(ord(symbol))
        ):
            raise ValueError(f"Missing punctuation or wrong chandrabindu in {text}")
    for nasal in ("ं", "ँ"):
        for language in ("hi", "mr"):
            checked_nasal_sample(font, shaper, chr(CANDRA_E), nasal, language)
    for text, sample in shape_vocalic_rr(font, data).items():
        advance, dx, dy = sample["mark"]
        if advance or not (dx or dy):
            raise ValueError(f"Vocalic RR did not attach with zero advance in {text}")
    if face.replace(" ", "-") in RR_FACES:
        check_reviewed_rr(font, shaper)
    if face.replace(" ", "-") in SPACING_FACES:
        check_vowel_spacing(font, shaper, face.replace(" ", "-"))
    # Retain the broader clearance probes for the original coverage review.
    if not face.startswith("050 "):
        extra = () if face in ("010 Regular", "010 Wide") else tuple(map(chr, EXTENSION_CONSONANTS))
        review_below_vowel_signs(font, data, (0x0944,), "hi", extra_bases=extra)
    return {
        "repairedMappings": [],
        "extensionCodes": [],
        "dottedCircle": review_dotted_circle(font, data),
        "aNasalMarks": review_a_nasal_marks(font, data),
        "shortVowelSigns": review_upper_vowel_signs(
            font,
            data,
            ((SHORT_E_SIGN, 0x0947), (SHORT_O_SIGN, 0x094B)),
        ),
        "oeVowelSigns": review_upper_vowel_signs(
            font,
            data,
            ((OE_SIGN, SHORT_E_SIGN), (OOE_SIGN, SHORT_O_SIGN)),
        ),
        "awVowelSigns": review_upper_vowel_signs(
            font,
            data,
            ((AW_SIGN, AU_SIGN),),
            show_reference=True,
        ),
        "ueVowelSigns": review_below_vowel_signs(font, data, (UE_SIGN, UUE_SIGN), "ks"),
        "vocalicLSigns": review_below_vowel_signs(font, data, VOCALIC_L_SIGNS, "sa"),
    }
