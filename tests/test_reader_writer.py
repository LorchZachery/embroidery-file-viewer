"""Readers and writers, checked on real files from several digitizing programs and on damaged ones."""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "embroidery-file-viewer", "scripts"))
import design as dz  # noqa: E402
import embread  # noqa: E402
import embwrite  # noqa: E402
import palettes  # noqa: E402
import picture  # noqa: E402
import sheetpdf  # noqa: E402

FIX = os.path.join(HERE, "fixtures")


def raw(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def load(name):
    return embread.load(raw(name), name)


def points(d):
    """Needle points per color, measured from the design's center."""
    l, t, r, b = d.bounds()
    return [[(c[0] - (l + r) / 2, c[1] - (t + b) / 2) for c in block.commands if c[2] == dz.STITCH] for block in d.blocks]


def missing(want, got, tol):
    """How many wanted points have no counterpart within tol (0.1 mm)."""
    grid = {}
    for x, y in got:
        grid.setdefault((x // 10, y // 10), []).append((x, y))
    near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return sum(not any(abs(x - u) <= tol and abs(y - v) <= tol for i, j in near for u, v in grid.get((x // 10 + i, y // 10 + j), ()))
               for x, y in want)


class Reading(unittest.TestCase):
    def test_the_same_star_in_every_format(self):
        want = points(load("Star.DST"))
        for name in ("Star.pes", "Star.JEF", "Star.EXP", "Star.HUS", "Star.VIP", "Star.XXX", "Star.PCS", "Star.SEW", "Star.TAP"):
            d = load(name)
            self.assertEqual(len(d.blocks), 2, name)
            self.assertAlmostEqual(d.size_mm()[0], 59.2, delta=0.5, msg=name)
            self.assertAlmostEqual(d.size_mm()[1], 62.4, delta=0.5, msg=name)
            for a, b in zip(want, points(d)):
                self.assertLessEqual(missing(a, b, 4), len(a) * 0.02, name)
            self.assertEqual([n for n in d.notes if "cut short" in n or "unknown command" in n], [], name)

    def test_the_same_scene_from_other_programs(self):
        rows = [r.replace('"', "").split(",") for r in raw("scene.csv").decode().splitlines() if r.startswith('"*"')]
        want = [(float(r[3]), float(r[4])) for r in rows if r[2] == "STITCH"]
        mx, my = (min(p[0] for p in want) + max(p[0] for p in want)) / 2, (min(p[1] for p in want) + max(p[1] for p in want)) / 2
        want = [(x - mx, y - my) for x, y in want]
        for name in ("scene-me.vp3", "scene-wilcom.VP3", "scene-me.U01", "scene-me.dsb", "scene-me.10O", "scene-wilcom.EMD",
                     "scene-ew.pec", "scene-me.shv", "scene-me.jef+"):
            d = load(name)
            self.assertEqual(missing(want, sum(points(d), []), 5), 0, name)
        self.assertEqual(len(load("scene-wilcom.VP3").blocks), 3)

    def test_colors(self):
        self.assertEqual([b.thread.hex for b in load("Star.pes").blocks], ["#ED171F", "#F0F0F0"])
        self.assertEqual([b.thread.name for b in load("Star.JEF").blocks], ["Burnt Orange", "Ivory White"])
        self.assertFalse(load("Star.DST").colors_known)
        self.assertEqual([t.hex for t in embread.side_colors(raw("shamrockin.rgb"), "rgb")][:1], ["#00FF00"])
        inf = embread.side_colors(raw("random1-me.inf"), "inf")
        self.assertEqual((len(inf), inf[0].hex), (10, "#A6A695"))

    def test_odd_last_code_is_an_end_mark(self):
        d = embread.load(b"\x05\x05\x05\x05\x80\x81", "a.exp")
        self.assertEqual((d.stats()["stitches"], [n for n in d.notes if "unknown" in n]), (2, []))

    def test_odd_records(self):
        self.assertEqual(len(load("random1-wilcom.TAP").blocks), 10)  # starts with blank records
        self.assertEqual(load("random1-wilcom.VIP").stitch_count, 40)  # last stitch sits in the end mark
        self.assertEqual(len(load("spiralbox-premier.xxx").blocks), 16)  # more than 15 thread changes
        self.assertGreater(load("Embroidermodder.PES").stitch_count, 3000)

    def test_emb_gives_picture_and_facts_only(self):
        d = load("Star.EMB")
        self.assertEqual(d.preview[:3], b"\xff\xd8\xff")
        self.assertEqual((d.saved[3], d.saved[6]), (2, 2552))
        self.assertIn("Wilcom", d.notes[0])

    def test_wrong_and_damaged_files_say_why(self):
        for data, name, words in ((b"", "a.pes", "empty"), (b"<html>", "a.dst", "web page"), (b"PK\3\4abc", "a.pes", "zip"),
                                  (b"\xff\xd8\xff\xe0", "a.jef", "picture"), (raw("Star.pes")[:300], "a.pes", "cut short"),
                                  (b"hello " * 200, "a.exp", "plain text"), (b"\1\2\3\4" * 400, "a.dst", "AutoCAD"),
                                  (b"\0" * 900, "a.art", "Bernina ART")):
            with self.assertRaises(embread.EmbError, msg=name) as e:
                embread.load(data, name)
            self.assertIn(words, str(e.exception))
        d = embread.load(raw("Star.DST")[:3000], "a.dst")
        self.assertTrue(any("cut short" in n for n in d.notes))
        self.assertTrue(any("really a DST" in n for n in embread.load(raw("Star.DST"), "star.pes").notes))

    def test_first_stitch_that_looks_like_text_is_read(self):
        for first in (b"<\x05", b"{\x05", b"PK"):
            self.assertEqual(embread.load(first + b"\x05\x05" * 9, "a.exp").stitch_count, 10)

    def test_random_damage_never_crashes_with_a_traceback(self):
        import random
        import embkit
        rnd = random.Random(7)
        for name in sorted(os.listdir(FIX)):
            if embkit.extension(name) not in embread.READERS:
                continue
            for _ in range(6):
                data = bytearray(raw(name))
                for _ in range(12):
                    data[rnd.randrange(len(data))] = rnd.randrange(256)
                src = embkit.Source(name, name)
                src.read = lambda data=data: bytes(data[:rnd.randrange(1, len(data) + 1)])
                d, err = embkit.load(src)
                self.assertTrue(d or err)


class Writing(unittest.TestCase):
    def test_round_trip_keeps_every_needle_point(self):
        for name in ("Star.pes", "scene-wilcom.VP3", "Embroidermodder.PES", "spiralbox-premier.xxx"):
            d = load(name)
            want = points(d)
            for fmt in embwrite.WRITERS:
                data, _ = embwrite.write(d, fmt)
                back = embread.load(data, "x." + fmt)
                self.assertEqual(back.notes, [], (name, fmt))
                self.assertEqual(len(back.blocks), len(d.blocks), (name, fmt))
                for a, b in zip(want, points(back)):
                    self.assertEqual(missing(a, b, 1.6), 0, (name, fmt))
                if fmt in ("vp3", "xxx"):
                    self.assertEqual([b.thread.hex for b in back.blocks], [b.thread.hex for b in d.blocks])

    def test_moves_stay_inside_what_machines_accept(self):
        d = load("scene-ew.pec")
        for fmt, limit in (("dst", 121), ("jef", 127), ("exp", 127)):
            back = embread.load(embwrite.write(d, fmt)[0], "x." + fmt)
            pts = [(0, 0)] + [c[:2] for b in back.blocks for c in b.commands]
            self.assertLessEqual(max(max(abs(c - a), abs(e - b)) for (a, b), (c, e) in zip(pts, pts[1:])), limit)

    def test_dst_header_and_records(self):
        data, _ = embwrite.write(load("Star.pes"), "dst")
        self.assertEqual(data[:20], b"LA:Star            \r")
        self.assertEqual(int(data[23:30]), (len(data) - 512) // 3 - 1)
        self.assertEqual((len(data) - 512) % 3, 0)
        for dx in range(-121, 122):
            d = embread.Design("dst", "")
            embread.tajima_records(d, embwrite.dst_record(dx, -dx, 3) + b"\0\0\xf3", 0)
            self.assertEqual(d.commands[0][:2], (dx, -dx))

    def test_pes_points_at_its_stitches(self):
        data, notes = embwrite.write(load("Star.DST"), "pes")
        self.assertEqual(data[struct.unpack_from("<I", data, 8)[0]:][:3], b"LA:")
        self.assertIn("Brother", notes[0])

    def test_limits(self):
        d = load("spiralbox-premier.xxx")
        d.blocks = d.blocks * 2
        with self.assertRaises(embwrite.CantWrite):
            embwrite.write(d, "xxx")


class Numbers(unittest.TestCase):
    def test_hoops(self):
        self.assertEqual(dz.parse_hoop("4x4"), (100, 100))
        self.assertEqual(dz.parse_hoop("7x5"), (180, 130))
        self.assertEqual(dz.parse_hoop("130x180mm"), (130, 180))
        self.assertEqual(dz.fit((170, 120), (130, 180)), "rotate")
        self.assertEqual(dz.fit((101, 90), (100, 100)), "too big")
        self.assertEqual(dz.smallest_hoop((101, 90))[0], "110 x 126 mm (Janome A)")
        for bad in ("big", "4x", "0x4", "nanxnan"):
            with self.assertRaises(ValueError):
                dz.parse_hoop(bad)

    def test_exactly_100_mm_fits_a_100_mm_hoop(self):
        d = dz.Design("vp3", "")
        d.x = 0.17  # VP3 positions have decimals, so adding up the steps ends a hair over 100 mm
        for step in [0] + [100] * 10:
            d.move(step, 0, dz.STITCH)
        self.assertEqual(dz.fit(d.finish().size_mm(), (100, 100)), "fits")

    def test_a_trim_after_a_move_is_counted(self):
        d = dz.Design("hus", "")
        for command in (dz.STITCH, dz.STITCH, dz.JUMP, dz.TRIM, dz.TRIM, dz.STITCH):
            d.move(20, 0, command)
        self.assertEqual(d.finish().stats()["trims"], 1)

    def test_transform(self):
        d = load("Star.pes")
        w, h = d.size_mm()
        x, y = d.blocks[0].commands[50][:2]
        d.transform(1.1, 90)
        self.assertAlmostEqual(d.size_mm()[0], h * 1.1, places=3)
        self.assertAlmostEqual(d.blocks[0].commands[50][0], -y * 1.1)  # the top turns to the right
        self.assertAlmostEqual(d.blocks[0].commands[50][1], x * 1.1)

    def test_colors_by_name(self):
        self.assertEqual(palettes.parse_color("Navy").hex, "#0D1B5E")
        self.assertEqual(palettes.parse_color("#abc").hex, "#AABBCC")
        with self.assertRaises(ValueError):
            palettes.parse_color("blurple")


class Pictures(unittest.TestCase):
    def test_png_shows_the_threads(self):
        import zlib
        png = picture.png(load("Star.pes"), 120)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        w, h = struct.unpack(">II", png[16:24])
        rows = zlib.decompress(png[41:41 + struct.unpack(">I", png[33:37])[0]])
        self.assertEqual(len(rows), h * (3 * w + 1))
        r, g, b = rows[(h // 2) * (3 * w + 1) + 1 + 3 * (w // 2):][:3]
        self.assertTrue(r > 150 and g < 100 and b < 100, (r, g, b))

    def test_svg_and_pdf(self):
        import xml.dom.minidom
        d = load("Star.pes")
        d.blocks[0].thread = palettes.Thread(0x112233, 'A & "B" <c>')
        svg = xml.dom.minidom.parseString(picture.svg(d))
        self.assertEqual(len(svg.getElementsByTagName("path")), 2)
        pdf = sheetpdf.build(d, "T (1)", [("Size", "big")])
        self.assertEqual(pdf.count(b"/Type /Page "), 2)
        big = load("Embroidermodder.PES")
        big.transform(1.2)
        self.assertEqual(sheetpdf.build(big, "x", [], "a4").count(b"/Type /Page "), 3)  # worksheet and two real-size sheets



class Workers(unittest.TestCase):
    def test_works_where_processes_are_not_allowed(self):
        import concurrent.futures
        from unittest import mock
        import embkit
        with mock.patch.object(concurrent.futures, "ProcessPoolExecutor", side_effect=NotImplementedError):
            self.assertEqual(embkit.each(max, range(9), [4] * 9), [4, 4, 4, 4, 4, 5, 6, 7, 8])


if __name__ == "__main__":
    unittest.main()
