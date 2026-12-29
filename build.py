import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools import agl
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from PIL import Image

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
FONTS = SITE / "fonts"
UNIT = 64
ASCENT = 13
DESCENT = 3
SIZE = ASCENT + DESCENT
LICENSE = (ROOT / "LICENSE").read_text(encoding="utf-8")
PROJECT = "https://github.com/kevintngo/pipgrove"


def read_glyphs():
    glyphs = {}
    source = (ROOT / "glyphs.txt").read_text(encoding="utf-8")
    for block in source.strip().split("\n\n"):
        header, *rows = block.splitlines()
        code, *_, baseline = header.split()
        char = code if code == ".notdef" else chr(int(code[2:], 16))
        width = len(rows[0])
        if char in glyphs or not 0 < width <= 18:
            raise ValueError(header)
        if any(len(row) != width or set(row) - {"X", "."} for row in rows):
            raise ValueError(header)
        cells = {
            (x, y)
            for y, row in enumerate(reversed(rows), int(baseline))
            for x, pixel in enumerate(row)
            if pixel == "X"
        }
        if any(y < -DESCENT or y >= ASCENT for x, y in cells):
            raise ValueError(header)
        glyphs[char] = cells, width
    return glyphs


def contours(cells):
    edges = set()
    for x, y in cells:
        corners = [(x, y), (x, y + 1), (x + 1, y + 1), (x + 1, y), (x, y)]
        for start, end in zip(corners, corners[1:]):
            if (end, start) in edges:
                edges.remove((end, start))
            else:
                edges.add((start, end))

    while edges:
        start, end = min(edges)
        path = [start]
        while True:
            edges.remove((start, end))
            if end == path[0]:
                break
            x, y = end
            dx, dy = x - start[0], y - start[1]
            turns = [(x + dy, y - dx), (x + dx, y + dy), (x - dy, y + dx)]
            following = next(point for point in turns if (end, point) in edges)
            if following != turns[1]:
                path.append(end)
            start, end = end, following
        yield path


def outline(cells):
    pen = TTGlyphPen(None)
    for first, *rest in contours(cells):
        pen.moveTo((first[0] * UNIT, first[1] * UNIT))
        for x, y in rest:
            pen.lineTo((x * UNIT, y * UNIT))
        pen.closePath()
    return pen.glyph()


def build_fonts(glyphs, characters):
    cmap = {ord(c): agl.UV2AGL.get(ord(c), f"uni{ord(c):04X}") for c in characters}
    shapes = {}
    metrics = {}
    for char, (cells, width) in glyphs.items():
        name = char if char == ".notdef" else cmap[ord(char)]
        shapes[name] = outline(cells)
        bearing = min((x for x, y in cells), default=0)
        metrics[name] = ((width + 1) * UNIT, bearing * UNIT)

    builder = FontBuilder(SIZE * UNIT, isTTF=True)
    builder.setupGlyphOrder([".notdef", *cmap.values()])
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(shapes)
    builder.setupHorizontalMetrics(metrics)
    ascent, descent = ASCENT * UNIT, DESCENT * UNIT
    builder.setupHorizontalHeader(ascent=ascent, descent=-descent, lineGap=0)
    builder.setupNameTable({
        "familyName": "Pipgrove 16",
        "styleName": "Regular",
        "uniqueFontIdentifier": "1.000;PIPG;Pipgrove16-Regular",
        "fullName": "Pipgrove 16 Regular",
        "psName": "Pipgrove16-Regular",
        "version": "Version 1.000",
        "description": "A pixel typeface for game menus and dialogue.",
        "copyright": LICENSE.splitlines()[2],
        "licenseDescription": LICENSE,
        "licenseInfoURL": PROJECT + "/blob/main/LICENSE",
    })
    builder.setupOS2(
        sTypoAscender=ascent, sTypoDescender=-descent, sTypoLineGap=0,
        usWinAscent=ascent, usWinDescent=descent, sxHeight=7 * UNIT,
        sCapHeight=10 * UNIT, fsType=0, fsSelection=0xC0, version=4,
        achVendID="PIPG", usWeightClass=400, usDefaultChar=0, usBreakChar=32,
        yStrikeoutPosition=4 * UNIT, yStrikeoutSize=UNIT,
    )
    builder.setupPost(underlinePosition=-2 * UNIT, underlineThickness=UNIT)
    builder.setupMaxp()
    font = builder.font
    font["gasp"] = newTable("gasp")
    font["gasp"].gaspRange = {65535: 10}
    font.recalcTimestamp = False
    font["head"].created = font["head"].modified = 3881347200
    for extension in ("ttf", "woff2"):
        font.flavor = None if extension == "ttf" else extension
        builder.save(FONTS / f"Pipgrove16-Regular.{extension}")


def build_bitmap(glyphs, characters):
    size = 512
    if len(characters) > (size // 20) ** 2:
        raise ValueError("Glyphs exceed the bitmap atlas size")
    page = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    lines = [
        f'info face="Pipgrove 16" size={SIZE} bold=0 italic=0 charset="" unicode=1 '
        'stretchH=100 smooth=0 aa=1 padding=0,0,0,0 spacing=2,2 outline=0',
        f'common lineHeight={SIZE} base={ASCENT} scaleW={size} scaleH={size} '
        'pages=1 packed=0 alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4',
        'page id=0 file="Pipgrove16.png"',
        f"chars count={len(characters)}",
    ]
    for index, char in enumerate(characters):
        cells, width = glyphs[char]
        row, column = divmod(index, size // 20)
        x, y = 2 + column * 20, 2 + row * 20
        for dx, dy in cells:
            page.putpixel((x + dx, y + ASCENT - 1 - dy), (255, 255, 255, 255))
        lines.append(
            f"char id={ord(char)} x={x} y={y} width={width} height={SIZE} "
            f"xoffset=0 yoffset=0 xadvance={width + 1} page=0 chnl=15"
        )
    lines.append("kernings count=0")
    page.save(FONTS / "Pipgrove16.png")
    (FONTS / "Pipgrove16.fnt").write_text("\n".join(lines) + "\n", encoding="ascii")


def package():
    files = ["Pipgrove16-Regular.ttf", "Pipgrove16-Regular.woff2",
             "Pipgrove16.fnt", "Pipgrove16.png"]
    with ZipFile(SITE / "Pipgrove16.zip", "w") as archive:
        for path in [ROOT / "LICENSE", *(FONTS / name for name in files)]:
            entry = ZipInfo("Pipgrove16/" + path.name, (2026, 12, 29, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)


def main():
    FONTS.mkdir(parents=True, exist_ok=True)
    glyphs = read_glyphs()
    characters = sorted(c for c in glyphs if len(c) == 1)
    build_fonts(glyphs, characters)
    build_bitmap(glyphs, characters)
    (SITE / "characters.json").write_text(json.dumps("".join(characters)) + "\n")
    package()
    print(f"Built Pipgrove 16 with {len(characters)} characters.")


if __name__ == "__main__":
    main()
