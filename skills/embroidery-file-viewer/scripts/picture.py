"""Pictures of a design: PNG drawn stitch by stitch, and SVG. Standard library only."""
import math
import struct
import zlib

import palettes

THREAD = 3.8  # drawn thread width in 0.1 mm; 40-weight embroidery thread is about 0.4 mm


def shade(rgb, f):
    """f below 1 darkens, above 1 moves toward white."""
    parts = (rgb >> 16, rgb >> 8 & 255, rgb & 255)
    return tuple(int(c * f) if f <= 1 else int(c + (255 - c) * (f - 1)) for c in parts)


def fabric_for(design):
    """An off-white cloth, or a darker one when a thread would disappear on it."""
    rgbs = {b.thread.rgb for b in design.blocks}
    return max((0xF4F1EA, 0x5B6A78, 0x26303A), key=lambda cloth: (
        min(0.2, min((palettes.distance(cloth, c) for c in rgbs), default=0.2))))


def _strip(buf, w, h, x1, y1, x2, y2, half, value):
    """Fill the band of half-width half around the line."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = (dx / length, dy / length) if length else (1.0, 0.0)
    reach_y, end = abs(uy) * half + abs(ux) * half, length + half / 2
    for y in range(max(0, math.ceil(min(y1, y2) - reach_y)), min(h - 1, int(max(y1, y2) + reach_y)) + 1):
        r = y - y1
        lo, hi = 0.0, w - 1.0
        if abs(uy) > 1e-9:  # across the line: within half on both sides
            a, b = x1 + (r * ux - half) / uy, x1 + (r * ux + half) / uy
            lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
        elif abs(r) > half:
            continue
        if abs(ux) > 1e-9:  # along the line: between its ends
            a, b = x1 + (-half / 2 - r * uy) / ux, x1 + (end - r * uy) / ux
            lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
        a, b = math.ceil(lo), int(hi)
        if b >= a:
            buf[y * w + a:y * w + b + 1] = bytes((value,)) * (b - a + 1)


def png(design, size=900, fabric=None):
    """PNG bytes, size pixels on the long side."""
    left, top, right, bottom = design.bounds()
    fabric = fabric_for(design) if fabric is None else fabric
    margin = max(right - left, bottom - top, 10) * 0.04 + THREAD
    left, top, right, bottom = left - margin, top - margin, right + margin, bottom + margin
    scale = 2 * size / max(right - left, bottom - top)  # drawn twice as big, then averaged down
    w, h = (max(1, round((right - left) * scale / 2)) * 2, max(1, round((bottom - top) * scale / 2)) * 2)
    half = max(THREAD * scale / 2, 1.0)
    buf, colors, slots = bytearray(w * h), [shade(fabric, 1)], {}
    for block in design.blocks:
        rgb = block.thread.rgb
        if rgb not in slots:
            if len(colors) > 250:  # one byte per dot: past 62 colors, share the closest
                rgb = min(slots, key=lambda c: palettes.distance(c, rgb))
            else:
                slots[rgb] = len(colors)
                colors += [shade(rgb, 0.62), shade(rgb, 0.88), shade(rgb, 1), shade(rgb, 1.18)]
        base = slots[rgb]
        for line in design.lines(block):
            pts = [((x - left) * scale, (y - top) * scale) for x, y in line]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if half > 1.5:
                    _strip(buf, w, h, x1, y1, x2, y2, half, base)
                # thread catches the light differently in each direction
                angle = math.atan2(y2 - y1, x2 - x1) % math.pi
                _strip(buf, w, h, x1, y1, x2, y2, half * 0.72, base + 1 + min(2, int(angle / math.pi * 3)))
    tables = [bytes(c[k] for c in colors).ljust(256, b"\0") for k in range(3)]
    raw = bytearray()
    for y in range(0, h, 2):
        a, b = buf[y * w:(y + 1) * w], buf[(y + 1) * w:(y + 2) * w]
        row = bytearray(w // 2 * 3)
        for k, table in enumerate(tables):
            p, q = a.translate(table), b.translate(table)
            row[k::3] = bytes([(i + j + m + n) >> 2 for i, j, m, n in zip(p[::2], p[1::2], q[::2], q[1::2])])
        raw += b"\0" + row
    return encode(w // 2, h // 2, raw)


def encode(w, h, raw):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def num(v):
    return ("%.1f" % v).rstrip("0").rstrip(".") if v % 1 else "%d" % v


def svg(design, fabric=None):
    """Real size, one group per color, on a clear background unless a fabric is given."""
    left, top, right, bottom = design.bounds()
    m = THREAD
    w, h = right - left + 2 * m, bottom - top + 2 * m
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="%s %s %s %s" fill="none" '
           'stroke-linecap="round" stroke-linejoin="round">' % (
               num(w / 10), num(h / 10), num(left - m), num(top - m), num(w), num(h))]
    if fabric is not None:
        out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#%06x"/>' % (num(left - m), num(top - m), num(w), num(h), fabric))
    for n, block in enumerate(design.blocks, 1):
        d = "".join("M" + "L".join("%s %s" % (num(x), num(y)) for x, y in line) for line in design.lines(block))
        label = "%d %s" % (n, block.thread.label())
        label = label.replace("&", "&amp;").replace("<", "&lt;")
        out.append('<path id="color-%d" d="%s" stroke="%s" stroke-width="%s"><title>%s</title></path>' % (
            n, d, block.thread.hex.lower(), num(THREAD * 0.8), label))
    return "\n".join(out + ["</svg>"]) + "\n"
