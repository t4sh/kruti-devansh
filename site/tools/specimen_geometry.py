# SPDX-License-Identifier: Apache-2.0
"""Geometry helpers for the specimen-only additional Unicode blocks."""

from copy import deepcopy

from fontTools.misc.roundTools import otRound
from fontTools.pens.boundsPen import BoundsPen


def headline(font):
    aa = font["glyf"][font.getBestCmap()[0x093E]]
    heights = sorted({y for _, y in aa.coordinates})
    return heights[-2], heights[-1]


def _register(font, cp, pen, advance, kind):
    name = f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:X}"
    if cp in font.getBestCmap() or name in font["glyf"]:
        raise ValueError(f"Expected an empty U+{cp:04X} slot in the review face")
    glyph = pen.glyph()
    glyph.recalcBounds(font["glyf"])
    font.setGlyphOrder([*font.getGlyphOrder(), name])
    font["glyf"][name] = glyph
    font["hmtx"][name] = (advance, glyph.xMin)
    font["GDEF"].table.GlyphClassDef.classDefs[name] = kind
    for table in font["cmap"].tables:
        if (
            table.isUnicode()
            and table.format != 14
            and (cp <= 0xFFFF or table.format in (10, 12, 13))
        ):
            table.cmap[cp] = name
    return name


def _bounds(glyph_set, name):
    pen = BoundsPen(glyph_set)
    glyph_set[name].draw(pen)
    return pen.bounds


def _polygon(pen, points):
    first, *rest = points
    pen.moveTo(first)
    for point in rest:
        pen.lineTo(point)
    pen.closePath()


def _bar(pen, left, right, bottom, top, slant=0, *, clockwise=False):
    shift = (top - bottom) * slant
    points = [(left, bottom), (right, bottom), (right + shift, top), (left + shift, top)]
    _polygon(pen, points[::-1] if clockwise else points)


def _copy_consonant_anchors(font, donor, name, *, clear_below=()):
    shift = font["hmtx"][name][0] - font["hmtx"][donor][0]
    glyf = font["glyf"]
    gap = otRound(font["head"].unitsPerEm * 0.025)
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup is None or lookup.LookupType != 4:
            continue
        for subtable in lookup.SubTable:
            bases = subtable.BaseCoverage.glyphs
            if donor not in bases or name in bases:
                continue
            records = subtable.BaseArray.BaseRecord
            record = deepcopy(records[bases.index(donor)])
            for anchor in record.BaseAnchor:
                if anchor is not None:
                    anchor.XCoordinate += shift
            if clear_below:
                for mark, mark_record in zip(
                    subtable.MarkCoverage.glyphs,
                    subtable.MarkArray.MarkRecord,
                    strict=True,
                ):
                    anchor = record.BaseAnchor[mark_record.Class]
                    if mark in clear_below and anchor is not None:
                        anchor.YCoordinate = min(
                            anchor.YCoordinate,
                            glyf[name].yMin
                            - gap
                            + mark_record.MarkAnchor.YCoordinate
                            - glyf[mark].yMax,
                        )
            bases.append(name)
            records.append(record)
            subtable.BaseArray.BaseCount = len(bases)
