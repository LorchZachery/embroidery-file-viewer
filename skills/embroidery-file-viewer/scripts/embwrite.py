"""Writers for machine embroidery files: PES, DST, JEF, EXP, VP3 and XXX. Standard library only.

write(design, fmt) returns (bytes, notes). The layouts follow pyembroidery (MIT, see NOTICE.md).
"""
import datetime as dt
import math
import struct

import palettes
from design import COLOR, JUMP, STITCH, TRIM


class CantWrite(Exception):
    """This design doesn't fit in that format; the message says why."""


def steps(design):
    """[(command, dx, dy)] for a machine, in whole 0.1 mm around the design's center. Moves without sewing are folded
    into one, and each color starts by moving to its first needle point."""
    left, top, right, bottom = design.bounds()
    cx, cy = (left + right) / 2, (top + bottom) / 2
    out, x, y = [], 0, 0
    for n, block in enumerate(design.blocks):
        if n:
            out.append((COLOR, 0, 0))
        moved_to, first = None, True
        for px, py, command in block.commands:
            px, py = round(px - cx), round(py - cy)
            if command == JUMP:
                moved_to = (px, py)
            elif command == TRIM:
                if out and out[-1][0] == STITCH:
                    out.append((TRIM, 0, 0))
            else:
                if first:
                    moved_to, first = moved_to or (px, py), False
                if moved_to and moved_to != (x, y):
                    out.append((JUMP, moved_to[0] - x, moved_to[1] - y))
                    x, y = moved_to
                moved_to = None
                out.append((STITCH, px - x, py - y))
                x, y = px, py
    return out


def split(ops, limit):
    """The same steps with every move cut into parts of at most limit."""
    for command, dx, dy in ops:
        n = max(1, math.ceil(max(abs(dx), abs(dy)) / limit))
        x = y = 0
        for k in range(1, n + 1):
            nx, ny = round(dx * k / n), round(dy * k / n)
            yield command, nx - x, ny - y
            x, y = nx, ny


def match(blocks, palette):
    """Palette numbers for the blocks' threads: the closest color, a different one for each different thread."""
    chosen, out = {}, []
    for b in blocks:
        if b.thread.rgb not in chosen:
            taken = set(chosen.values()) if len(chosen) < len(palette) // 2 else set(out[-1:])
            chosen[b.thread.rgb] = palettes.nearest(b.thread.rgb, palette, taken)
        out.append(chosen[b.thread.rgb])
    return out


def matched_note(blocks, numbers, palette, brand):
    pairs = []
    for b, n in zip(blocks, numbers):
        pair = "%s to %s %s" % (b.thread.hex, palette[n].code or n, palette[n].name)
        if palette[n].rgb != b.thread.rgb and pair not in pairs:
            pairs.append(pair)
    if not pairs:
        return []
    more = "" if len(pairs) <= 6 else " and %d more" % (len(pairs) - 6)
    return ["colors were matched to %s's thread list: %s%s" % (brand, ", ".join(pairs[:6]), more)]


def ascii_name(design, size):
    return (design.name or "design").encode("ascii", "replace").replace(b"\r", b" ")[:size]


def s16(v):
    return struct.pack("<h", max(-32768, min(32767, int(v))))


# --------------------------------------------------------------------------------------------------------- Tajima DST

def dst_record(dx, dy, low):
    bits = 0
    # (value, bit when positive, bit when negative) of the 24-bit record b0 b1 b2; Y counts upward
    for v, places in ((dx, ((81, 18, 19), (27, 10, 11), (9, 2, 3), (3, 8, 9), (1, 0, 1))),
                      (-dy, ((81, 21, 20), (27, 13, 12), (9, 5, 4), (3, 15, 14), (1, 7, 6)))):
        for weight, plus, minus in places:
            if v > weight // 2:
                bits |= 1 << plus
                v -= weight
            elif v < -(weight // 2):
                bits |= 1 << minus
                v += weight
    return struct.pack("<I", bits | low << 16)[:3]


def write_dst(design):
    ops, body, x, y, count = steps(design), bytearray(), 0, 0, 0
    for command, dx, dy in split(ops, 121):
        if command == TRIM:  # DST has no trim; three moves in a row make the machine cut the thread
            for d in (2, -4, 2):
                body += dst_record(d, d, 0x83)
        else:
            body += dst_record(dx, dy, {STITCH: 3, JUMP: 0x83, COLOR: 0xC3}[command])
        x, y = x + dx, y + dy
    count = len(body) // 3
    left, top, right, bottom = design.bounds()
    w, h = math.ceil((right - left) / 2), math.ceil((bottom - top) / 2)
    head = b"LA:%-16s\r" % ascii_name(design, 16)
    head += ("ST:%7d\rCO:%3d\r+X:%5d\r-X:%5d\r+Y:%5d\r-Y:%5d\rAX:%s%5d\rAY:%s%5d\rMX:+%5d\rMY:+%5d\rPD:******\r" % (
        count, len(design.blocks) - 1, w, w, h, h, "-" if x < 0 else "+", abs(x), "-" if y > 0 else "+", abs(y), 0, 0)
    ).encode("ascii")
    return (head + b"\x1a").ljust(512) + bytes(body) + b"\x00\x00\xf3", []


# ---------------------------------------------------------------------------------------------------------- Melco EXP

def write_exp(design):
    out = bytearray()
    for command, dx, dy in split(steps(design), 127):
        move = bytes((dx & 255, -dy & 255))
        out += {STITCH: move, JUMP: b"\x80\x04" + move, TRIM: b"\x80\x80\x07\x00", COLOR: b"\x80\x01\x00\x00"}[command]
    return bytes(out), []


# --------------------------------------------------------------------------------------------------------- Janome JEF

JEF_HOOPS = [(1, 500, 500), (0, 1100, 1100), (3, 1100, 1260), (2, 1400, 2000), (4, 2000, 2000)]  # code, width, height


def write_jef(design):
    numbers = match(design.blocks, palettes.JANOME)
    body, points = bytearray(), 1
    for command, dx, dy in split(steps(design), 127):
        move = bytes((dx & 255, -dy & 255))
        if command == TRIM:  # like DST: three moves in a row
            body += b"\x80\x02\x00\x00" * 3
            points += 6
        else:
            body += {STITCH: b"", JUMP: b"\x80\x02", COLOR: b"\x80\x01"}[command] + move
            points += 1 if command == STITCH else 2
    left, top, right, bottom = design.bounds()
    w, h = round(right - left), round(bottom - top)
    hoop = next((code for code, hw, hh in JEF_HOOPS if w <= hw and h <= hh), 4)
    head = struct.pack("<II", 0x74 + 8 * len(numbers), 0x14) + dt.datetime.now().strftime("%Y%m%d%H%M%S").encode() + b"\0\0"
    head += struct.pack("<III", len(numbers), points, hoop) + struct.pack("<4i", *(w // 2, h // 2) * 2)
    for ex, ey in ((550, 550), (250, 250), (700, 1000), (700, 1000)):  # room left in each hoop
        ex, ey = ex - w // 2, ey - h // 2
        head += struct.pack("<4i", *((ex, ey) * 2 if min(ex, ey) >= 0 else (-1,) * 4))
    head += struct.pack("<%di" % len(numbers), *numbers) + struct.pack("<i", 13) * len(numbers)
    return head + bytes(body) + b"\x80\x10", matched_note(design.blocks, numbers, palettes.JANOME, "Janome")


# -------------------------------------------------------------------------------------------------------- Brother PES

def pec_value(v, flag):
    if not flag and -64 < v < 63:
        return bytes((v & 127,))
    return struct.pack(">H", 0x8000 | flag << 8 | v & 0xFFF)


def pec_icon(design, blocks):
    """The 48 x 38 dot picture a Brother machine shows on its screen."""
    dots = set()
    for i in range(4, 44):
        dots |= {(i, 1), (i, 36)}
    for i in range(4, 34):
        dots |= {(1, i), (46, i)}
    for a, b in ((3, 2), (2, 3)):
        dots |= {(a, b), (47 - a, b), (a, 37 - b), (47 - a, 37 - b)}
    left, top, right, bottom = design.bounds()
    scale = min(40 / max(right - left, 1), 30 / max(bottom - top, 1))
    for b in blocks:
        for x, y, command in b.commands:
            if command == STITCH:
                dots.add((int(24 + (x - (left + right) / 2) * scale), int(19 + (y - (top + bottom) / 2) * scale)))
    rows = bytearray(6 * 38)
    for x, y in dots:
        rows[y * 6 + x // 8] |= 1 << x % 8
    return bytes(rows)


def write_pes(design):
    blocks = design.blocks
    if len(blocks) > 250:
        raise CantWrite("PES holds at most 250 color changes and this design has %d" % len(blocks))
    numbers = match(blocks, palettes.BROTHER)
    left, top, right, bottom = design.bounds()
    w, h = round(right - left), round(bottom - top)
    ops = list(split(steps(design), 2047))

    # what Brother's software reads: every stretch of sewing or moving, measured from the bottom left corner
    segments, colors, x, y, n, last = [], [], w // 2, -(h - h // 2), 0, None
    for command, dx, dy in ops:
        if command == COLOR:
            n, last = n + 1, None
        if command not in (STITCH, JUMP):
            last = None
            continue
        if command != last:
            if not colors or colors[-1][1] != numbers[n]:
                colors.append((len(segments), numbers[n]))
            segments.append((command == JUMP, numbers[n], [(x, y)] if command == JUMP or last == JUMP else []))
            last = command
        x, y = x + dx, y + dy
        segments[-1][2].append((x, y))
    sew = b"\x03\x80".join(struct.pack("<HHH", kind, color, len(points)) + b"".join(s16(px) + s16(py) for px, py in points)
                           for kind, color, points in segments)
    sew += struct.pack("<H", len(colors)) + b"".join(struct.pack("<HH", *c) for c in colors)
    place = struct.pack("<6f", 1, 0, 0, 1, 350 + 650 - w / 2, 100 + h + 900 - h / 2)
    middle = (b"\x01\0\x01\0\x01\0" b"\xff\xff\0\0" b"\x07\0CEmbOne" + bytes(16) + place + struct.pack("<HHH", 1, 0, 0)
              + s16(w) + s16(h) + bytes(8) + struct.pack("<H", len(segments)) + b"\xff\xff\0\0" b"\x07\0CSewSeg" + sew + bytes(4))

    # what the machine reads
    body, odd, first, moving = bytearray(), True, True, False
    for command, dx, dy in ops:
        if command == COLOR:
            body += b"\xfe\xb0\x02" if odd else b"\xfe\xb0\x01"
            odd = not odd
        elif command == JUMP:
            flag = 0x10 if first or not moving else 0x20
            body += pec_value(dx, flag) + pec_value(dy, flag)
        elif command == STITCH:
            body += pec_value(dx, 0) + pec_value(dy, 0)
        moving = command in (TRIM, COLOR)  # a move after a trim carries the trim flag
        first = False
    body += b"\xff"
    pec = b"LA:%-16s\r" % ascii_name(design, 8) + b" " * 12 + b"\xff\0\x06\x26" + b" " * 12
    pec = (pec + bytes([len(numbers) - 1] + numbers)).ljust(512)
    pec += b"\0\0" + struct.pack("<I", len(body) + 20)[:3] + b"\x31\xff\xf0" + struct.pack("<HHHH", w, h, 0x1E0, 0x1B0)
    pec += bytes(body) + pec_icon(design, blocks) + b"".join(pec_icon(design, [b]) for b in blocks)
    return (b"#PES0001" + struct.pack("<I", 12 + len(middle)) + middle + pec,
            matched_note(blocks, numbers, palettes.BROTHER, "Brother"))


# --------------------------------------------------------------------------------------- Husqvarna Viking / Pfaff VP3

def write_vp3(design):
    def i32(*values):
        return struct.pack(">%di" % len(values), *values)

    def wide(s):
        s = s.encode("utf-16-be")
        return struct.pack(">H", len(s)) + s

    def words(s):
        s = s.encode("utf-8")[:255]
        return struct.pack(">H", len(s)) + s

    def section(mark, content):
        return bytes((0, mark, 0)) + i32(len(content)) + content

    maker = wide("Produced by     Software Ltd")
    left, top, right, bottom = design.bounds()
    w, h = round(right - left), round(bottom - top)
    runs = [[]]
    for op in steps(design):
        if op[0] == COLOR:
            runs.append([])
        else:
            runs[-1].append(op)
    out, x, y = b"", 0, 0
    for block, run in zip(design.blocks, runs):
        if run[0][0] == JUMP:  # each color says where it starts
            x, y = x + run[0][1], y + run[0][2]
            run = run[1:]
        sx, sy, jx, jy, body = x, y, 0, 0, bytearray(b"\x0a\xf6\x00")
        for command, dx, dy in split(run, 127):
            if command == TRIM:
                body += b"\x80\x03"
                continue
            x, y, jx, jy = x + dx, y + dy, jx + dx, jy + dy
            if command == JUMP:  # moves are part of the next stitch
                continue
            if max(abs(jx), abs(jy)) <= 127:
                body += struct.pack("bb", jx, jy)
            else:
                body += b"\x80\x01" + struct.pack(">hh", jx, jy) + b"\x80\x02"
            jx = jy = 0
        t = block.thread
        content = i32(sx * 100, -sy * 100) + b"\x01\0" + t.rgb.to_bytes(3, "big") + b"\0\0\0\x05\x28"
        content += words(t.code) + words(t.name or t.hex.lower()) + words(t.brand) + i32((x - sx) * 100, -(y - sy) * 100)
        out += section(5, content + section(1, bytes(body)) + b"\0")
    hw, hh = w * 50, h * 50
    inner = i32(0, 0) + b"\0\0\0" + i32(-hw, hw, -hh, hh, 2 * hw, 2 * hh) + wide("") + b"\x64\x64" + i32(4096, 0, 0, 4096)
    inner += b"xxPP\x01\0" + maker + struct.pack(">H", len(runs)) + out
    whole = wide("") + i32(hw, hh, -hw, -hh, design.stitch_count) + bytes((0, len(runs) & 255, 12, 0, 1)) + section(3, inner)
    return b"%vsm%\0" + maker + section(2, whole), []


# --------------------------------------------------------------------------------------------------------- Singer XXX

def write_xxx(design):
    if len(design.blocks) > 21:
        raise CantWrite("XXX holds at most 21 colors and this design has %d" % len(design.blocks))
    body, x, y, count = bytearray(), 0, 0, 0
    for command, dx, dy in split(steps(design), 123):
        move = bytes((dx & 255, -dy & 255))
        body += {STITCH: b"", JUMP: b"\x7f\x01", TRIM: b"\x7f\x03", COLOR: b"\x7f\x08"}[command] + move
        x, y, count = x + dx, y + dy, count + 1
    left, top, right, bottom = design.bounds()
    w, h = round(right - left), round(bottom - top)
    colors = struct.pack("<I", len(design.blocks))
    head = bytes(0x17) + struct.pack("<I", count) + bytes(12) + colors + b"\0\0" + s16(w) + s16(h) + s16(x) + s16(-y)
    head = (head + s16(w // 2) + s16(h // 2)).ljust(0xF2, b"\0") + b"\x20\0" + bytes(8)
    threads = b"".join(b"\0" + b.thread.rgb.to_bytes(3, "big") for b in design.blocks).ljust(84, b"\0")
    return head + struct.pack("<I", 0x100 + len(body)) + bytes(body) + b"\x7f\x7f\x02\x14\0\0" + threads + b"\xff\xff\xff\0\0\x01", []


WRITERS = {"pes": write_pes, "dst": write_dst, "jef": write_jef, "exp": write_exp, "vp3": write_vp3, "xxx": write_xxx}


def write(design, fmt):
    data, notes = WRITERS[fmt](design)
    if fmt in ("dst", "exp"):
        notes = ["%s files don't store colors: load the threads in the order of the color list" % fmt.upper()]
    return data, notes
