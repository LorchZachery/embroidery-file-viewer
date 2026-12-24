"""Thread palettes that embroidery files point into by number, and the closest-color search.

The palettes come from pyembroidery (MIT, see NOTICE.md). Each line is "RRGGBB catalog-number name"; the line's
position in the list is the number the file stores. "-" means the file format doesn't use that number.
"""


class Thread:
    """One thread: rgb is an int 0xRRGGBB. known is False for a stand-in color the file doesn't contain."""
    __slots__ = ("rgb", "name", "code", "brand", "known")

    def __init__(self, rgb, name="", code="", brand="", known=True):
        self.rgb, self.name, self.code, self.brand, self.known = rgb & 0xFFFFFF, name, code, brand, known

    @property
    def hex(self):
        return "#%06X" % self.rgb

    def label(self):
        words = " ".join(x for x in (self.brand, self.code, self.name) if x)
        return words or self.hex


def _load(text, brand):
    out = []
    for line in text.strip().split("\n"):
        if line == "-":
            out.append(None)
            continue
        rgb, code, name = line.split(" ", 2)
        out.append(Thread(int(rgb, 16), name, code, brand))
    return out


BROTHER = _load("""
-
0e1f7c 1 Prussian Blue
0a55a3 2 Blue
008777 3 Teal Green
4b6baf 4 Cornflower Blue
ed171f 5 Red
d15c00 6 Reddish Brown
913697 7 Magenta
e49acb 8 Light Lilac
915fac 9 Lilac
9ed67d 10 Mint Green
e8a900 11 Deep Gold
feba35 12 Orange
ffff00 13 Yellow
70bc1f 14 Lime Green
ba9800 15 Brass
a8a8a8 16 Silver
7d6f00 17 Russet Brown
ffffb3 18 Cream Brown
4f5556 19 Pewter
000000 20 Black
0b3d91 21 Ultramarine
770176 22 Royal Purple
293133 23 Dark Gray
2a1301 24 Dark Brown
f64a8a 25 Deep Rose
b27624 26 Light Brown
fcbbc5 27 Salmon Pink
fe370f 28 Vermilion
f0f0f0 29 White
6a1c8a 30 Violet
a8ddc4 31 Seacrest
2584bb 32 Sky Blue
feb343 33 Pumpkin
fff36b 34 Cream Yellow
d0a660 35 Khaki
d15400 36 Clay Brown
66ba49 37 Leaf Green
134a46 38 Peacock Blue
878787 39 Gray
d8ccc6 40 Warm Gray
435607 41 Dark Olive
fdd9de 42 Flesh Pink
f993bc 43 Pink
003822 44 Deep Green
b2afd4 45 Lavender
686ab0 46 Wisteria Violet
efe3b9 47 Beige
f73866 48 Carmine
b54b64 49 Amber Red
132b1a 50 Olive Green
c70156 51 Dark Fuchsia
fe9e32 52 Tangerine
a8deeb 53 Light Blue
00673e 54 Emerald Green
4e2990 55 Purple
2f7e20 56 Moss Green
ffcccc 57 Flesh Pink
ffd911 58 Harvest Gold
095ba6 59 Electric Blue
f0f970 60 Lemon Yellow
e3f35b 61 Fresh Green
ff9900 62 Orange
fff08d 63 Cream Yellow
ffc8c8 64 Applique
""", "Brother")

JANOME = _load("""
-
000000 002 Black
ffffff 001 White
ffff17 204 Yellow
ff6600 203 Orange
2f5933 219 Olive Green
237336 226 Green
65c2c8 217 Sky
ab5a96 208 Purple
f669a0 201 Pink
ff0000 225 Red
b1704e 214 Brown
0b2f84 207 Blue
e4c35d 003 Gold
481a05 205 Dark Brown
ac9cc7 209 Pale Violet
fcf294 210 Pale Yellow
f999b7 211 Pale Pink
fab381 212 Peach
c9a480 213 Beige
970533 215 Wine Red
a0b8cc 216 Pale Sky
7fc21c 218 Yellow Green
e5e5e5 220 Silver Gray
889b9b 221 Gray
98d6bd 227 Pale Aqua
b2e1e3 228 Baby Blue
368ba0 229 Powder Blue
4f83ab 230 Bright Blue
386a91 231 Slate Blue
071650 232 Navy Blue
f999a2 233 Salmon Pink
f9676b 234 Coral
e3311f 235 Burnt Orange
e2a188 236 Cinnamon
b59474 237 Umber
e4cf99 238 Blond
ffcb00 239 Sunflower
e1add4 240 Orchid Pink
c3007e 241 Peony Purple
80004b 242 Burgundy
540571 243 Royal Purple
b10525 244 Cardinal Red
cae0c0 245 Opal Green
899856 246 Moss Green
5c941a 247 Meadow Green
003114 248 Dark Green
5dae94 249 Aquamarine
4cbf8f 250 Emerald Green
007772 251 Peacock Green
595b61 252 Dark Gray
fffff2 253 Ivory White
b15818 254 Hazel
cb8a07 255 Toast
986c80 256 Salmon
98692d 257 Cocoa Brown
4d3419 258 Sienna
4c330b 259 Sepia
33200a 260 Dark Sepia
523a97 261 Violet Blue
0d217e 262 Blue Ink
1e77ac 263 Sola Blue
b2dd53 264 Green Dust
f33689 265 Crimson
de649e 266 Floral Pink
984161 267 Wine
4c5612 268 Olive Drab
4c881f 269 Meadow
e4de79 270 Mustard
cb8a1a 271 Yellow Ocher
cba21c 272 Old Gold
ff9805 273 Honey Dew
fcb257 274 Tangerine
ffe505 275 Canary Yellow
f0331f 202 Vermilion
1a842d 206 Bright Green
386cae 222 Ocean Blue
e3c4b4 223 Beige Gray
e3ac81 224 Bamboo
""", "Janome")

SEW = _load("""
000000 0 Unknown
000000 1 Black
ffffff 2 White
ffff17 3 Sunflower
faa060 4 Hazel
5c7649 5 Green Dust
40c030 6 Green
65c2c8 7 Sky
ac80be 8 Purple
f5bccb 9 Pink
ff0000 10 Red
c08000 11 Brown
0000f0 12 Blue
e4c35d 13 Gold
a52a2a 14 Dark Brown
d5b0d4 15 Pale Violet
fcf294 16 Pale Yellow
f0d0c0 17 Pale Pink
ffc000 18 Peach
c9a480 19 Beige
9b3d4b 20 Wine Red
a0b8cc 21 Pale Sky
7fc21c 22 Yellow Green
b9b9b9 23 Silver Grey
a0a0a0 24 Grey
98d6bd 25 Pale Aqua
b8f0f0 26 Baby Blue
368ba0 27 Powder Blue
4f83ab 28 Bright Blue
386a91 29 Slate Blue
00206b 30 Nave Blue
e5c5ca 31 Salmon Pink
f9676b 32 Coral
e3311f 33 Burnt Orange
e2a188 34 Cinnamon
b59474 35 Umber
e4cf99 36 Blonde
e1cb00 37 Sunflower
e1add4 38 Orchid Pink
c3007e 39 Peony Purple
80004b 40 Burgundy
a060b0 41 Royal Purple
c04020 42 Cardinal Red
cae0c0 43 Opal Green
899856 44 Moss Green
00aa00 45 Meadow Green
218a21 46 Dark Green
5dae94 47 Aquamarine
4cbf8f 48 Emerald Green
007772 49 Peacock Green
707070 50 Dark Grey
f2ffff 51 Ivory White
b15818 52 Hazel
cb8a07 53 Toast
f7927b 54 Salmon
98692d 55 Cocoa Brown
a27148 56 Sienna
7b554a 57 Sepia
4f3946 58 Dark Sepia
523a97 59 Violet Blue
0000a0 60 Blue Ink
0096de 61 Solar Blue
b2dd53 62 Green Dust
fa8fbb 63 Crimson
de649e 64 Floral Pink
b55066 65 Wine
5e5747 66 Olive Drab
4c881f 67 Meadow
e4dc79 68 Canary Yellow
cb8a1a 69 Toast
c6aa42 70 Beige
ecb02c 71 Honey Dew
f88040 72 Tangerine
ffe505 73 Ocean Blue
fa7a7a 74 Sepia
6be000 75 Royal Purple
386cae 76 Yellow Ocher
d0bab0 77 Beige Grey
e3be81 78 Bamboo
""", "Janome")

VIKING = _load("""
000000 026 Black
0000e7 005 Blue
00c600 002 Green
ff0000 014 Red
840084 008 Purple
ffff00 020 Yellow
848484 024 Grey
8484e7 006 Light Blue
00ff84 003 Light Green
ff7b31 017 Orange
ff8ca5 011 Pink
845200 028 Brown
ffffff 022 White
000084 004 Dark Blue
008400 001 Dark Green
7b0000 013 Dark Red
ff6384 015 Light Red
522952 007 Dark Purple
ff00ff 009 Light Purple
ffde00 019 Dark Yellow
ffff9c 021 Light Yellow
525252 025 Dark Grey
d6d6d6 023 Light Grey
ff5208 016 Dark Orange
ff9c5a 018 Light Orange
ff52b5 010 Dark Pink
ffc6de 012 Light Pink
523100 027 Dark Brown
b5a584 029 Light Brown
""", "Husqvarna Viking")

SHV = _load("""
000000 0 Black
0000ff 1 Blue
33cc66 2 Green
ff0000 3 Red
ff00ff 4 Purple
ffff00 5 Yellow
7f7f7f 6 Gray
339aff 7 Light Blue
00ff00 8 Light Green
ff7f00 9 Orange
ffa0b4 10 Pink
994b00 11 Brown
ffffff 12 White
000000 13 Black
000000 14 Black
000000 15 Black
000000 16 Black
000000 17 Black
000000 18 Black
ff7f7f 19 Light Red
ff7fff 20 Light Purple
ffff99 21 Light Yellow
c0c0c0 22 Light Gray
000000 23 Black
000000 24 Black
ffa541 25 Light Orange
ffcccc 26 Light Pink
af5a0a 27 Light Brown
000000 28 Black
000000 29 Black
000000 30 Black
000000 31 Black
000000 32 Black
00007f 33 Dark Blue
007f00 34 Dark Green
7f0000 35 Dark Red
7f007f 36 Dark Purple
c8c800 37 Dark Yellow
3c3c3c 38 Dark Gray
000000 39 Black
000000 40 Black
e83f00 41 Dark Orange
ff667a 42 Dark Pink
""", "Husqvarna Viking")


# Stand-in colors for files that hold no colors (DST, EXP...): easy to tell apart, not a guess at the real thread.
STAND_IN = [0x1F4E9E, 0xC62828, 0x2E7D32, 0xF9A825, 0x6A1B9A, 0x00838F, 0xD84315, 0x5D4037, 0xAD1457, 0x558B2F,
            0x37474F, 0x0288D1]


def stand_in(i):
    return Thread(STAND_IN[i % len(STAND_IN)], known=False)


def oklab(rgb):
    """Lightness and two hue axes that match how eyes see color (Oklab, Björn Ottosson, public domain)."""
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
               for v in ((rgb >> 16) / 255, (rgb >> 8 & 255) / 255, (rgb & 255) / 255))
    l, m, s = (v ** (1 / 3) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
                                      0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                                      0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def distance(a, b):
    """How different two colors look; 0 is identical. Hue counts double, so a dull green stays green."""
    (l1, a1, b1), (l2, a2, b2) = oklab(a), oklab(b)
    return ((l1 - l2) ** 2 + 4 * (a1 - a2) ** 2 + 4 * (b1 - b2) ** 2) ** 0.5


def nearest(rgb, palette, avoid=()):
    """Index of the closest thread in a palette, skipping the numbers in avoid."""
    best = min((i for i, t in enumerate(palette) if t and i not in avoid), key=lambda i: distance(rgb, palette[i].rgb))
    return best


NAMES = {t.name.lower(): t.rgb for p in (JANOME, BROTHER) for t in p if t}
NAMES.update({"black": 0x000000, "white": 0xFFFFFF, "red": 0xD32F2F, "green": 0x2E7D32, "blue": 0x1565C0,
              "yellow": 0xFFEB3B, "orange": 0xF57C00, "purple": 0x7B1FA2, "pink": 0xF48FB1, "brown": 0x6D4C41,
              "gray": 0x9E9E9E, "grey": 0x9E9E9E, "navy": 0x0D1B5E, "gold": 0xD4A017, "silver": 0xC0C0C0,
              "teal": 0x00897B, "maroon": 0x7B1E2B, "beige": 0xE8D9B5, "tan": 0xD2B48C, "turquoise": 0x40C4C8,
              "lavender": 0xB39DDB, "cream": 0xFFF6D5, "lime": 0x9CCC3C, "light blue": 0x90CAF9, "dark green": 0x1B4D20,
              "dark blue": 0x0D2F6E, "light green": 0xA5D6A7, "burgundy": 0x6D1A2D, "royal blue": 0x2146C7})


def parse_color(text):
    """'#A0522D', 'A0522D' or 'navy' to a Thread. ValueError when it isn't a color."""
    s = text.strip()
    h = s.lstrip("#")
    if len(h) == 6 and all(c in "0123456789abcdefABCDEF" for c in h):
        return Thread(int(h, 16))
    if s.startswith("#") and len(h) == 3 and all(c in "0123456789abcdefABCDEF" for c in h):
        return Thread(int("".join(c * 2 for c in h), 16))
    if s.lower() in NAMES:
        return Thread(NAMES[s.lower()], s.lower())
    raise ValueError("%r isn't a color I know; use a name like navy or a code like #1B2A6B" % text)
