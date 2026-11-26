"""Build and package both spacings of ligature-free Fira Code from the official 6.2 ZIP."""

import argparse
import hashlib
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._f_v_a_r import NamedInstance
from fontTools.varLib.instancer import instantiateVariableFont

from build import WEIGHTS, ZIP_SHA256, build_variable, edge_glyphs, name_face, set_weight_stat, shape_face, style


FAMILY = "Fira Code"
PS = "FiraCode"
VARIABLE_FILES = {False: "FiraCode-VF.ttf", True: "FiraCode-Italic-VF.ttf"}
EDITIONS = ("standard", "compact")
TOOLS = Path(__file__).resolve().parent


def remove_ligatures(font):
    gsub = font["GSUB"]
    records = gsub.table.FeatureList.FeatureRecord
    # In 6.2 these three contextual features only position/select individual
    # letters, marks or digits. Any many-to-one rules (also in locl/ordn) go.
    text_context = {i for r in records if r.FeatureTag in {"ccmp", "frac", "ordn"}
                    for i in r.Feature.LookupListIndex}
    blocked = {"calt", "liga", "clig", "dlig", "hlig", "rlig", "rclt"}
    gsub.subset_feature_tags({r.FeatureTag for r in records} - blocked)
    gsub.subset_lookups([i for i, lu in enumerate(gsub.table.LookupList.Lookup)
                         if lu.LookupType in (1, 3) or (lu.LookupType == 6 and i in text_context)])
    gsub.prune_lookups()

    # aalt exposes even spacer and multi-cell glyphs as single-glyph alternates.
    # Only keep alternates independently reachable from real characters and the
    # remaining text features. Subsetting then removes the unused outlines and
    # their gvar data, while retaining composite dependencies and Unicode glyphs.
    table = gsub.table
    roots = {i for r in table.FeatureList.FeatureRecord if r.FeatureTag != "aalt"
             for i in r.Feature.LookupListIndex}
    single = [st.mapping for i in table.LookupList.closure_lookups(sorted(roots))
              if (lu := table.LookupList.Lookup[i]).LookupType == 1 for st in lu.SubTable]
    cmap = font.getBestCmap().copy()
    glyphs = set(cmap.values())
    while True:
        added = {out for mapping in single for src, out in mapping.items() if src in glyphs} - glyphs
        if not added:
            break
        glyphs.update(added)

    options = subset.Options()
    options.layout_features = ["*"]
    options.layout_closure = False
    options.glyph_names = options.notdef_outline = options.recommended_glyphs = True
    options.name_legacy = True
    options.name_IDs = options.name_languages = ["*"]
    options.recalc_bounds = options.recalc_max_context = True
    if "gvar" in font:
        # Rebased in-memory VFs omit empty tuple lists; a decoded gvar has
        # an entry for every glyph, which the subsetter expects.
        variations = font["gvar"].variations
        for name in font.getGlyphOrder():
            variations.setdefault(name, [])
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=cmap, glyphs=glyphs)
    sub.subset(font)
    if font.getBestCmap() != cmap:
        raise ValueError("Unicode coverage changed")
    if any({"liga", "liga_rem", "seq", "spacer"}.intersection(n.split("."))
           or "_" in n.split(".")[0] for n in font.getGlyphOrder()):
        raise ValueError("An internal programming-ligature glyph survived")


def rename(font, weight, italic, variable, *, compact):
    names = font["name"]
    label = WEIGHTS[weight]
    subfamily = style(weight) if italic else label
    legacy_family = FAMILY if weight in (400, 700) else f"{FAMILY} {label}"
    legacy_style = ("Bold Italic" if italic else "Bold") if weight == 700 else ("Italic" if italic else "Regular")
    # Preserve the upstream Roman instance names and the italic companion's
    # names. The Regular instance is the default in these variable fonts.
    prefix = PS + ("ItalicVF" if italic else "Roman")
    psname = prefix + "-" + label if variable else PS + "-" + subfamily.replace(" ", "")
    revision = "6.003" if compact else "6.002"
    edition = "NoLiga Compact 1.1" if compact else "NoLiga 1.0"
    description = "Unofficial ligature-free edition of Fira Code 6.2"
    values = {
        1: legacy_family, 2: legacy_style, 3: f"{revision};{font['OS/2'].achVendID};{psname}",
        4: f"{FAMILY} {subfamily}", 5: f"Version {revision}; {edition}", 6: psname,
        10: description + (" with compact spacing." if compact else "."),
        16: FAMILY, 17: subfamily,
    }
    font["head"].fontRevision = float(revision)
    if variable:
        values[25] = prefix
    for name_id, value in values.items():
        names.setName(value, name_id, 3, 1, 0x409)
        if variable:
            names.setName(value, name_id, 1, 0, 0)

    if variable:
        instances = []
        for w, lab in WEIGHTS.items():
            inst = NamedInstance()
            inst.subfamilyNameID = names.addMultilingualName({"en": style(w) if italic else lab},
                                                             minNameID=256)
            inst.postscriptNameID = names.addMultilingualName({"en": prefix + "-" + lab},
                                                               minNameID=256)
            inst.coordinates = {"wght": w}
            instances.append(inst)
        font["fvar"].instances = instances
        names.removeUnusedNames(font)


def make_fonts(release, out, *, compact):
    static, variable = out / "static", out / "variable"
    static.mkdir(parents=True, exist_ok=True)
    variable.mkdir(parents=True, exist_ok=True)
    paths = []

    def load(member):
        return TTFont(BytesIO(release.read(member)), recalcTimestamp=False)

    def save(font, weight, italic, vf=False):
        remove_ligatures(font)
        rename(font, weight, italic, vf, compact=compact)
        font.recalcTimestamp = False
        if vf:
            path = variable / VARIABLE_FILES[italic]
        else:
            path = static / (font["name"].getDebugName(6) + ".ttf")
        font.save(path)
        paths.append(path)

    romans = {w: load(f"ttf/FiraCode-{lab}.ttf") for w, lab in WEIGHTS.items()}
    edges = edge_glyphs(romans.values()) if compact else None
    for w, lab in WEIGHTS.items():
        if compact:
            shape_face(romans[w], italic=False, fit_edges=edges)
        save(romans[w], w, False)
        italic = load(f"ttf/FiraCode-{lab}.ttf")
        shape_face(italic, italic=True, fit_edges=edges)
        name_face(italic, w)
        save(italic, w, True)

    original = load("variable_ttf/FiraCode-VF.ttf")
    if compact:
        roman = build_variable(original, italic=False, fit_edges=edges)
    else:
        roman = instantiateVariableFont(original, {"wght": (300, 400, 700)})
        set_weight_stat(roman, italic=False)
    save(roman, 400, False, vf=True)
    save(build_variable(original, italic=True, fit_edges=edges), 400, True, vf=True)
    return paths


def package(out, paths, archive):
    # The font and its license travel together if someone shares just the HTML.
    preview = (TOOLS / "noliga-specimen.html").read_text(encoding="utf-8")
    license_text = (TOOLS.parent / "OFL.txt").read_text(encoding="utf-8")
    for edition in EDITIONS:
        for italic, filename in VARIABLE_FILES.items():
            face = edition.capitalize() + ("Italic" if italic else "Roman")
            data = (out / edition / "variable" / filename).read_bytes()
            preview = preview.replace("{{" + face + "}}", b64encode(data).decode("ascii"))
    (out / "preview.html").write_text(preview.replace("{{OFL}}", license_text), encoding="utf-8")
    if out.resolve() != TOOLS.parent:
        for name in ("OFL.txt", "README.md"):
            (out / name).write_bytes((TOOLS.parent / name).read_bytes())
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=9) as z:
        for path in [*paths, out / "OFL.txt", out / "README.md", out / "preview.html"]:
            z.write(path, path.relative_to(out))
        for name in ("build.py", "build_noliga.py", "noliga-specimen.html"):
            z.write(TOOLS / name, "tools/" + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_zip", type=Path)
    parser.add_argument("--output", type=Path, default=Path("NoLiga"))
    args = parser.parse_args()
    source = args.release_zip.read_bytes()
    if hashlib.sha256(source).hexdigest() != ZIP_SHA256:
        parser.error("Expected the official Fira_Code_v6.2.zip (SHA-256 mismatch)")
    files = []
    with ZipFile(BytesIO(source)) as release:
        for edition in EDITIONS:
            files.extend(make_fonts(release, args.output / edition, compact=edition == "compact"))
    archive = args.output.resolve().parent / "FiraCode-NoLiga-6.2.zip"
    package(args.output, files, archive)
    print(f"{len(files)} fonts → {archive}")


if __name__ == "__main__":
    main()
