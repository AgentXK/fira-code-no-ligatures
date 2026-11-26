"""Build the complete, ligature-free Fira Code family from the official 6.2 ZIP."""

import argparse
import hashlib
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._f_v_a_r import NamedInstance

from build import WEIGHTS, ZIP_SHA256, build_variable, edge_glyphs, name_face, shape_face, style


FAMILY = "Fira Code"
PS = "FiraCode"
VARIABLE_FILES = {False: "FiraCode-VF.ttf", True: "FiraCode-Italic-VF.ttf"}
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


def rename(font, weight, italic, variable):
    names = font["name"]
    label = WEIGHTS[weight]
    subfamily = style(weight) if italic else label
    legacy_family = FAMILY if weight in (400, 700) else f"{FAMILY} {label}"
    legacy_style = ("Bold Italic" if italic else "Bold") if weight == 700 else ("Italic" if italic else "Regular")
    # Preserve the upstream Roman instance names and the italic companion's
    # names. The Regular instance is the default in these variable fonts.
    prefix = PS + ("ItalicVF" if italic else "Roman")
    psname = prefix + "-" + label if variable else PS + "-" + subfamily.replace(" ", "")
    values = {
        1: legacy_family, 2: legacy_style, 3: f"6.003;{font['OS/2'].achVendID};{psname}",
        4: f"{FAMILY} {subfamily}", 5: "Version 6.003; NoLiga Compact 1.1", 6: psname,
        10: "Unofficial ligature-free edition of Fira Code 6.2 with compact spacing.",
        16: FAMILY, 17: subfamily,
    }
    font["head"].fontRevision = 6.003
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


def make_fonts(source, out):
    if hashlib.sha256(source).hexdigest() != ZIP_SHA256:
        raise ValueError("Expected the official Fira_Code_v6.2.zip (SHA-256 mismatch)")
    static, variable = out / "static", out / "variable"
    static.mkdir(parents=True, exist_ok=True)
    variable.mkdir(parents=True, exist_ok=True)
    paths = []

    def save(font, weight, italic, vf=False):
        remove_ligatures(font)
        rename(font, weight, italic, vf)
        font.recalcTimestamp = False
        if vf:
            path = variable / VARIABLE_FILES[italic]
        else:
            path = static / (font["name"].getDebugName(6) + ".ttf")
        font.save(path)
        paths.append(path)

    with ZipFile(BytesIO(source)) as release:
        def load(member):
            return TTFont(BytesIO(release.read(member)), recalcTimestamp=False)

        romans = {w: load(f"ttf/FiraCode-{lab}.ttf") for w, lab in WEIGHTS.items()}
        edges = edge_glyphs(romans.values())
        for w, lab in WEIGHTS.items():
            member = f"ttf/FiraCode-{lab}.ttf"
            shape_face(romans[w], italic=False, fit_edges=edges)
            save(romans[w], w, False)
            italic = load(member)
            shape_face(italic, italic=True, fit_edges=edges)
            name_face(italic, w)
            save(italic, w, True)
        original = load("variable_ttf/FiraCode-VF.ttf")
        for italic in (False, True):
            save(build_variable(original, italic=italic, fit_edges=edges), 400, italic, vf=True)
    return paths


def original_sample(source):
    # Embed just ASCII from the original Regular for a real, offline comparison.
    with ZipFile(BytesIO(source)) as release:
        font = TTFont(BytesIO(release.read("ttf/FiraCode-Regular.ttf")), recalcTimestamp=False)
    options = subset.Options()
    options.layout_features = []
    options.hinting = False
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=range(32, 127))
    sub.subset(font)
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


def package(out, paths, archive, source):
    # The font and its license travel together if someone shares just the HTML.
    preview = (TOOLS / "noliga-specimen.html").read_text(encoding="utf-8")
    license_text = (TOOLS.parent / "OFL.txt").read_text(encoding="utf-8")
    for italic, filename in VARIABLE_FILES.items():
        face = "Italic" if italic else "Roman"
        data = (out / "variable" / filename).read_bytes()
        preview = preview.replace("{{" + face + "}}", b64encode(data).decode("ascii"))
    preview = preview.replace("{{Original}}", b64encode(original_sample(source)).decode("ascii"))
    (out / "preview.html").write_text(preview.replace("{{OFL}}", license_text), encoding="utf-8")
    (out / "OFL.txt").write_text(license_text, encoding="utf-8")
    (out / "README.md").write_bytes((TOOLS / "noliga-readme.md").read_bytes())
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=9) as z:
        for path in [*paths, out / "OFL.txt", out / "README.md", out / "preview.html"]:
            z.write(path, path.relative_to(out))
        for name in ("build.py", "build_noliga.py", "noliga-specimen.html", "noliga-readme.md"):
            z.write(TOOLS / name, "tools/" + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_zip", type=Path)
    parser.add_argument("--output", type=Path, default=Path("NoLiga"))
    args = parser.parse_args()
    source = args.release_zip.read_bytes()
    files = make_fonts(source, args.output)
    archive = args.output.resolve().parent / "FiraCode-NoLiga-Compact-6.2.zip"
    package(args.output, files, archive, source)
    print(f"{len(files)} fonts → {archive}")


if __name__ == "__main__":
    main()
