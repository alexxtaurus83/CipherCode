"""The shapes of CipherCode: the key, the strokes of every character and the cipher signs.

A character is a list of strokes taken from the key. Its cipher sign is the key without these strokes.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Sequence

from shapely.geometry import GeometryCollection, LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

# Drawing grid: 100 x 160 units with y down. One unit is 6 font units.
CELL_W = 100.0
CELL_H = 160.0
STROKE = 10.0
R = STROKE / 2.0
XL, XC, XR = 15.0, 50.0, 85.0
YT, YM, YB = 15.0, 75.0, 135.0
KEY_BOUNDS = box(XL - R, YT - R, XR + R, YB + R)


def _poly_only(geom, min_area: float = 0.5) -> MultiPolygon:
    """Normalize any shapely geometry to a valid MultiPolygon, dropping slivers."""
    if geom is None or geom.is_empty:
        return MultiPolygon()
    if not geom.is_valid:
        geom = geom.buffer(0)
    polys: list[Polygon] = []
    if isinstance(geom, Polygon):
        if geom.area >= min_area:
            polys.append(geom)
    elif isinstance(geom, (MultiPolygon, GeometryCollection)):
        for g in geom.geoms:
            if isinstance(g, Polygon):
                if g.area >= min_area:
                    polys.append(g)
            elif isinstance(g, (MultiPolygon, GeometryCollection)):
                polys.extend(_poly_only(g, min_area=min_area).geoms)
    return MultiPolygon(polys)


def _diagonal_poly(p1: tuple[float, float], p2: tuple[float, float]) -> MultiPolygon:
    poly = LineString([p1, p2]).buffer(R, cap_style="flat", join_style="mitre")
    return _poly_only(poly.intersection(KEY_BOUNDS))


# The key: the frame, the two middle lines and the two diagonals.
AXES: dict[str, MultiPolygon] = {
    "T": _poly_only(box(XL - R, YT - R, XR + R, YT + R)),
    "B": _poly_only(box(XL - R, YB - R, XR + R, YB + R)),
    "L": _poly_only(box(XL - R, YT - R, XL + R, YB + R)),
    "R": _poly_only(box(XR - R, YT - R, XR + R, YB + R)),
    "H": _poly_only(box(XL - R, YM - R, XR + R, YM + R)),
    "V": _poly_only(box(XC - R, YT - R, XC + R, YB + R)),
    "D\\": _diagonal_poly((XL, YT), (XR, YB)),
    "D/": _diagonal_poly((XR, YT), (XL, YB)),
}
KEY = _poly_only(unary_union(list(AXES.values())))


def _h_slice(axis: str, x0: float, x1: float) -> tuple[str, MultiPolygon]:
    y = {"T": YT, "H": YM, "B": YB}[axis]
    return (axis, _poly_only(box(min(x0, x1), y - R, max(x0, x1), y + R).intersection(AXES[axis])))


def _v_slice(axis: str, y0: float, y1: float) -> tuple[str, MultiPolygon]:
    x = {"L": XL, "V": XC, "R": XR}[axis]
    return (axis, _poly_only(box(x - R, min(y0, y1), x + R, max(y0, y1)).intersection(AXES[axis])))


T_FULL = _h_slice("T", XL - R, XR + R)
T0 = _h_slice("T", XL - R, XC)
T1 = _h_slice("T", XC, XR + R)

B_FULL = _h_slice("B", XL - R, XR + R)
B0 = _h_slice("B", XL - R, XC)
B1 = _h_slice("B", XC, XR + R)

H_FULL = _h_slice("H", XL - R, XR + R)
H0 = _h_slice("H", XL - R, XC)
H1 = _h_slice("H", XC, XR + R)

L_FULL = _v_slice("L", YT - R, YB + R)
L0 = _v_slice("L", YT - R, YM)
L1 = _v_slice("L", YM, YB + R)

R_FULL = _v_slice("R", YT - R, YB + R)
R0 = _v_slice("R", YT - R, YM)
R1 = _v_slice("R", YM, YB + R)

V_FULL = _v_slice("V", YT - R, YB + R)
V0 = _v_slice("V", YT - R, YM)
V1 = _v_slice("V", YM, YB + R)

CENTRE = (XC, YM)


def _half_diagonal(x: float, y: float) -> MultiPolygon:
    return _diagonal_poly(CENTRE, (x, y))


D_BSLASH = ("D\\", AXES["D\\"])
D_FSLASH = ("D/", AXES["D/"])
D0 = ("D\\", _half_diagonal(XL, YT))
D1 = ("D/", _half_diagonal(XR, YT))
D2 = ("D/", _half_diagonal(XL, YB))
D3 = ("D\\", _half_diagonal(XR, YB))

# Where the eight half strokes end, clockwise from the right.
RAY_ENDS = [(XR, YM), (XR, YB), (XC, YB), (XL, YB), (XL, YM), (XL, YT), (XC, YT), (XR, YT)]


def _join_centre(shape: MultiPolygon) -> MultiPolygon:
    """Strokes that end in the centre get a sharp outer corner instead of a notch."""
    rays = []
    for x, y in RAY_ENDS:
        length = math.hypot(x - XC, y - YM)
        if shape.contains(Point(XC + (x - XC) * 20 / length, YM + (y - YM) * 20 / length)):
            rays.append((math.atan2(y - YM, x - XC) % math.tau, (x, y)))
    rays.sort()
    if len(rays) < 2:
        return shape
    for (angle, end), (next_angle, next_end) in zip(rays, rays[1:] + rays[:1]):
        if (next_angle - angle) % math.tau > math.pi + 1e-6:
            line = LineString([end, CENTRE, next_end]).buffer(R, cap_style="flat", join_style="mitre")
            corner = line.intersection(Point(CENTRE).buffer(2 * R))
            return _poly_only(unary_union([shape, corner]))
    return shape


def build_glyph_pair(parts: Sequence[tuple[str, MultiPolygon]]) -> tuple[MultiPolygon, MultiPolygon]:
    by_axis: dict[str, list[MultiPolygon]] = defaultdict(list)
    extra_open: list[MultiPolygon] = []
    for axis, geom in parts:
        if axis == "EXTRA":
            extra_open.append(geom)
        else:
            by_axis[axis].append(geom)

    open_parts: list[MultiPolygon] = list(extra_open)
    cipher_parts: list[MultiPolygon] = []

    for axis, axis_geom in AXES.items():
        if axis not in by_axis:
            cipher_parts.append(axis_geom)
        else:
            axis_open = _poly_only(unary_union(by_axis[axis]))
            open_parts.append(axis_open)
            axis_rem = _poly_only(axis_geom.difference(axis_open))
            if not axis_rem.is_empty:
                cipher_parts.append(axis_rem)

    return _join_centre(_poly_only(unary_union(open_parts))), _join_centre(_poly_only(unary_union(cipher_parts)))


CYRILLIC_UPPER_ORDERED = [
    "А", "Б", "В", "Г", "Д", "Е", "Ё", "Ж", "З", "И", "Й",
    "К", "Л", "М", "Н", "О", "П", "Р", "С", "Т", "У", "Ф",
    "Х", "Ц", "Ч", "Ш", "Щ", "Ъ", "Ы", "Ь", "Э", "Ю", "Я",
]
CYRILLIC_LOWER_ORDERED = [c.lower() for c in CYRILLIC_UPPER_ORDERED]


def build_specs(*, include_cyrillic: bool) -> dict[str, list[tuple[str, MultiPolygon]]]:
    s: dict[str, list[tuple[str, MultiPolygon]]] = {}

    # 26 Capitals A-Z
    s["A"] = [L_FULL, T_FULL, R_FULL, H_FULL]
    s["B"] = [L_FULL, T0, V0, H_FULL, R1, B_FULL]
    s["C"] = [T_FULL, L_FULL, B_FULL]
    s["D"] = [L_FULL, D0, D2]
    s["E"] = [T_FULL, L_FULL, B_FULL, H0]
    s["F"] = [T_FULL, L_FULL, H0]
    s["G"] = [T_FULL, L_FULL, B_FULL, R1, H1]
    s["H"] = [L_FULL, R_FULL, H_FULL]
    s["I"] = [V_FULL, _h_slice("T", 26.0, 74.0), _h_slice("B", 26.0, 74.0)]
    s["J"] = [T1, R_FULL, B_FULL, _v_slice("L", 95.0, YB + R)]
    s["K"] = [L_FULL, H0, D1, D3]
    s["L"] = [L_FULL, B_FULL]
    s["M"] = [L_FULL, R_FULL, D0, D1]
    s["N"] = [L_FULL, R_FULL, D_BSLASH]
    s["O"] = [T_FULL, B_FULL, L_FULL, R_FULL]
    s["P"] = [L_FULL, T_FULL, R0, H_FULL]
    s["Q"] = [T_FULL, B_FULL, L_FULL, R_FULL, D3]
    s["R"] = [L_FULL, T_FULL, R0, H_FULL, D3]
    s["S"] = [T_FULL, L0, H_FULL, R1, B_FULL]
    s["T"] = [T_FULL, V_FULL]
    s["U"] = [L_FULL, B_FULL, R_FULL]
    s["V"] = [L_FULL, D_FSLASH]
    s["W"] = [L_FULL, R_FULL, D2, D3]
    s["X"] = [D_BSLASH, D_FSLASH]
    s["Y"] = [D0, D1, V1]
    s["Z"] = [T_FULL, D_FSLASH, B_FULL]

    # 10 Digits 0-9
    s["0"] = [T_FULL, B_FULL, L_FULL, R_FULL, D_FSLASH]
    s["1"] = [R_FULL, D1]
    s["2"] = [T_FULL, R0, H_FULL, L1, B_FULL]
    s["3"] = [T_FULL, R_FULL, B_FULL, H1]
    s["4"] = [L0, H_FULL, R_FULL]
    s["5"] = [T_FULL, L0, H0, D3, B_FULL]
    s["6"] = [T_FULL, L_FULL, H_FULL, R1, B_FULL]
    s["7"] = [T_FULL, D_FSLASH]
    s["8"] = [T_FULL, B_FULL, L_FULL, R_FULL, H_FULL]
    s["9"] = [T_FULL, L0, H_FULL, R_FULL, B_FULL]

    # 11 Symbols (+ - / < > [ \ ] ^ _ |)
    s["+"] = [_v_slice("V", 38.0, 112.0), _h_slice("H", 26.0, 74.0)]
    s["-"] = [_h_slice("H", 26.0, 74.0)]
    s["/"] = [D_FSLASH]
    s["<"] = [D1, D3]
    s[">"] = [D0, D2]
    s["["] = [T0, L_FULL, B0]
    s["\\"] = [D_BSLASH]
    s["]"] = [T1, R_FULL, B1]
    s["^"] = [D2, D3]
    s["_"] = [B_FULL]
    s["|"] = [V_FULL]

    if include_cyrillic:
        # 33 Cyrillic Capitals А-Я + Ё (Open diacritics/descender ticks use "EXTRA" so Cipher stays strictly inside KEY)
        yo_dots = ("EXTRA", _poly_only(unary_union([box(30.0, 0.0, 40.0, 6.0), box(60.0, 0.0, 70.0, 6.0)])))
        yi_breve = ("EXTRA", _poly_only(LineString([(32.0, 2.8), (50.0, 6.2), (68.0, 2.8)]).buffer(2.8, cap_style="round", join_style="round")))
        desc_right = ("EXTRA", _poly_only(box(XR - R, YB + R - 2.0, XR + R, 154.0)))

        s["А"] = [L_FULL, T_FULL, R_FULL, H_FULL]
        s["Б"] = [T_FULL, L_FULL, H_FULL, R1, B_FULL]
        s["В"] = [L_FULL, T0, V0, H_FULL, R1, B_FULL]
        s["Г"] = [T_FULL, L_FULL]
        s["Д"] = [R_FULL, T1, B1, V0, D2]
        s["Е"] = [T_FULL, L_FULL, B_FULL, H0]
        s["Ё"] = [T_FULL, L_FULL, B_FULL, H0, yo_dots]
        s["Ж"] = [D_BSLASH, D_FSLASH, V_FULL]
        s["З"] = [T_FULL, R_FULL, B_FULL, H1]
        s["И"] = [L_FULL, D_FSLASH, R_FULL]
        s["Й"] = [L_FULL, D_FSLASH, R_FULL, yi_breve]
        s["К"] = [L_FULL, H0, D1, D3]
        s["Л"] = [T1, V0, D2, R_FULL]
        s["М"] = [L_FULL, R_FULL, D0, D1]
        s["Н"] = [L_FULL, R_FULL, H_FULL]
        s["О"] = [T_FULL, B_FULL, L_FULL, R_FULL]
        s["П"] = [L_FULL, T_FULL, R_FULL]
        s["Р"] = [L_FULL, T_FULL, R0, H_FULL]
        s["С"] = [T_FULL, L_FULL, B_FULL]
        s["Т"] = [T_FULL, V_FULL]
        s["У"] = [D0, D_FSLASH]
        s["Ф"] = [V_FULL, T_FULL, H_FULL, L0, R0]
        s["Х"] = [D_BSLASH, D_FSLASH]
        s["Ц"] = [L_FULL, B_FULL, R_FULL, desc_right]
        s["Ч"] = [L0, H_FULL, R_FULL]
        s["Ш"] = [L_FULL, V_FULL, R_FULL, B_FULL]
        s["Щ"] = [L_FULL, V_FULL, R_FULL, B_FULL, desc_right]
        s["Ъ"] = [T0, V_FULL, H1, R1, B1]
        s["Ы"] = [L_FULL, H0, V1, B0, R_FULL]
        s["Ь"] = [L_FULL, H_FULL, R1, B_FULL]
        s["Э"] = [T_FULL, B_FULL, D1, D3]
        s["Ю"] = [L_FULL, H0, V_FULL, T1, R_FULL, B1]
        s["Я"] = [T_FULL, L0, H_FULL, R_FULL, D2]

    return s


def build_glyphs(
    *, include_cyrillic: bool
) -> tuple[list[str], list[str], dict[str, MultiPolygon], dict[str, MultiPolygon]]:
    specs = build_specs(include_cyrillic=include_cyrillic)
    unique_display_chars = list(specs.keys())
    all_code_chars = (
        [chr(c) for c in range(ord("A"), ord("Z") + 1)]
        + [chr(c) for c in range(ord("a"), ord("z") + 1)]
        + [chr(c) for c in range(ord("0"), ord("9") + 1)]
        + ["+", "-", "/", "<", ">", "[", "\\", "]", "^", "_", "|"]
    )
    if include_cyrillic:
        all_code_chars = all_code_chars + CYRILLIC_UPPER_ORDERED + CYRILLIC_LOWER_ORDERED

    readable: dict[str, MultiPolygon] = {}
    cipher: dict[str, MultiPolygon] = {}

    for ch in unique_display_chars:
        base_parts = [(a, g) for a, g in specs[ch] if a != "EXTRA"]
        op_base, _ = build_glyph_pair(base_parts)
        op, cp = build_glyph_pair(specs[ch])
        assert not op.is_empty and op.is_valid
        assert not cp.is_empty and cp.is_valid
        assert op_base.difference(KEY).area < 0.05
        assert KEY.difference(_poly_only(unary_union([op_base, cp]))).area < 0.05
        readable[ch] = op
        cipher[ch] = cp

    # Lowercase letters use the shapes of the capitals
    lower_sources = [chr(c) for c in range(ord("a"), ord("z") + 1)]
    if include_cyrillic:
        lower_sources = lower_sources + CYRILLIC_LOWER_ORDERED
    for ch in lower_sources:
        up = ch.upper()
        readable[ch] = readable[up]
        cipher[ch] = cipher[up]

    return unique_display_chars, all_code_chars, readable, cipher


# ---------------------------------------------------------------------------
# Punctuation: always readable, it has no cipher signs
# ---------------------------------------------------------------------------
def _lines(*lines: list[tuple[float, float]]) -> list:
    return [LineString(line).buffer(R, cap_style="flat", join_style="mitre") for line in lines]


def _mirror(line: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(CELL_W - x, y) for x, y in line]


def _comma(y: float) -> Polygon:
    return Polygon([(43, y), (57, y), (57, y + 14), (48, y + 30), (39, y + 30), (45, y + 14), (43, y + 14)])


def build_punctuation() -> dict[str, MultiPolygon]:
    dot, high_dot = box(43, 126, 57, 140), box(43, 66, 57, 80)
    paren = [(68, 12), (42, 42), (42, 108), (68, 138)]
    brace = [(70, 15), (50, 15), (50, 63), (34, 75), (50, 87), (50, 135), (70, 135)]
    guillemets = [(46, 50), (24, 75), (46, 100)], [(78, 50), (56, 75), (78, 100)]
    shapes = {
        ".": [dot],
        ",": [_comma(126)],
        ":": [high_dot, dot],
        ";": [high_dot, _comma(126)],
        "!": [*_lines([(50, 10), (50, 108)]), dot],
        "?": [*_lines([(15, 40), (15, 15), (85, 15), (85, 75), (50, 75), (50, 108)]), dot],
        "'": _lines([(50, 10), (50, 45)]),
        '"': _lines([(35, 10), (35, 45)], [(65, 10), (65, 45)]),
        "`": _lines([(40, 10), (58, 38)]),
        "(": _lines(paren),
        ")": _lines(_mirror(paren)),
        "{": _lines(brace),
        "}": _lines(_mirror(brace)),
        "=": _lines([(18, 60), (82, 60)], [(18, 90), (82, 90)]),
        "*": _lines([(50, 28), (50, 82)], [(26, 41), (74, 69)], [(26, 69), (74, 41)]),
        "#": _lines([(36, 30), (36, 120)], [(64, 30), (64, 120)], [(12, 60), (88, 60)], [(12, 90), (88, 90)]),
        "%": _lines([(80, 12), (20, 138)], [(26, 15), (15, 15), (15, 47), (37, 47), (37, 15), (26, 15)],
                    [(74, 103), (63, 103), (63, 135), (85, 135), (85, 103), (74, 103)]),
        "$": _lines([(85, 45), (85, 27), (15, 27), (15, 75), (85, 75), (85, 123), (15, 123), (15, 105)],
                    [(50, 8), (50, 27)], [(50, 123), (50, 142)]),
        "&": _lines([(86, 138), (30, 52), (30, 15), (66, 15), (66, 48), (15, 88), (15, 135), (58, 135), (86, 92)]),
        "@": _lines([(85, 135), (15, 135), (15, 15), (85, 15), (85, 105), (45, 105), (45, 48), (85, 48)]),
        "~": _lines([(14, 88), (34, 65), (66, 85), (86, 62)]),
        "\u2013": _lines([(10, 75), (90, 75)]),
        "\u2014": _lines([(0, 75), (100, 75)]),
        "\u2026": [box(10, 128, 22, 140), box(44, 128, 56, 140), box(78, 128, 90, 140)],
        "\u00ab": _lines(*guillemets),
        "\u00bb": _lines(*(_mirror(line) for line in guillemets)),
        "\u2018": _lines([(44, 10), (55, 42)]),
        "\u2019": _lines([(56, 10), (45, 42)]),
        "\u201c": _lines([(28, 10), (39, 42)], [(60, 10), (71, 42)]),
        "\u201d": _lines([(40, 10), (29, 42)], [(72, 10), (61, 42)]),
        "\u201e": _lines([(40, 122), (29, 154)], [(72, 122), (61, 154)]),
    }
    return {char: _poly_only(unary_union(parts)) for char, parts in shapes.items()}
