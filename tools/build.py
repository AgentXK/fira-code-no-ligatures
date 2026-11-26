"""Build italic companions from the official Fira Code 6.2 release ZIP."""

import argparse
import hashlib
import math
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools import varLib
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.misc.roundTools import otRound
from fontTools.misc.transform import Identity, Transform
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import UNSCALED_COMPONENT_OFFSET, USE_MY_METRICS
from fontTools.varLib.instancer import instantiateVariableFont


ZIP_SHA256 = "0949915ba8eb24d89fd93d10a7ff623f42830d7c5ffc3ecbf960e4ecad3e3e79"
WEIGHTS = {300: "Light", 400: "Regular", 450: "Retina", 500: "Medium",
           600: "SemiBold", 700: "Bold"}
ANGLE = 11
SLOPE = math.tan(math.radians(ANGLE))
GRID_RANGES = [(0x23BA, 0x23BD), (0x2500, 0x259F), (0x2800, 0x28FF),
               (0xE0A0, 0xE0D4), (0x1FB00, 0x1FBFF)]
TILE_RANGES = GRID_RANGES + [(0xE000, 0xE003), (0xEE00, 0xEE0B)]
SOURCE_CELL, COMPACT_CELL = 1200, 1164


def style(weight):
    return "Italic" if weight == 400 else f"{WEIGHTS[weight]} Italic"


def name_face(font, weight, variable=False):
    subfamily = style(weight)
    ps = ("FiraCodeItalicVF-" + WEIGHTS[weight] if variable
          else "FiraCode-" + subfamily.replace(" ", ""))
    legacy_family = "Fira Code" if weight in (400, 700) else "Fira Code " + WEIGHTS[weight]
    names = font["name"]
    values = {
        1: legacy_family, 2: "Bold Italic" if weight == 700 else "Italic",
        3: f"6.002;{font['OS/2'].achVendID};{ps}", 4: f"Fira Code {subfamily}",
        5: "Version 6.002; Unofficial Italic 1.0", 6: ps,
        10: "Unofficial italic companion to Fira Code 6.2.",
        16: "Fira Code", 17: subfamily,
    }
    if variable:
        values[25] = "FiraCodeItalicVF"
    for name_id, text in values.items():
        names.setName(text, name_id, 3, 1, 0x409)
        for record in names.names:
            if record.nameID == name_id and record.platformID == 1:
                record.string = text

    os2, head, hhea = font["OS/2"], font["head"], font["hhea"]
    os2.usWeightClass = weight
    # Use real R/I/B/BI style links, also for the legacy per-weight families.
    os2.fsSelection = (os2.fsSelection & ~0x261) | 1 | (0x20 if weight == 700 else 0)
    head.macStyle = (head.macStyle & ~3) | 2 | (1 if weight == 700 else 0)
    font["post"].italicAngle = -ANGLE
    hhea.caretSlopeRise = head.unitsPerEm
    hhea.caretSlopeRun = otRound(hhea.caretSlopeRise * SLOPE)
    hhea.caretOffset = otRound(-os2.sxHeight * SLOPE / 2)


def strip_upright_hints(font):
    font["glyf"].removeHinting()
    for tag in ("fpgm", "prep", "cvt ", "DSIG"):
        if tag in font:
            del font[tag]
    font["head"].flags &= ~0x14
    maxp = font["maxp"]
    maxp.maxZones = 1
    for field in ("maxTwilightPoints", "maxStorage", "maxFunctionDefs",
                  "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions"):
        setattr(maxp, field, 0)


def adjust_anchors(font, swap, transforms):
    # These are the mark-to-base and mark-to-mark lookups in release 6.2.
    # Keep coverage and records paired when exchanging the a/g designs.
    seen = set()

    def adjust(coverage, records, field):
        pairs = sorted(((swap.get(n, n), rec) for n, rec in zip(coverage.glyphs, records)),
                       key=lambda pair: font.getGlyphID(pair[0]))
        coverage.glyphs[:] = [n for n, _ in pairs]
        records[:] = [rec for _, rec in pairs]
        for name, rec in pairs:
            anchors = getattr(rec, field)
            for a in anchors if isinstance(anchors, list) else [anchors]:
                if a is not None and id(a) not in seen:
                    seen.add(id(a))
                    assert a.Format == 1  # Variation devices are resolved in each master.
                    x, _ = transforms[name].transformPoint((a.XCoordinate, a.YCoordinate))
                    a.XCoordinate = otRound(x)

    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 4:
                adjust(sub.MarkCoverage, sub.MarkArray.MarkRecord, "MarkAnchor")
                adjust(sub.BaseCoverage, sub.BaseArray.BaseRecord, "BaseAnchor")
            elif lookup.LookupType == 6:
                adjust(sub.Mark1Coverage, sub.Mark1Array.MarkRecord, "MarkAnchor")
                adjust(sub.Mark2Coverage, sub.Mark2Array.Mark2Record, "Mark2Anchor")
            else:
                raise ValueError(f"Unexpected GPOS lookup: {lookup.LookupType}")


def edge_glyphs(fonts):
    """Use one fit across weights so composite transforms can interpolate."""
    edge = set()
    guard = SOURCE_CELL - COMPACT_CELL
    for font in fonts:
        edge.update(n for cp, n in font.getBestCmap().items() if any(a <= cp <= b for a, b in TILE_RANGES))
        for n in font.getGlyphOrder():
            g = font["glyf"][n]
            if g.numberOfContours and (g.xMin < guard or g.xMax > SOURCE_CELL - guard):
                edge.add(n)
    return edge


def shape_face(font, *, italic, fit_edges=None):
    strip_upright_hints(font)
    glyf = font["glyf"]
    order = font.getGlyphOrder()
    swap = {}
    for alt in order:
        if italic and alt.endswith((".cv01", ".cv02")):
            base = alt.rsplit(".", 1)[0]
            swap[alt], swap[base] = base, alt
            glyf[alt], glyf[base] = glyf[base], glyf[alt]

    grid = GRID_RANGES if fit_edges is None else TILE_RANGES
    upright = {n for cp, n in font.getBestCmap().items()
               if any(low <= cp <= high for low, high in grid)}
    # Trim equal sidebearings for ordinary text; instead scale wide glyphs
    # and tiles about the cell origin so edge clearances and tile joins survive.
    trim = Identity.translate((COMPACT_CELL - SOURCE_CELL) / 2, 0)
    fit = Identity.scale(COMPACT_CELL / SOURCE_CELL, 1)
    shear = Transform(1, 0, SLOPE, 1, -font["OS/2"].sxHeight * SLOPE / 2, 0)
    transforms = {}
    for n in order:
        t = Identity if fit_edges is None else (fit if swap.get(n, n) in fit_edges else trim)
        transforms[n] = shear.transform(t) if italic and n not in upright else t
    for name in order:
        glyph, transform = glyf[name], transforms[name]
        if glyph.isComposite():
            for comp in glyph.components:
                child, placement = comp.getComponentInfo()
                comp.glyphName = swap.get(child, child)
                # The child's own fit and shear are already in its outline.
                t = transform.transform(placement).transform(transforms[comp.glyphName].inverse())
                comp.x, comp.y = otRound(t.dx), otRound(t.dy)
                if fit_edges is not None:
                    # A scaled component must not override the explicit cell advance.
                    comp.flags &= ~USE_MY_METRICS
                xx, xy, yx, yy = (floatToFixedToFloat(v, 14) for v in t[:4])
                if (xx, xy, yx, yy) != (1, 0, 0, 1):
                    comp.transform = [[xx, xy], [yx, yy]]
                    comp.flags |= UNSCALED_COMPONENT_OFFSET
                elif hasattr(comp, "transform"):
                    del comp.transform
        elif glyph.numberOfContours and transform != Identity:
            for i, (x, y) in enumerate(glyph.coordinates):
                nx, _ = transform.transformPoint((x, y))
                glyph.coordinates[i] = (otRound(nx), y)

    done = set()
    for name in order:
        glyph = glyf[name]
        glyph.recalcBounds(glyf, boundsDone=done)
        done.add(name)
        advance, _ = font["hmtx"][name]
        if fit_edges is not None and advance:
            assert advance == SOURCE_CELL
            advance = COMPACT_CELL
        font["hmtx"][name] = (advance, glyph.xMin)
    if fit_edges is not None:
        font["OS/2"].xAvgCharWidth = COMPACT_CELL
    adjust_anchors(font, swap, transforms)


def build_variable(original, *, italic=True, fit_edges=None):
    # Two endpoint masters underlie the upstream VF. Add its Regular instance
    # as the default so a fresh selection opens at 400 instead of Light.
    doc = DesignSpaceDocument()
    axis = doc.addAxisDescriptor(name="Weight", tag="wght", minimum=300, default=400,
                                 maximum=700, labelNames={"en": "Weight"})
    axis.map = [(300 + 400 * x, 300 + 400 * y)
                for x, y in sorted(original["avar"].segments["wght"].items()) if x >= 0]
    for weight in (300, 400, 700):
        master = instantiateVariableFont(original, {"wght": weight})
        shape_face(master, italic=italic, fit_edges=fit_edges)
        if italic:
            name_face(master, weight)
        doc.addSourceDescriptor(name=WEIGHTS[weight], font=master,
                                location={"Weight": axis.map_forward(weight)})
    for weight, label in WEIGHTS.items():
        prefix = "FiraCodeItalicVF-" if italic else "FiraCodeRoman-"
        doc.addInstanceDescriptor(styleName=style(weight) if italic else label, postScriptFontName=prefix + label,
                                  location={"Weight": axis.map_forward(weight)})
    vf, _, _ = varLib.build(doc)
    if italic:
        name_face(vf, 400, variable=True)
    set_weight_stat(vf, italic=italic)
    vf["name"].removeUnusedNames(vf)
    vf.recalcTimestamp = False
    return vf


def set_weight_stat(vf, italic):
    values = []
    weights = list(WEIGHTS)
    for i, (w, label) in enumerate(WEIGHTS.items()):
        values.append(dict(name=label, nominalValue=w, flags=2 if w == 400 else 0,
                           rangeMinValue=(weights[max(0, i - 1)] + w) / 2,
                           rangeMaxValue=(weights[min(len(weights) - 1, i + 1)] + w) / 2))
    values.append(dict(name="Regular", value=400, linkedValue=700, flags=2))
    slant = dict(value=1, name="Italic") if italic else dict(value=0, linkedValue=1, name="Roman", flags=2)
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=values),
                        dict(tag="ital", name="Italic", values=[slant])],
                   elidedFallbackName="Regular")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_zip", type=Path)
    parser.add_argument("--output", type=Path, default=Path("fonts"))
    args = parser.parse_args()
    source = args.release_zip.read_bytes()
    if hashlib.sha256(source).hexdigest() != ZIP_SHA256:
        parser.error("Expected the official Fira_Code_v6.2.zip (SHA-256 mismatch)")
    with ZipFile(BytesIO(source)) as z:
        def load(member):
            return TTFont(BytesIO(z.read(member)), recalcTimestamp=False)

        static, variable = args.output / "static", args.output / "variable"
        static.mkdir(parents=True, exist_ok=True)
        variable.mkdir(parents=True, exist_ok=True)
        for weight, label in WEIGHTS.items():
            font = load(f"ttf/FiraCode-{label}.ttf")
            shape_face(font, italic=True)
            name_face(font, weight)
            target = static / (font["name"].getDebugName(6) + ".ttf")
            font.save(target)
            print(target)
        vf = build_variable(load("variable_ttf/FiraCode-VF.ttf"))
        target = variable / "FiraCode-Italic-VF.ttf"
        vf.save(target)
        print(target)


if __name__ == "__main__":
    main()
