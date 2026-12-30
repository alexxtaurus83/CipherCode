"""Pictures for the README and for font catalogues, drawn with the finished fonts."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from shapes import CYRILLIC_UPPER_ORDERED, KEY, build_punctuation

DARK, PANEL, LINE = (9, 14, 24), (15, 24, 39), (34, 52, 74)
GREEN, AMBER, GREY, GHOST = (92, 242, 207), (255, 184, 92), (150, 170, 192), (38, 56, 78)
LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-/<>[\\]^_|"


def readable(text: str) -> str:
    return "".join(c if c == " " else chr(ord(c) + 0xE000) for c in text)


def _key_image(height: int, color: tuple[int, int, int], background: tuple[int, int, int]) -> Image.Image:
    """The full key, cut to its own frame (80 x 130 grid units)."""
    k = height * 4 / 130
    image = Image.new("RGB", (round(80 * k), height * 4), background)
    draw = ImageDraw.Draw(image)
    for poly in KEY.geoms:
        draw.polygon([((x - 10) * k, (y - 10) * k) for x, y in poly.exterior.coords], fill=color)
        for ring in poly.interiors:
            draw.polygon([((x - 10) * k, (y - 10) * k) for x, y in ring.coords], fill=background)
    return image.resize((image.width // 4, height), Image.Resampling.LANCZOS)


class _Canvas:
    def __init__(self, size: tuple[int, int], fonts: Path, label: Path, background=DARK) -> None:
        self.image = Image.new("RGB", size, background)
        self.draw = ImageDraw.Draw(self.image)
        self.fonts, self.label = fonts, label

    def text(self, xy, text: str, size: int, color, style: str = "", anchor: str = "ls") -> None:
        path = self.fonts / f"CipherCode{style}-Regular.ttf" if style else self.label
        self.draw.text(xy, text, font=ImageFont.truetype(str(path), size), fill=color, anchor=anchor)

    def save(self, path: Path) -> None:
        self.image.save(path, optimize=True)
        print("picture", path.name)


def _banner(out: Path, fonts: Path, label: Path) -> None:
    c = _Canvas((1280, 640), fonts, label)
    c.text((640, 215), readable("CipherCode"), 170, GREEN, "Starburst", "ms")
    c.text((640, 400), "CipherCode", 170, AMBER, "Starburst", "ms")
    c.text((640, 490), "A sign is the full key without the strokes of its letter", 30, GREY, anchor="ms")
    word = "while (locked) decode"
    for i, char in enumerate(word):
        opened = i < 11
        c.text((262 + i * 36, 575), readable(char) if opened else char, 60, GREEN if opened else AMBER, "Terminal")
    c.save(out / "banner.png")


def _how(out: Path, fonts: Path, label: Path) -> None:
    c = _Canvas((1280, 620), fonts, label)
    for column, (head, x) in enumerate((("key", 260), ("letter", 640), ("cipher sign", 1020))):
        c.text((x, 60), head, 30, GREY, anchor="ms")
    for row, char in enumerate("XOH"):
        base = 235 + row * 175  # capitals are 0.78 of the font size
        key = _key_image(140, AMBER, DARK)
        ghost = _key_image(140, GHOST, DARK)
        c.image.paste(key, (260 - key.width // 2, base - 140))
        for x, text, color in ((640, readable(char), GREEN), (1020, char, AMBER)):
            c.image.paste(ghost, (x - ghost.width // 2, base - 140))
            c.text((x, base), text, 180, color, "Starburst", "ms")
        c.text((450, base - 50), "-", 60, GREY, anchor="ms")
        c.text((830, base - 50), "=", 60, GREY, anchor="ms")
    c.save(out / "how-it-works.png")


def _table(out: Path, fonts: Path, label: Path, name: str, chars: str, suffix: str, columns: int) -> None:
    cell_w, cell_h, pad = 150, 128, 20
    rows = -(-len(chars) // columns)
    c = _Canvas((pad * 2 + columns * cell_w, pad * 2 + rows * cell_h), fonts, label)
    for i, char in enumerate(chars):
        x, y = pad + i % columns * cell_w, pad + i // columns * cell_h
        c.draw.rounded_rectangle((x + 3, y + 3, x + cell_w - 4, y + cell_h - 4), 8, PANEL, LINE, 2)
        c.text((x + 32, y + 92), readable(char), 72, GREEN, "Terminal" + suffix, "ms")
        c.text((x + 76, y + 92), readable(char), 72, GREEN, "Starburst" + suffix, "ms")
        c.text((x + 120, y + 92), char, 72, AMBER, "Starburst" + suffix, "ms")
        c.text((x + 75, y + 114), f"U+{ord(char):04X}", 14, GREY, anchor="ms")
    c.save(out / name)


def _punctuation(out: Path, fonts: Path, label: Path) -> None:
    chars, cell = list(build_punctuation()), 110
    c = _Canvas((40 + 11 * cell, 40 + -(-len(chars) // 11) * 128), fonts, label)
    for i, char in enumerate(chars):
        x, y = 20 + i % 11 * cell, 20 + i // 11 * 128
        c.draw.rounded_rectangle((x + 3, y + 3, x + cell - 4, y + 124), 8, PANEL, LINE, 2)
        c.text((x + 32, y + 88), char, 72, GREEN, "Terminal", "ms")
        c.text((x + 78, y + 88), char, 72, GREEN, "Starburst", "ms")
        c.text((x + 55, y + 115), f"U+{ord(char):04X}", 14, GREY, anchor="ms")
    c.save(out / "characters-punctuation.png")


def _catalogue(out: Path, fonts: Path, label: Path) -> None:
    """Black on white, for font catalogues such as Font Library."""
    c = _Canvas((1200, 340), fonts, label, (255, 255, 255))
    c.text((600, 135), readable("CipherCode"), 150, (0, 0, 0), "Terminal", "ms")
    c.text((600, 310), "CipherCode", 150, (0, 0, 0), "Terminal", "ms")
    c.save(out / "catalogue-specimen.png")


def render(out: Path, fonts: Path, label: Path) -> None:
    _banner(out, fonts, label)
    _how(out, fonts, label)
    _table(out, fonts, label, "characters-latin.png", LATIN, "", 8)
    _table(out, fonts, label, "characters-cyrillic.png", "".join(CYRILLIC_UPPER_ORDERED), "Cyrillic", 8)
    _punctuation(out, fonts, label)
    _catalogue(out, fonts, label)
