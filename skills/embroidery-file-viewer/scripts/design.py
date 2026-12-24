"""An embroidery design in memory: the stitches, the threads, and the numbers people ask about.

Coordinates are absolute, in 0.1 mm, X to the right and Y down (as on a screen).
"""
import math

import palettes

STITCH, JUMP, TRIM, COLOR = 0, 1, 2, 3

# (name, width mm, height mm): the sewing field of common hoops, small to large.
HOOPS = [("50 x 50 mm (2x2 in)", 50, 50), ("100 x 100 mm (4x4 in)", 100, 100), ("110 x 126 mm (Janome A)", 110, 126),
         ("130 x 180 mm (5x7 in)", 130, 180), ("140 x 200 mm (Janome B)", 140, 200), ("160 x 260 mm (6x10 in)", 160, 260),
         ("200 x 200 mm (8x8 in)", 200, 200), ("180 x 300 mm (7x12 in)", 180, 300), ("200 x 300 mm (8x12 in)", 200, 300),
         ("240 x 360 mm (9.5x14 in)", 240, 360), ("272 x 408 mm (10.6x16 in)", 272, 408)]
INCH_HOOPS = {(2, 2): (50, 50), (4, 4): (100, 100), (5, 7): (130, 180), (6, 10): (160, 260), (8, 8): (200, 200),
              (7, 12): (180, 300), (8, 12): (200, 300), (9.5, 14): (240, 360), (10.6, 16): (272, 408)}


class Block:
    """Everything sewn with one thread before the machine stops for the next one."""

    def __init__(self, thread, commands):
        self.thread, self.commands = thread, commands
        self.stitches = sum(c[2] == STITCH for c in commands)


class Design:
    def __init__(self, fmt, kind):
        self.fmt = fmt              # "pes", "dst"...
        self.kind = kind            # "Brother PES version 6"
        self.name = ""              # the name saved in the file
        self.info = {}              # author, keywords, hoop...
        self.notes = []             # what the user should know
        self.commands = []          # (x, y, command)
        self.threads = []           # as the file lists them
        self.blocks = []
        self.preview = None         # JPEG bytes, for files we can only show a picture of
        self.saved = {}             # numbers a preview-only file states about itself
        self.x = self.y = 0

    # ---- used by the readers
    def move(self, dx, dy, command):
        self.x += dx
        self.y += dy
        self.commands.append((self.x, self.y, command))

    def mark(self, command):
        self.commands.append((self.x, self.y, command))

    def finish(self):
        """Split the commands into color blocks and give each one its thread."""
        runs = [[]]
        for c in self.commands:
            if c[2] == COLOR:
                runs.append([])
            else:
                runs[-1].append(c)
        sewn = [any(c[2] == STITCH for c in r) for r in runs]
        threads = list(self.threads)
        if len(threads) < len(runs):  # stops with nothing sewn before them didn't get a color in the file
            runs = [r for r, s in zip(runs, sewn) if s]
            sewn = [True] * len(runs)
        while len(threads) < len(runs):
            threads.append(palettes.stand_in(len(threads)))
        self.blocks = [Block(t, r) for r, s, t in zip(runs, sewn, threads) if s]
        return self

    # ---- numbers
    @property
    def stitch_count(self):
        return sum(b.stitches for b in self.blocks)

    @property
    def colors_known(self):
        return all(b.thread.known for b in self.blocks)

    def bounds(self):
        """(left, top, right, bottom) of what is sewn, in 0.1 mm."""
        pts = [c for b in self.blocks for c in b.commands if c[2] == STITCH]
        if not pts:
            return (0, 0, 0, 0)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))

    def size_mm(self):
        l, t, r, b = self.bounds()
        return (round((r - l) / 10, 6), round((b - t) / 10, 6))  # else 100.00000000000001 mm won't fit a 100 mm hoop

    def lines(self, block):
        """Thread lines of a block: lists of points, broken wherever the machine moves without sewing."""
        out, cur = [], []
        for x, y, c in block.commands:
            if c == STITCH:
                cur.append((x, y))
            elif c == JUMP:
                if len(cur) > 1:
                    out.append(cur)
                cur = [(x, y)]
            elif c == TRIM:
                if len(cur) > 1:
                    out.append(cur)
                cur = [cur[-1]] if cur else []
        if len(cur) > 1:
            out.append(cur)
        return out

    def stats(self):
        lengths, trims, moves = [], 0, 0
        per_block = []
        for b in self.blocks:
            total = 0.0
            for line in self.lines(b):
                for (x1, y1), (x2, y2) in zip(line, line[1:]):
                    d = math.hypot(x2 - x1, y2 - y1) / 10
                    lengths.append(d)
                    total += d
            per_block.append(total / 1000)
            last, uncut = None, False
            for _, _, c in b.commands:
                trims += c == TRIM and uncut  # HUS and VIP may move first and cut after
                uncut = c == STITCH or c == JUMP and uncut
                moves += c == JUMP and last != JUMP
                last = c
        w, h = self.size_mm()
        return {"width_mm": round(w, 1), "height_mm": round(h, 1), "width_in": round(w / 25.4, 2),
                "height_in": round(h / 25.4, 2), "stitches": self.stitch_count, "colors": len(self.blocks),
                "trims": trims, "moves_without_sewing": moves, "longest_stitch_mm": round(max(lengths, default=0), 1),
                "thread_m": round(sum(per_block), 1), "thread_m_per_block": [round(x, 1) for x in per_block]}

    def transform(self, scale=1.0, rotate=0, mirror=False):
        """Change size (0.8 to 1.2), turn clockwise by 90, 180 or 270 degrees, or flip left to right."""
        turn = {0: (1, 0, 0, 1), 90: (0, -1, 1, 0), 180: (-1, 0, 0, -1), 270: (0, 1, -1, 0)}[rotate]
        a, b, c, d = turn
        if mirror:  # flip first, then turn
            a, c = -a, -c
        for block in self.blocks:
            block.commands = [((a * x + b * y) * scale, (c * x + d * y) * scale, k) for x, y, k in block.commands]


def parse_hoop(text):
    """'4x4', '5x7in', '100x100' or '130x180mm' to (width mm, height mm)."""
    s = text.lower().replace(" ", "").replace("\u00d7", "x").replace('"', "in")
    unit = "mm" if s.endswith("mm") else "in" if s.endswith("in") else ""
    if unit:
        s = s[:-2]
    try:
        w, h = (float(p.replace("mm", "").replace("in", "")) for p in s.split("x"))
        if not (0 < w < 5000 and 0 < h < 5000):
            raise ValueError
    except ValueError:
        raise ValueError("%r isn't a hoop size like 4x4, 5x7 or 130x180mm" % text)
    if unit == "in" or not unit and max(w, h) <= 20:
        named = INCH_HOOPS.get((min(w, h), max(w, h)))  # a "4x4" hoop sews 100 mm, not 101.6
        if named:
            return named if w <= h else named[::-1]
        return (w * 25.4, h * 25.4)
    return (w, h)


def fit(size, hoop):
    """'fits', 'rotate' (fits when turned 90 degrees) or 'too big'."""
    (w, h), (hw, hh) = size, hoop
    if w <= hw and h <= hh:
        return "fits"
    return "rotate" if h <= hw and w <= hh else "too big"


def smallest_hoop(size):
    for name, w, h in HOOPS:
        how = fit(size, (w, h))
        if how != "too big":
            return name, how
    return None, "too big"
