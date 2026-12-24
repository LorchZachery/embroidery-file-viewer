"""Readers for machine embroidery files. Standard library only.

load(data, filename) returns a design.Design or raises EmbError with a reason in plain words.
Format facts come from pyembroidery and embroidery-ksy (both MIT) and libembroidery (zlib); see NOTICE.md.
"""
import re
import struct
import zlib

import ole
import palettes
from design import COLOR, JUMP, STITCH, TRIM, Design
from palettes import Thread


class EmbError(Exception):
    """This file can't be read; the message says why."""


def s8(b):
    return b - 256 if b > 127 else b


def text(raw):
    raw = raw.split(b"\0")[0]
    try:
        return raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace").strip()


CUT_SHORT = "the file stops without its end mark, so it may be cut short; what could be read is shown"
BAD_CODE = "an unknown command stopped the reading partway; what came before it is shown"


class Cursor:
    """Reads numbers and strings in order; running past the end raises EmbError."""

    def __init__(self, data, pos=0, big=False):
        self.data, self.pos, self.end = data, pos, ">" if big else "<"

    def take(self, n):
        chunk = self.data[self.pos:self.pos + n]
        if n < 0 or len(chunk) < n:
            raise EmbError("it is cut short or damaged (its header points past the end of the file)")
        self.pos += n
        return chunk

    def num(self, code):
        size = struct.calcsize(code)
        return struct.unpack(self.end + code, self.take(size))[0]

    def string(self, code="B"):
        return self.take(self.num(code))


# --------------------------------------------------------------------------------------------- Brother PES and PEC

def pes_threads(c, version):
    """The header of version 4 and up: names, then (version 5 and up) the real thread colors."""
    c.take(4)
    names = [text(c.string()) for _ in range(5)]
    if version < 50:
        return names, []
    before, after = {60: (36, 24), 70: (36, 24), 80: (38, 26), 90: (30, 34), 100: (38, 34)}.get(version, (24, 24))
    if version >= 90:
        c.take(14)
        c.string()  # hoop name
    c.take(before)
    c.string()  # picture the design was made from
    c.take(after)
    if any(c.num("H") for _ in range(3)):  # custom fills, motifs or feather patterns: layout unknown
        return names, []
    threads = []
    for _ in range(c.num("H")):
        code = text(c.string())
        rgb = int.from_bytes(c.take(3), "big")
        c.take(5)
        name, brand = text(c.string()), text(c.string())
        c.string()
        # Brother's own software writes its color number as the name and "EMBROIDERY" as the brand
        threads.append(Thread(rgb, "" if name.isdigit() else name, code, "" if brand in ("EMBROIDERY", "PES") else brand))
    return names, threads


def read_pes(data):
    version = data[4:8].decode("latin-1")
    d = Design("pes", "Brother PES version %s" % (("%g" % (int(version) / 10)).lstrip("0") if version.isdigit() else version))
    if version == "0001":
        d.kind = "Brother PES version 1"
    pec = struct.unpack_from("<I", data, 8)[0] if len(data) >= 12 else 0
    threads = []
    if version.isdigit() and int(version) >= 40:
        try:
            names, threads = pes_threads(Cursor(data, 12), int(version))
            d.name = names[0]
            d.info = {k: v for k, v in zip(("category", "author", "keywords", "comments"), names[1:]) if v}
        except EmbError:
            threads = []
            d.notes.append("the design name and thread list in the header couldn't be read, so colors are Brother's "
                           "standard ones")
    if not 12 <= pec < len(data):
        raise EmbError("it is cut short or damaged (the part with the stitches is missing)")
    pec_block(d, data, pec, threads)
    return d


def read_pec(data):
    d = Design("pec", "Brother PEC")
    pec_block(d, data, 8, [])
    return d


def pec_block(d, data, start, chart):
    if len(data) < start + 528:
        raise EmbError("it is cut short or damaged (the part with the stitches is missing)")
    d.name = d.name or text(data[start + 3:start + 19])
    count = (data[start + 48] + 1) % 256
    numbers = data[start + 49:start + 49 + count]
    if len(chart) >= count:
        d.threads = chart
    else:  # Brother lists each thread once and lets the color numbers repeat
        seen, chart = {}, list(chart)
        for n in numbers:
            n %= len(palettes.BROTHER)
            if n not in seen:
                seen[n] = chart.pop(0) if chart else palettes.BROTHER[n]
            d.threads.append(seen[n] or palettes.stand_in(len(d.threads)))
    i, size = start + 528, len(data)
    while True:
        if i + 1 >= size:
            if not (i < size and data[i] == 0xFF):
                d.notes.append(CUT_SHORT)
            return
        a = data[i]
        if a == 0xFF:
            return
        if a == 0xFE and data[i + 1] == 0xB0:
            d.mark(COLOR)
            i += 3
            continue
        move, flags = [], 0
        for _ in "xy":
            if i >= size:
                d.notes.append(CUT_SHORT)
                return
            a = data[i]
            if a & 0x80:
                flags |= a
                v = (a << 8 | (data[i + 1] if i + 1 < size else 0)) & 0xFFF
                move.append(v - 0x1000 if v > 0x7FF else v)
                i += 2
            else:
                move.append(a - 0x80 if a > 63 else a)
                i += 1
        if flags & 0x20:
            d.mark(TRIM)
        d.move(move[0], move[1], JUMP if flags & 0x30 else STITCH)


# --------------------------------------------------------------------------------------------------- Tajima and kin

def dst_header(d, data):
    for line in data[:512].split(b"\x1a")[0].replace(b"\n", b"\r").split(b"\r"):
        key, _, value = line.partition(b":")
        key, value = key.strip().decode("latin-1"), text(value)
        if key == "LA":
            d.name = value
        elif key in ("AU", "CP") and value:
            d.info["author" if key == "AU" else "copyright"] = value
        elif key == "TC":  # thread colors, an extension some programs write
            parts = [p.strip() for p in value.split(",")] + ["", ""]
            try:
                d.threads.append(Thread(int(parts[0].lstrip("#"), 16), "" if parts[1] == "None" else parts[1],
                                        "" if parts[2] == "None" else parts[2]))
            except ValueError:
                pass


def tajima_records(d, data, start):
    sequins = in_sequin = 0
    for i in range(start, len(data) - 2, 3):
        a, b, c = data[i:i + 3]
        if not (a or b or c or d.commands):  # some programs start with blank records
            continue
        if c & 3 != 3:  # these two bits are set in every real record
            if not d.commands:
                raise EmbError("its stitch codes aren't valid, so no machine or program can sew it as it is")
            d.notes.append(BAD_CODE if len(data) - i > 3 else CUT_SHORT)
            break
        x = ((a & 1) - (a >> 1 & 1) + 9 * ((a >> 2 & 1) - (a >> 3 & 1)) + 3 * ((b & 1) - (b >> 1 & 1))
             + 27 * ((b >> 2 & 1) - (b >> 3 & 1)) + 81 * ((c >> 2 & 1) - (c >> 3 & 1)))
        y = ((a >> 7 & 1) - (a >> 6 & 1) + 9 * ((a >> 5 & 1) - (a >> 4 & 1)) + 3 * ((b >> 7 & 1) - (b >> 6 & 1))
             + 27 * ((b >> 5 & 1) - (b >> 4 & 1)) + 81 * ((c >> 5 & 1) - (c >> 4 & 1)))
        if c & 0xF3 == 0xF3:
            break
        if c & 0xC0 == 0xC0:
            d.move(x, -y, COLOR)
        elif c & 0xC0 == 0x40:
            in_sequin = not in_sequin
            d.move(x, -y, JUMP)
        elif c & 0x80:
            sequins += in_sequin
            d.move(x, -y, JUMP)
        else:
            d.move(x, -y, STITCH)
    else:
        d.notes.append(CUT_SHORT)
    if sequins:
        d.notes.append("it also places %d sequins, which aren't drawn" % sequins)
    trims_from_jumps(d)


def trims_from_jumps(d, at_least=3):
    """These formats have no trim command; machines cut the thread after three or more jumps in a row."""
    out, run = [], []
    for c in d.commands + [None]:
        if c and c[2] == JUMP:
            run.append(c)
            continue
        if len(run) >= at_least and out:
            out.append((out[-1][0], out[-1][1], TRIM))
        out += run
        run = []
        if c:
            out.append(c)
    d.commands = out


def read_dst(data):
    d = Design("dst", "Tajima DST")
    if data[:3] != b"LA:" and any(data[i + 2] & 3 != 3 for i in range(512, min(len(data) - 2, 2000), 3)):
        raise EmbError("it isn't an embroidery DST (AutoCAD sheet sets also end in .dst)")
    if len(data) <= 512:
        raise EmbError("it is cut short: it has a header but no stitches")
    dst_header(d, data)
    tajima_records(d, data, 512)
    return d


def read_tap(data):
    d = Design("tap", "Happy TAP")
    tajima_records(d, data, 0)
    return d


# ------------------------------------------------------------------------------ Barudan and Toyota (sign and magnitude)

def signed_records(d, data, start, commands):
    """Records of control, Y, X. commands turns the low control bits into STITCH, JUMP, TRIM, COLOR or None for end."""
    needle, sewn = None, False
    for i in range(start, len(data) - 2, 3):
        ctrl, y, x = data[i:i + 3]
        x, y = -x if ctrl & 0x20 else x, y if ctrl & 0x40 else -y
        what = commands(ctrl)
        if what is None:
            return
        if what == "?":
            if not d.commands:
                raise EmbError("there are no embroidery stitches in it")
            d.notes.append(BAD_CODE)
            return
        if isinstance(what, tuple):  # ("needle", n)
            if what[1] != needle and sewn:
                d.mark(COLOR)
                sewn = False
            needle, what = what[1], JUMP
        if what in (TRIM, COLOR):
            d.mark(what)
            what = JUMP
        sewn = sewn or what == STITCH
        if x or y or what == STITCH:
            d.move(x, y, what)
    d.notes.append(CUT_SHORT)


def read_barudan(data, fmt):
    d = Design(fmt, "Barudan " + fmt.upper())
    if fmt == "dsb":
        dst_header(d, data)

    def barudan(ctrl):
        low = ctrl & 0x1F
        if low < 6:  # 2 to 5 are the same moves at fast or slow speed
            return low & 1
        if low < 8:
            return TRIM
        if low == 8:  # stop
            return JUMP
        return ("needle", low - 8) if low <= 0x17 else None if low == 0x18 else "?"

    signed_records(d, data, 512 if fmt == "dsb" else 256, barudan)
    return d


def read_10o(data):
    d = Design("10o", "Toyota 10O")

    def toyota(ctrl):
        low = ctrl & 0x1F
        if low in (0, 0x10):
            return JUMP if low else STITCH
        return {0x8A: JUMP, 0x85: COLOR, 0x82: COLOR, 0x81: TRIM, 0x87: None}.get(ctrl, "?")
    signed_records(d, data, 0, toyota)
    return d


# -------------------------------------------------------------------------------- Melco, Janome, Elna: 0x80 escapes

def escaped_moves(d, data, i, handle):
    """Two-byte moves; 0x80 starts a command. handle(code, dx, dy) returns True to stop, None when it's unknown."""
    size = len(data) - 1
    while i < size:
        a, b = data[i], data[i + 1]
        i += 2
        if a != 0x80:
            d.move(s8(a), -s8(b), STITCH)
            continue
        if b == 0x10 and d.fmt == "jef":  # nothing follows the end mark
            return True
        x, y = (s8(data[i]), -s8(data[i + 1])) if i < size else (0, 0)
        i += 2
        stop = handle(b, x, y)
        if stop:
            return True
        if stop is None:
            if i < size:  # an odd code as the very last thing is just an end mark
                d.notes.append(BAD_CODE)
            return True
    return False


def read_exp(data):
    d = Design("exp", "Melco EXP")

    def handle(code, x, y):
        if code == 0x80:
            d.mark(TRIM)
        elif code == 0x04:
            d.move(x, y, JUMP)
        elif code == 0x01:
            d.mark(COLOR)
            if x or y:
                d.move(x, y, JUMP)
        elif code == 0x02:
            d.move(x, y, STITCH)
        else:
            return None
        return False
    escaped_moves(d, data, 0, handle)
    return d


def read_jef(data):
    d = Design("jef", "Janome JEF")
    c = Cursor(data)
    start = c.num("I")
    c.take(20)
    count = c.num("I")
    c.take(88)
    if not 116 <= start < len(data) or count > 500 or 116 + 4 * count > start:
        raise EmbError("it isn't a Janome JEF file, or its header is damaged")
    numbers = [abs(c.num("i")) % len(palettes.JANOME) for _ in range(count)]
    # after the first color, 0 means "stop, same thread": it isn't a color of its own
    d.threads = [palettes.JANOME[n] or palettes.stand_in(i) for i, n in enumerate(numbers) if n or not i]
    stops = [n == 0 for n in numbers]
    seen = [0]

    def handle(code, x, y):
        if code == 0x02:
            d.move(x, y, JUMP)
        elif code == 0x01:
            seen[0] += 1
            if not (seen[0] < len(stops) and stops[seen[0]]):
                d.mark(COLOR)
        else:
            return None
        return False
    if not escaped_moves(d, data, start, handle):
        d.notes.append(CUT_SHORT)
    trims_from_jumps(d)
    return d


def read_sew(data):
    d = Design("sew", "Janome SEW")
    count = data[0] | data[1] << 8 if len(data) > 1 else 0
    if len(data) <= 0x1D78 or not 0 < count < 200:
        raise EmbError("it isn't a Janome SEW file, or it is cut short")
    for i in range(count):
        t = palettes.SEW[(data[2 + 2 * i] | data[3 + 2 * i] << 8) % len(palettes.SEW)]
        d.threads.append(t)

    def handle(code, x, y):
        if code & 1:
            d.mark(COLOR)
        elif code in (0x02, 0x04):
            d.move(x, y, JUMP)
        elif code == 0x10:
            d.move(x, y, STITCH)
        else:
            return True  # the end mark differs between programs
        return False
    escaped_moves(d, data, 0x1D78, handle)
    return d


def read_emd(data):
    d = Design("emd", "Elna EMD")
    i, size = 0x30, len(data) - 1
    while i < size:
        a, b = data[i], data[i + 1]
        i += 2
        if a != 0x80:
            d.move(s8(a), -s8(b), STITCH)
        elif b == 0x80 and i < size:
            d.move(s8(data[i]), -s8(data[i + 1]), JUMP)
            i += 2
        elif b == 0x2A:
            d.mark(COLOR)
        elif b in (0xAD, 0x90):
            d.mark(TRIM)
        elif b == 0xFD:
            return d
        elif b != 0x7D:
            d.notes.append(BAD_CODE)
            return d
    d.notes.append(CUT_SHORT)
    return d


# ----------------------------------------------------------------------------------------- Husqvarna Viking and Pfaff

VP3_LONG = 127  # a "long move" further than this is travel between parts of the design, not a stitch


def read_vp3(data):
    d = Design("vp3", "Husqvarna Viking / Pfaff VP3")
    c = Cursor(data, 6, big=True)
    c.string("H")  # program that made it
    c.take(7)
    comment = c.string("H").decode("utf-16-be", "replace").strip("\0 ")
    if comment:
        d.info["comments"] = comment
    c.take(32)
    cx, cy = c.num("i") / 100, -c.num("i") / 100
    c.take(27)
    c.string("H")
    c.take(24)
    c.string("H")
    for n in range(c.num("H")):
        if n:
            d.mark(COLOR)
        c.take(3)
        length = c.num("I")
        end = c.pos + length
        if end > len(data):
            d.notes.append(CUT_SHORT)
            end = len(data)
        d.x, d.y = c.num("i") / 100 + cx, -c.num("i") / 100 + cy
        d.mark(JUMP)
        colors, _ = c.take(2)
        rgb = 0
        for k in range(colors):
            part = int.from_bytes(c.take(6)[:3], "big")
            rgb = part if k == 0 else rgb
        c.take(2)
        code, name, brand = (text(c.string("H")) for _ in range(3))
        d.threads.append(Thread(rgb, "" if name.startswith("#") else name, code, brand))
        c.take(18)
        i = c.pos
        while i + 1 < end:
            a, b = data[i], data[i + 1]
            i += 2
            if a != 0x80:
                d.move(s8(a), s8(b), STITCH)
            elif b == 1 and i + 4 <= end:
                x, y = struct.unpack_from(">hh", data, i)
                i += 6
                if max(abs(x), abs(y)) > VP3_LONG:
                    d.move(x, y, JUMP)
                    d.mark(STITCH)
                else:
                    d.move(x, y, STITCH)
            elif b == 3:
                d.mark(TRIM)
        c.pos = end
        if end == len(data):
            break
    return d


class _Bits:
    def __init__(self, data):
        self.data, self.size = data, len(data) * 8
        self.pos = 0

    def peek(self, n):
        i = self.pos >> 3
        chunk = int.from_bytes(self.data[i:i + 4].ljust(4, b"\0"), "big")
        return chunk >> (32 - n - (self.pos & 7)) & ((1 << n) - 1)

    def take(self, n):
        v = self.peek(n)
        self.pos += n
        return v

    def length(self):
        n = self.take(3)
        if n == 7:
            while n < 16 and self.take(1):
                n += 1
        return n


class _Huffman:
    def __init__(self, lengths, only=0):
        self.only, self.width = only, max(lengths, default=0)
        self.table = []
        for n in range(1, self.width + 1):
            for symbol, length in enumerate(lengths):
                if length == n:
                    self.table += [(symbol, n)] * (1 << self.width - n)

    def next(self, bits):
        if not self.table:
            return self.only
        v = bits.peek(self.width)
        if v >= len(self.table):
            raise EmbError("its compressed stitches are damaged")
        symbol, n = self.table[v]
        bits.pos += n
        return symbol


def expand(data, size):
    """Unpack one HUS or VIP stitch block (LZ77 with Huffman codes) to size bytes."""
    bits, out, left = _Bits(data), bytearray(), 0
    chars = dist = None
    while len(out) < size and bits.pos < bits.size:
        if left <= 0:
            left = bits.take(16)
            n = bits.take(5)
            lengths, i = [0] * (n + 4), 0
            if n:
                while i < n:
                    if i == 3:
                        i += bits.take(2)
                    if i < n:
                        lengths[i] = bits.length()
                    i += 1
                pre = _Huffman(lengths)
            else:
                pre = _Huffman([], bits.take(5))
            n = bits.take(9)
            if n:
                lengths, i = [0] * n, 0
                while i < n:
                    c = pre.next(bits)
                    if c == 0:
                        i += 1
                    elif c == 1:
                        i += 3 + bits.take(4)
                    elif c == 2:
                        i += 20 + bits.take(9)
                    else:
                        lengths[i] = c - 2
                        i += 1
                chars = _Huffman(lengths)
            else:
                chars = _Huffman([], bits.take(9))
            n = bits.take(5)
            dist = _Huffman([bits.length() for _ in range(n)]) if n else _Huffman([], bits.take(5))
        left -= 1
        c = chars.next(bits)
        if c < 256:
            out.append(c)
        elif c == 510:
            break
        else:
            n = dist.next(bits)
            back = (1 << n - 1) + bits.take(n - 1) + 1 if n > 1 else n + 1
            if back > len(out):
                raise EmbError("its compressed stitches are damaged")
            for _ in range(c - 253):
                out.append(out[-back])
    return out


# The fixed key VIP files hide their colors with (from libembroidery, zlib license).
VIP_KEY = bytes.fromhex(
    "2e82e46f38a9dcc67bb628acfdaa8a4e762ef0e4251b8a684e92b9b495f03eeff74024183931bbe153a81fb13a07fbcbe6008150"
    "0e40e12c73500d91d60a5dd68bb862ae4700535ab780aa28f75d705e2c0b98e3a0986047899b82fb40c9b4000e686a1e0985c053"
    "81d19889afe8854fe3698903a12e8fcfed919f581ed6843c0927bdf4c390c0511b2b63bcb93d404d626fe08cf55d08fd3d5036d7"
    "c9c943e42dcb95b6f40deac2fd663f5ebd69062a0319472bdf38ea4f804995b2d6f99a75f4d89b1db0a469dba921796fd8de33fe"
    "9f04e59a6b9b7383627cb96676f25bc95efc74aa6cf1cd93cee98053033b974b3976c2c156cb70fd3b3e5257815d568d5190d476"
    "d7d516026df24de10e964fa13aa0605964041ae467b6ed3f7420551ffb23929153c865ab9d51d673de01b180b7c0d6801c2e3c83"
    "63eebc3325e20e7a67de3f7114499c92930d269a0edaed6fa4890c1bf0a1dfe19e3c0478e4ab6dff9cafcac788179ce5b7336ddc"
    "ed8f6c181d7106b1c5e2cf137781c5b70a140a6b4026a088d1626ab35012b99bb5839b37")


def read_hus(data, vip=False):
    d = Design("vip" if vip else "hus", "Husqvarna Viking / Pfaff VIP" if vip else "Husqvarna Viking HUS")
    if len(data) < 46:
        raise EmbError("it is cut short")
    count, colors = struct.unpack_from("<II", data, 4)
    a, x, y = struct.unpack_from("<III", data, 20)
    if not 42 <= a <= x <= y <= len(data) or colors > 1000 or count > 5000000:
        raise EmbError("it is cut short or damaged (its header points past the end of the file)")
    if vip:
        last = 0
        raw = data[46:46 + 4 * min(colors, 100)]
        plain = bytearray()
        for stored, key in zip(raw, VIP_KEY):
            plain.append(stored ^ key ^ last)
            last = stored
        d.threads = [Thread(int.from_bytes(plain[i:i + 3], "big")) for i in range(0, len(plain) - 3, 4)]
    else:
        for i in range(colors):
            n = struct.unpack_from("<H", data, 42 + 2 * i)[0]
            d.threads.append(palettes.VIKING[n] if n < len(palettes.VIKING) else palettes.stand_in(i))
    codes, xs, ys = expand(data[a:x], count), expand(data[x:y], count), expand(data[y:], count)
    if min(len(codes), len(xs), len(ys)) < count:
        d.notes.append(CUT_SHORT)
    for code, dx, dy in zip(codes, xs, ys):
        dx, dy = s8(dx), -s8(dy)
        if code == 0x80:
            d.move(dx, dy, STITCH)
        elif code == 0x81:
            d.move(dx, dy, JUMP)
        elif code == 0x84:
            d.move(dx, dy, COLOR)
        elif code == 0x88:
            if dx or dy:
                d.move(dx, dy, JUMP)
            d.mark(TRIM)
        elif code == 0x90:
            if vip and (dx or dy):  # Wilcom puts the last stitch of a VIP in the end mark
                d.move(dx, dy, STITCH)
            break
        else:
            d.notes.append(BAD_CODE)
            break
    return d


def read_shv(data):
    d = Design("shv", "Husqvarna Viking SHV")
    c = Cursor(data, 0x56, big=True)
    d.name = text(c.string())
    w, h = c.take(2)
    c.take(4 + (h + 1) // 2 * w)
    colors = c.num("B")
    c.take(18)
    counts = []
    for _ in range(colors):
        counts.append(c.num("I"))
        d.threads.append(palettes.SHV[c.num("B") % len(palettes.SHV)])
        c.take(9)
    i, size, used, block, jumping = c.pos - 2, len(data) - 1, 0, 0, False
    while i < size:
        a, b = data[i], data[i + 1]
        i += 2
        if block < len(counts) - 1 and used >= counts[block]:
            d.mark(COLOR)
            block, used = block + 1, 0
        used += 1
        if a == 0x80 and b == 3:
            continue
        if a == 0x80 and b == 2:
            jumping = False
        elif a == 0x80 and b == 1 and i + 4 <= len(data):
            x, y = struct.unpack_from(">hh", data, i)
            i += 4
            used += 2
            jumping = True
            d.move(x, y, JUMP)
        else:
            d.move(s8(a), s8(b), JUMP if jumping else STITCH)
    return d


def read_pcs(data):
    d = Design("pcs", "Pfaff PCS")
    c = Cursor(data, 2)
    colors = c.num("H")
    if colors > 200:
        raise EmbError("it isn't a Pfaff PCS file")
    d.threads = [Thread(int.from_bytes(c.take(4)[:3], "big")) for _ in range(colors)]
    expected, records = c.num("H"), 0  # programs disagree on what this number counts, so read to the end
    for i in range(c.pos, len(data) - 8, 9):
        x, y, code = struct.unpack_from("<iiB", data, i)
        if code > 7 or not (x or y or code) and records > expected - 2:  # all zeros is an end mark, not a stitch
            break
        records += 1
        if code & 1:
            if d.commands:  # the first color change comes before the first stitch
                d.mark(COLOR)
            continue
        d.x, d.y = x / 256 * 5 / 3, -y / 256 * 5 / 3
        d.mark(JUMP if code & 4 else STITCH)
    if records < expected:
        d.notes.append(CUT_SHORT)
    return d


# -------------------------------------------------------------------------------------------------------------- Singer

def read_xxx(data):
    d = Design("xxx", "Singer XXX")
    if len(data) < 0x104:
        raise EmbError("it is cut short: it has a header but no stitches")
    colors = struct.unpack_from("<H", data, 0x27)[0]
    i, size, changes = 0x100, len(data), 0
    while True:
        if i + 4 > size:
            d.notes.append(CUT_SHORT)
            return d
        a, b = data[i], data[i + 1]
        if a in (0x7D, 0x7E):
            if i + 5 > size:
                d.notes.append(CUT_SHORT)
                return d
            x, y = struct.unpack_from("<hh", data, i + 1)
            d.move(x, -y, STITCH if a == 0x7D else JUMP)
            i += 5
        elif a != 0x7F:
            d.move(s8(a), -s8(b), STITCH)
            i += 2
        else:
            x, y = s8(data[i + 2]), -s8(data[i + 3])
            i += 4
            if b == 1:
                d.move(x, y, JUMP)
            elif b == 3:
                d.mark(TRIM)
                if x or y:
                    d.move(x, y, JUMP)
            elif 8 <= b <= 0x2F and b != 0x18:
                changes += 1
                d.mark(COLOR)
            elif b in (0x7F, 0x18):
                break
            else:
                d.notes.append(BAD_CODE)
                return d
    slots = [int.from_bytes(data[i + 2 + 4 * k:i + 6 + 4 * k], "big") for k in range(min(max(colors, changes + 1), 22))]
    if any(slots):  # some programs leave the color list empty
        d.threads = [Thread(v) for v in slots]
    return d


# ------------------------------------------------------------------------------------- Wilcom EMB: picture and facts only

def read_emb(data):
    """EMB is Wilcom's private format. Its stitches can't be read, but it holds a picture and a list of facts."""
    d = Design("emb", "Wilcom EMB (design source file)")
    try:
        box = ole.Ole(data)
        icon = box.read("TRUEVIEW_ICON")
        info = box.read("\x05WilcomDesignInformationDDD")
    except (ole.OleError, struct.error, IndexError) as e:
        raise EmbError(str(e) if isinstance(e, ole.OleError) else "it is damaged")
    if icon is None and info is None:
        raise EmbError("it isn't an embroidery file (or a very old EMB)")
    try:
        picture = zlib.decompress(icon[4:]) if icon else b""
    except zlib.error:
        picture = b""
    d.preview = picture if picture[:2] == b"\xff\xd8" else None
    if info:
        try:
            d.saved = emb_facts(info)
        except (struct.error, IndexError, ValueError):
            pass
    d.notes.append("EMB is Wilcom's own format: only its small preview picture and saved facts can be read, not the "
                   "stitches. To sew it, ask whoever made it for a DST, PES or JEF, or export one from Wilcom's "
                   "TrueSizer app, which opens EMB")
    return d


def emb_facts(raw):
    base = struct.unpack_from("<I", raw, 44)[0]
    count = struct.unpack_from("<I", raw, base + 4)[0]
    out = {}
    for k in range(min(count, 200)):
        number, off = struct.unpack_from("<II", raw, base + 8 + 8 * k)
        kind = struct.unpack_from("<I", raw, base + off)[0]
        if kind == 3:
            out[number] = struct.unpack_from("<i", raw, base + off + 4)[0]
        elif kind == 5:
            out[number] = struct.unpack_from("<d", raw, base + off + 4)[0]
    return out


# --------------------------------------------------------------------------------------------------- color side files

def side_colors(data, ext):
    """Threads from the .inf, .edr, .rgb or .col file that some programs save next to a DST or EXP."""
    out = []
    if ext == "col":
        for line in text(data).splitlines()[1:]:
            parts = line.replace(";", ",").split(",")
            if len(parts) >= 4 and all(p.strip().isdigit() and int(p) < 256 for p in parts[1:4]):
                r, g, b = (int(p) for p in parts[1:4])
                out.append(Thread(r << 16 | g << 8 | b, code=parts[0].strip()))
    elif ext == "inf":
        c = Cursor(data, 12, big=True)
        try:
            for _ in range(min(c.num("I"), 1000)):
                rec = c.take(c.num("H") - 2)
                words = [text(w) for w in rec[7:].split(b"\0")] + ["", ""]
                out.append(Thread(int.from_bytes(rec[2:5], "big"), words[1], brand="" if words[0] == "Default" else words[0]))
        except EmbError:
            pass
    else:
        out = [Thread(int.from_bytes(data[i:i + 3], "big")) for i in range(0, len(data) - 3, 4)]
    return out


# ------------------------------------------------------------------------------------------------------------ the door

READERS = {"pes": read_pes, "pec": read_pec, "dst": read_dst, "exp": read_exp, "jef": read_jef, "jef+": read_jef,
           "vp3": read_vp3, "hus": read_hus, "vip": lambda b: read_hus(b, True), "xxx": read_xxx, "sew": read_sew,
           "shv": read_shv, "pcs": read_pcs, "tap": read_tap, "dsb": lambda b: read_barudan(b, "dsb"),
           "u01": lambda b: read_barudan(b, "u01"), "emd": read_emd, "10o": read_10o, "emb": read_emb}
NO_COLORS = ("dst", "exp", "tap", "dsb", "u01", "emd", "10o")
UNSUPPORTED = {"art": "Bernina ART", "be": "Embrilliance BE", "vp4": "Husqvarna Viking / Pfaff VP4", "ksm": "Pfaff KSM",
               "csd": "Singer / POEM CSD", "phc": "Brother PHC", "phb": "Brother PHB", "pcd": "Pfaff PCD",
               "pcq": "Pfaff PCQ", "pcm": "Pfaff PCM", "dsz": "ZSK DSZ", "zsk": "ZSK", "ofm": "Melco OFM",
               "pxf": "Pulse PXF", "gnc": "Great Notions GNC", "can": "Janome CAN", "jpx": "Janome JPX", "dat": "DAT",
               "sst": "Sunstar SST"}


def sniff(data):
    """The format the first bytes prove, or None."""
    if data[:4] == b"#PES":
        return "pes"
    if data[:4] == b"#PEC":
        return "pec"
    if data[:6] == b"%vsm%\0":
        return "vp3"
    if data[:4] in (b"\x5b\xaf\xc8\x00", b"\x5d\xfc\xc8\x00"):
        return "hus"
    if data[:4] == b"\x5d\xfc\x90\x01":
        return "vip"
    if data[:3] == b"LA:":
        return "dst"
    if data[:8] == ole.OLE_MAGIC:
        return "emb"
    return None


def looks_like_text(data):
    head = data[:600]
    return len(head) > 20 and all(b in (9, 10, 13) or 32 <= b < 127 for b in head)


def load(data, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if not data:
        raise EmbError("it is empty (0 bytes)")
    if data[:4] == b"PK\3\4":
        raise EmbError("it is really a zip file; rename it to .zip and pass it again")
    # one byte isn't enough: "<" is also a 6 mm stitch in an EXP
    web = re.match(rb'<[!?a-zA-Z]|\{\s*["}]', data)
    if web or data[:5] == b"%PDF-" or data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n":
        raise EmbError("it isn't an embroidery file inside (it looks like a %s)" % (
            "web page or text file" if web else "picture or PDF"))
    fmt = sniff(data)
    if fmt is None or fmt == "dst" and ext == "dsb":
        fmt = ext
    if fmt not in READERS:
        raise EmbError("%s files can't be read; ask for the design as DST, PES, JEF, EXP or VP3" % UNSUPPORTED[ext]
                       if ext in UNSUPPORTED else "it isn't an embroidery format this tool knows")
    if fmt in ("vp3", "hus", "vip", "pes", "pec") and sniff(data) is None:
        raise EmbError("it isn't a real .%s file, or its beginning is damaged" % ext)
    if fmt in ("exp", "tap", "10o", "emd", "dsb", "u01", "xxx", "jef", "sew", "pcs", "shv") and looks_like_text(data) \
            and data[:3] != b"LA:":
        raise EmbError("it holds plain text, not stitches")
    d = READERS[fmt](data)
    if ext and ext != fmt and ext != fmt + "+":
        d.notes.insert(0, "the name ends in .%s but it is really a %s file; rename it before giving it to a machine"
                       % (ext, fmt.upper()))
    if fmt == "emb":
        return d
    if d.name.lower() == "untitled":
        d.name = ""
    d.finish()
    if not d.stitch_count:
        raise EmbError("there are no stitches in it")
    w, h = d.size_mm()
    if max(w, h) > 3000:
        raise EmbError("its stitches make no sense (%.0f x %.0f mm), so it is damaged or not a .%s embroidery file"
                       % (w, h, ext))
    return d
