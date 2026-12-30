"""Builds every CipherCode font file, the previews and the release packages.

    pip install -r requirements.txt
    python sources/build.py
"""

from __future__ import annotations

import calendar
import shutil
import zipfile
from pathlib import Path
from types import SimpleNamespace

from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import epoch_diff
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ufoLib import UFOWriter
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient

import previews
from shapes import KEY, build_glyphs, build_punctuation

VERSION = "1.000"
RELEASE_DATE = (2026, 12, 29)
URL = "https://github.com/alexxtaurus83/CipherCode"
STUDIO = "Evial Games"
COPYRIGHT = f"Copyright 2026 The CipherCode Project Authors ({URL})"
DONOR_COPYRIGHT = (
    "Copyright 2020 The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono)"
)
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
LICENSE_URL = "https://openfontlicense.org"

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
DIST = ROOT / "dist"
DONOR = ROOT / "sources" / "jetbrains-mono" / "JetBrainsMono-Regular.ttf"

UPM = 1000
UNIT = 6  # font units in one unit of the drawing grid
ADVANCE = 600
BASELINE = 140  # y of the baseline in the drawing grid
ASCENT, DESCENT = 960, -240
READABLE_OFFSET = 0xE000


class Style:
    def __init__(self, name: str, cyrillic: bool, cap_height: int, x_height: int, donor: bool) -> None:
        self.family = f"CipherCode {name}" + (" Cyrillic" if cyrillic else "")
        self.file = f"CipherCode{name}{'Cyrillic' if cyrillic else ''}-Regular"
        self.cyrillic = cyrillic
        self.cap_height = cap_height
        self.x_height = x_height
        self.donor = donor


STYLES = [
    Style("Starburst", False, 780, 780, False),
    Style("Starburst", True, 780, 780, False),
    Style("Terminal", False, 730, 550, True),
    Style("Terminal", True, 730, 550, True),
]


# --- outlines ---------------------------------------------------------------


def record_polygons(geom: MultiPolygon) -> RecordingPen:
    """Straight outlines in whole font units: outer contours clockwise, holes counter-clockwise."""

    def to_font(ring):
        return [(round(x * UNIT), round((BASELINE - y) * UNIT)) for x, y in ring.coords[:-1]]

    pen = RecordingPen()
    parts = []
    for poly in geom.geoms:
        shape = Polygon(to_font(poly.exterior), [to_font(r) for r in poly.interiors])
        shape = shape if shape.is_valid else shape.buffer(0)
        parts.extend(shape.geoms if isinstance(shape, MultiPolygon) else [shape])
    for part in parts:
        part = orient(part.simplify(0), sign=-1.0)
        for ring in [part.exterior, *part.interiors]:
            points = [(round(x), round(y)) for x, y in ring.coords[:-1]]
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
    return pen


def record_donor(donor: TTFont, char: str) -> RecordingPen:
    """A letter of JetBrains Mono with its own curves. The grid is the same: 1000 units, advance 600."""
    name = donor.getBestCmap()[ord(char)]
    assert donor["head"].unitsPerEm == UPM and donor["hmtx"][name][0] == ADVANCE, char
    glyphs = donor.getGlyphSet()
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen


def record_notdef() -> RecordingPen:
    pen = RecordingPen()
    for ring in ([(60, 0), (60, 780), (540, 780), (540, 0)], [(120, 60), (480, 60), (480, 720), (120, 720)]):
        pen.moveTo(ring[0])
        for point in ring[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen


def collect(style: Style, donor: TTFont) -> tuple[dict[str, RecordingPen], dict[int, str]]:
    """Returns the outlines by glyph name and the character map."""
    capitals, characters, readable, cipher = build_glyphs(include_cyrillic=style.cyrillic)
    glyphs = {".notdef": record_notdef(), "space": RecordingPen()}
    cmap = {code: "space" for code in (0x20, 0xA0, 0xE020, 0xE0A0)}

    for char in capitals:
        glyphs[f"cipher_{ord(char):04X}"] = record_polygons(cipher[char])
    for char in characters if style.donor else capitals:
        glyphs[f"open_{ord(char):04X}"] = (
            record_donor(donor, char) if style.donor else record_polygons(readable[char])
        )
    for char in characters:
        capital = char.upper()
        cmap[ord(char)] = f"cipher_{ord(capital):04X}"
        cmap[ord(char) + READABLE_OFFSET] = f"open_{ord(char if style.donor else capital):04X}"
    for char, shape in build_punctuation().items():
        name = f"open_{ord(char):04X}"
        glyphs[name] = record_donor(donor, char) if style.donor else record_polygons(shape)
        cmap[ord(char)] = name
        if ord(char) < 0x2000:  # so that adding the offset is safe for all of ASCII
            cmap[ord(char) + READABLE_OFFSET] = name
    return glyphs, cmap


# --- font files -------------------------------------------------------------


def left_edge(outline: RecordingPen) -> int:
    pen = BoundsPen(None)
    outline.replay(pen)
    return round(pen.bounds[0]) if pen.bounds else 0


def names(style: Style) -> dict[str, str]:
    return {
        "copyright": f"{COPYRIGHT}. {DONOR_COPYRIGHT}" if style.donor else COPYRIGHT,
        "familyName": style.family,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{VERSION};NONE;{style.file}",
        "fullName": f"{style.family} Regular",
        "version": f"Version {VERSION}",
        "psName": style.file,
        "manufacturer": STUDIO,
        "designer": STUDIO,
        "description": "A cipher font. The sign of a letter is the full key without the strokes of that letter.",
        "vendorURL": URL,
        "designerURL": URL,
        "licenseDescription": LICENSE,
        "licenseInfoURL": LICENSE_URL,
    }


def build_font(style: Style, glyphs: dict[str, RecordingPen], cmap: dict[int, str], *, ttf: bool) -> TTFont:
    fb = FontBuilder(UPM, isTTF=ttf)
    stamp = calendar.timegm((*RELEASE_DATE, 0, 0, 0)) - epoch_diff
    fb.setupHead(unitsPerEm=UPM, fontRevision=float(VERSION), created=stamp, modified=stamp)
    fb.font.recalcTimestamp = False
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)

    if ttf:
        shapes = {}
        for name, outline in glyphs.items():
            pen = TTGlyphPen(None)
            outline.replay(pen)
            shapes[name] = pen.glyph()
        fb.setupGlyf(shapes)
    else:
        shapes = {}
        for name, outline in glyphs.items():
            pen = T2CharStringPen(ADVANCE, None)
            outline.replay(ReverseContourPen(pen))
            shapes[name] = pen.getCharString()
        info = {"FullName": f"{style.family} Regular", "FamilyName": style.family, "Weight": "Regular",
                "version": VERSION, "Notice": names(style)["copyright"], "isFixedPitch": True}
        fb.setupCFF(style.file, info, shapes, {"defaultWidthX": ADVANCE})

    fb.setupHorizontalMetrics({name: (ADVANCE, left_edge(outline)) for name, outline in glyphs.items()})
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT)
    fb.setupNameTable(names(style), mac=False)
    fb.setupOS2(
        version=4,
        usWeightClass=400,
        usWidthClass=5,
        fsType=0,  # may be embedded anywhere
        fsSelection=0x40 | 0x80,  # regular, use typo metrics
        achVendID="NONE",
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=0,
        usWinAscent=ASCENT,
        usWinDescent=-DESCENT,
        sxHeight=style.x_height,
        sCapHeight=style.cap_height,
        usBreakChar=0x20,
        panose={"bFamilyType": 2, "bSerifStyle": 0, "bWeight": 0, "bProportion": 9, "bContrast": 0,
                "bStrokeVariation": 0, "bArmStyle": 0, "bLetterForm": 0, "bMidline": 0, "bXHeight": 0},
    )
    os2 = fb.font["OS/2"]
    os2.recalcAvgCharWidth(fb.font)
    os2.recalcUnicodeRanges(fb.font)
    os2.recalcCodePageRanges(fb.font)
    fb.setupPost(isFixedPitch=1, underlinePosition=-150, underlineThickness=60, keepGlyphNames=True)

    if ttf:  # no hinting: smooth rendering at every size
        gasp = fb.font["gasp"] = newTable("gasp")
        gasp.version, gasp.gaspRange = 1, {0xFFFF: 0x000F}
        prep = fb.font["prep"] = newTable("prep")
        prep.program = Program()
        prep.program.fromBytecode(b"\xb8\x01\xff\x85\xb0\x04\x8d")
    return fb.font


def write_ufo(style: Style, glyphs: dict[str, RecordingPen], cmap: dict[int, str]) -> None:
    """The same outlines for font editors (Glyphs, FontLab, RoboFont, FontForge)."""
    writer = UFOWriter(str(ROOT / "sources" / "ufo" / f"{style.file}.ufo"), fileCreator="ciphercode.build")
    text = names(style)
    major, minor = VERSION.split(".")
    writer.writeInfo(SimpleNamespace(
        familyName=style.family, styleName="Regular", versionMajor=int(major), versionMinor=int(minor),
        unitsPerEm=UPM, ascender=ASCENT, descender=DESCENT, capHeight=style.cap_height, xHeight=style.x_height,
        copyright=text["copyright"], openTypeNameLicense=LICENSE, openTypeNameLicenseURL=LICENSE_URL,
        openTypeNameDesigner=STUDIO, openTypeNameManufacturer=STUDIO, postscriptIsFixedPitch=True,
    ))
    codes: dict[str, list[int]] = {}
    for code, name in sorted(cmap.items()):
        codes.setdefault(name, []).append(code)
    glyph_set = writer.getGlyphSet()
    for name, outline in glyphs.items():
        glyph = SimpleNamespace(width=ADVANCE, unicodes=codes.get(name, []))
        glyph_set.writeGlyph(name, glyph, lambda pen, o=outline: o.replay(SegmentToPointPen(pen)))
    glyph_set.writeContents()
    writer.writeLayerContents(["public.default"])
    writer.writeLib({"public.glyphOrder": list(glyphs)})
    writer.close()


def write_svg(glyphs: dict[str, RecordingPen]) -> None:
    folder = ROOT / "svg"
    folder.mkdir()

    def save(name: str, outline: RecordingPen) -> None:
        pen = SVGPathPen(None)
        outline.replay(TransformPen(pen, (1, 0, 0, -1, 0, 780)))
        (folder / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="60 0 480 780"><path d="{pen.getCommands()}"/></svg>\n',
            encoding="utf-8", newline="\n")

    save("key", record_polygons(KEY))
    for name, outline in glyphs.items():
        if name.startswith("cipher_"):
            save(name.replace("cipher_", "U+"), outline)


# --- packages ---------------------------------------------------------------


def pack(name: str, files: list[Path]) -> None:
    DIST.mkdir(exist_ok=True)
    folder = name.removesuffix(".zip")
    with zipfile.ZipFile(DIST / name, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(files):
            entry = zipfile.ZipInfo(f"{folder}/{file.relative_to(ROOT).as_posix()}", (*RELEASE_DATE, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, file.read_bytes())
    print("package", name)


def main() -> None:
    for folder in (FONTS, DIST, ROOT / "sources" / "ufo", ROOT / "svg"):
        shutil.rmtree(folder, ignore_errors=True)
    for kind in ("ttf", "otf", "woff", "woff2"):
        (FONTS / kind).mkdir(parents=True)
    (ROOT / "sources" / "ufo").mkdir()

    donor = TTFont(DONOR)
    for style in STYLES:
        glyphs, cmap = collect(style, donor)
        ttf = FONTS / "ttf" / f"{style.file}.ttf"
        build_font(style, glyphs, cmap, ttf=True).save(ttf)
        build_font(style, glyphs, cmap, ttf=False).save(FONTS / "otf" / f"{style.file}.otf")
        for flavor in ("woff", "woff2"):
            web = TTFont(ttf, recalcTimestamp=False)
            web.flavor = flavor
            web.save(FONTS / flavor / f"{style.file}.{flavor}")
        write_ufo(style, glyphs, cmap)
        if style.file == "CipherCodeStarburstCyrillic-Regular":
            write_svg(glyphs)
        print(f"{style.family}: {len(glyphs)} glyphs, {len(cmap)} characters")

    previews.render(ROOT / "documentation", FONTS / "ttf", DONOR)

    texts = [ROOT / name for name in ("OFL.txt", "FONTLOG.txt", "AUTHORS.txt", "README.md", "README.ru.md")]
    images = list((ROOT / "documentation").glob("*.png"))
    pack(f"CipherCode-{VERSION}-fontlibrary.zip", texts + list((FONTS / "ttf").iterdir()))
    pack(f"CipherCode-{VERSION}.zip", texts + images + [ROOT / "documentation" / "specimen.html"]
         + [f for folder in (FONTS, ROOT / "svg", ROOT / "web") for f in folder.rglob("*") if f.is_file()])


if __name__ == "__main__":
    main()
