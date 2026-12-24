"""The printable worksheet: picture, facts and thread order, then the design at its real size for placing it on the
fabric. Vector drawing with the PDF base fonts, so nothing is embedded. Standard library only."""
import math
import zlib

import picture
from picture import num

PAPER = {"letter": (612, 792), "a4": (595.28, 841.89)}
MARGIN = 36
MM = 72 / 25.4  # points per mm
UNIT = MM / 10  # points per 0.1 mm

_W = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + \
     [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722,
      778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500,
      556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500,
      500, 500, 334, 260, 334, 584]


def text_width(s, size):
    return sum(_W[ord(c) - 32] if 32 <= ord(c) <= 126 else 556 for c in s) * size / 1000


def clip(s, size, width):
    while text_width(s, size) > width:
        s = s[:-2] + "\u2026" if len(s) > 2 else ""
    return s


def _esc(s):
    return s.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _rgb(rgb):
    return "%.3f %.3f %.3f" % tuple(c / 255 for c in rgb)


class Page:
    def __init__(self):
        self.ops = []

    def raw(self, s):
        self.ops.append(s.encode("latin-1"))

    def text(self, x, y, s, size=10, bold=False, gray=0.0):
        self.ops.append(b"%.2f g BT /%s %.1f Tf %.2f %.2f Td (%s) Tj ET" % (
            gray, b"F2" if bold else b"F1", size, x, y, _esc(s)))

    def line(self, x1, y1, x2, y2, width=0.5, gray=0.6):
        self.raw("%.2f G %.2f w %.2f %.2f m %.2f %.2f l S" % (gray, width, x1, y1, x2, y2))

    def box(self, x, y, w, h, fill):
        self.raw("%s rg 0.6 G 0.5 w %.2f %.2f %.2f %.2f re B" % (_rgb(fill), x, y, w, h))

    def design(self, x, y, scale):
        """The drawing with its center at x, y. scale 1 is real size."""
        self.raw("q %.5f 0 0 %.5f %.2f %.2f cm /D Do Q" % (scale * UNIT, -scale * UNIT, x, y))


def drawing(design):
    """The design as one PDF drawing around its center, used on every page."""
    left, top, right, bottom = design.bounds()
    cx, cy = (left + right) / 2, (top + bottom) / 2
    ops = ["1 J 1 j"]
    for b in design.blocks:
        path = "\n".join(" ".join("%s %s %s" % (num(x - cx), num(y - cy), "l" if k else "m") for k, (x, y) in enumerate(line))
                         for line in design.lines(b))
        if path:
            # a thin lighter copy on top gives each row its own edge
            for color, width in ((picture.shade(b.thread.rgb, 0.7), 3.6), (picture.shade(b.thread.rgb, 1), 2.6)):
                ops.append("%s RG %s w %s S" % (_rgb(color), width, path))
    return "\n".join(ops).encode("latin-1"), (right - left) / 2 + 4, (bottom - top) / 2 + 4


def build(design, title, facts, paper="letter"):
    """PDF bytes. facts is a list of (label, value); the thread table comes from the design."""
    pw, ph = PAPER[paper]
    pages, stats = [], design.stats()
    form, hw, hh = drawing(design)

    def header(p, right=""):
        p.text(MARGIN, ph - MARGIN - 8, clip(title, 15, pw - 2 * MARGIN - 130), 15, True)
        p.text(pw - MARGIN - text_width(right, 9), ph - MARGIN - 6, right, 9, gray=0.4)
        pages.append(p)
        return p
    p = header(Page(), "Embroidery worksheet")

    # picture on the left, facts on the right
    bw, bh, by = 300, 300, ph - MARGIN - 325
    cloth = picture.fabric_for(design)
    p.box(MARGIN, by, bw, bh, (255, 255, 255) if cloth == 0xF4F1EA else picture.shade(cloth, 1))
    p.design(MARGIN + bw / 2, by + bh / 2, min((bw - 16) / 2 / (hw * UNIT), (bh - 16) / 2 / (hh * UNIT)))
    x, y = MARGIN + bw + 16, by + bh - 10
    for label, value in facts:
        p.text(x, y, label, 8, gray=0.4)
        words, row = value.split(), ""
        for word in words + [None]:
            if word is None or text_width(row + " " + word, 10) > pw - MARGIN - x:
                y -= 12
                p.text(x, y, clip(row, 10, pw - MARGIN - x), 10)
                row = word or ""
            else:
                row = (row + " " + word).strip()
        y -= 15

    # thread order
    y = min(y, by) - 24
    cols = [(0, "Stop"), (34, "Color"), (70, "Thread"), (pw - 2 * MARGIN - 150, "Stitches"), (pw - 2 * MARGIN - 60, "Thread length")]

    def heads():
        for dx, name in cols:
            p.text(MARGIN + dx, y, name, 8, True, 0.3)
        p.line(MARGIN, y - 4, pw - MARGIN, y - 4)
    heads()
    for n, (b, metres) in enumerate(zip(design.blocks, stats["thread_m_per_block"]), 1):
        y -= 18
        if y < MARGIN + 8:
            p = header(Page(), "Thread order, continued")
            y = ph - MARGIN - 34
            heads()
            y -= 18
        p.text(MARGIN + 4, y, str(n), 10)
        p.box(MARGIN + 34, y - 3, 24, 12, picture.shade(b.thread.rgb, 1))
        name = b.thread.label() if b.thread.known else "not in the file (color shown is a stand-in)"
        if b.thread.known and name != b.thread.hex:
            name += "  " + b.thread.hex
        p.text(MARGIN + 70, y, clip(name, 10, pw - 2 * MARGIN - 230), 10)
        p.text(MARGIN + cols[3][0], y, format(b.stitches, ","), 10)
        p.text(MARGIN + cols[4][0], y, "%.1f m" % metres, 10)

    # real size, on as many sheets as it takes
    area_w, area_h = pw - 2 * MARGIN, ph - 2 * MARGIN - 40
    nx, ny = math.ceil(2 * hw * UNIT / area_w), math.ceil(2 * hh * UNIT / area_h)
    for j in range(ny):
        for i in range(nx):
            p = header(Page(), "Real size%s" % ("" if nx * ny == 1 else ", sheet %d of %d (row %d, column %d)" % (
                j * nx + i + 1, nx * ny, j + 1, i + 1)))
            x0, y0 = MARGIN, MARGIN + 20
            # the whole grid of sheets is centered on the design
            cx = x0 + area_w * (nx / 2 - i)
            cy = y0 + area_h * (1 - ny / 2 + j)
            p.raw("q %.2f %.2f %.2f %.2f re W n" % (x0, y0, area_w, area_h))
            p.design(cx, cy, 1)
            p.raw("[4 3] 0 d")
            p.line(cx, y0, cx, y0 + area_h, 0.4, 0.45)
            p.line(x0, cy, x0 + area_w, cy, 0.4, 0.45)
            p.raw("[] 0 d Q")
            if nx * ny > 1:
                p.raw("0.8 G 0.4 w %.2f %.2f %.2f %.2f re S" % (x0, y0, area_w, area_h))
            p.line(MARGIN, MARGIN, MARGIN + 50 * MM, MARGIN, 1, 0)
            for end in (0, 50 * MM):
                p.line(MARGIN + end, MARGIN - 3, MARGIN + end, MARGIN + 3, 1, 0)
            p.text(MARGIN + 50 * MM + 8, MARGIN - 3, "This line is 50 mm (1.97 in) when printed at 100%, not \"fit to page\". "
                   "Dashed lines cross at the center.", 8, gray=0.3)
    return _file(pages, form, hw, hh, pw, ph, title)


def _file(pages, form, hw, hh, pw, ph, title):
    def stream(head, body):
        body = zlib.compress(body, 6)
        return b"<< " + head + b" /Filter /FlateDecode /Length %d >>\nstream\n" % len(body) + body + b"\nendstream"
    first = 7  # objects 1 to 6 are shared
    kids = " ".join("%d 0 R" % (first + 2 * k) for k in range(len(pages)))
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(pages))).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
            stream(b"/Type /XObject /Subtype /Form /BBox [%.1f %.1f %.1f %.1f]" % (-hw, -hh, hw, hh), form),
            b"<< /Title (" + _esc(title) + b") /Producer (Embroidery File Viewer, lorchlabs.com) >>"]
    for k, p in enumerate(pages):
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> "
                    b"/XObject << /D 5 0 R >> >> /Contents %d 0 R >>" % (pw, ph, first + 2 * k + 1))
        objs.append(stream(b"", b"\n".join(p.ops)))
    out, places = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for n, body in enumerate(objs, 1):
        places.append(len(out))
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    table = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % x for x in places)
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info 6 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, table)
    return bytes(out)
