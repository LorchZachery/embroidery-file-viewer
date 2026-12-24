"""The commands as people run them."""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "embroidery-file-viewer", "scripts")
FIX = os.path.join(HERE, "fixtures")


def run(script, *args):
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in p.stderr, p.stderr
    return p


class Scripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def copy(self, name, to=None):
        to = self.path(to or name)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy(os.path.join(FIX, name), to)
        return to

    def test_info(self):
        p = run("info.py", os.path.join(FIX, "Star.pes"), "--hoop", "2x2", "--json")
        self.assertEqual(p.returncode, 0)
        d = json.loads(p.stdout)["files"][0]
        self.assertEqual((d["stitches"], d["colors"], d["hoop"], d["smallest_hoop"]), (2550, 2, "too big", "100 x 100 mm (4x4 in)"))
        out = run("info.py", os.path.join(FIX, "Star.DST"), "--colors", "navy,white").stdout
        self.assertIn("#0D1B5E", out)
        self.assertNotIn("made up", out)
        self.assertIn("made up", run("info.py", os.path.join(FIX, "Star.DST")).stdout)

    def test_colors_next_to_the_file_and_inside_a_zip(self):
        with zipfile.ZipFile(self.path("d.zip"), "w") as z:
            for n in ("shamrockin.dst", "shamrockin.rgb"):
                z.write(os.path.join(FIX, n), "St Patrick/" + n)
            z.writestr("St Patrick/readme.txt", "hi")
        for src in (os.path.join(FIX, "shamrockin.dst"), self.path("d.zip")):
            d = json.loads(run("info.py", src, "--json").stdout)["files"][0]
            self.assertEqual(d["threads"][0]["hex"], "#00FF00")
            self.assertIn("shamrockin.rgb", " ".join(d["notes"]))

    def test_convert_all(self):
        p = run("convert.py", os.path.join(FIX, "Star.pes"), "-o", self.path("out"), "--to", "all", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        written = json.loads(p.stdout)["files"][0]["written"]
        self.assertEqual(len(written), 12)
        for n in written:
            self.assertGreater(os.path.getsize(self.path("out", n)), 50)
        with open(self.path("out", "Star.html"), encoding="utf-8") as fh:
            page = fh.read()
        data = json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', page, re.S).group(1))
        self.assertEqual([b["c"] for b in data["blocks"]], ["#ed171f", "#f0f0f0"])
        self.assertNotIn("@DATA@", page)

    def test_convert_never_replaces_originals(self):
        src = self.copy("Star.DST", "Star.dst")
        with open(src, "rb") as fh:
            before = fh.read()
        p = run("convert.py", src, "-o", self.tmp, "--to", "dst", "--overwrite")
        self.assertEqual(p.returncode, 1)
        self.assertIn("being converted", p.stderr)
        self.assertEqual(run("convert.py", src, "-o", self.path("o"), "--to", "pes").returncode, 0)
        self.assertEqual(run("convert.py", src, "-o", self.path("o"), "--to", "pes").returncode, 1)
        self.assertEqual(run("convert.py", src, "-o", self.path("o"), "--to", "pes", "--overwrite").returncode, 0)
        with open(src, "rb") as fh:
            self.assertEqual(fh.read(), before)

    def test_original_with_a_capital_extension_is_safe(self):  # Star.DST and Star.dst are one file on a Mac or Windows
        src = self.copy("Star.DST")
        with open(src, "rb") as fh:
            before = fh.read()
        run("convert.py", src, "-o", self.tmp, "--to", "dst", "--scale", "90", "--overwrite")
        with open(src, "rb") as fh:
            self.assertEqual(fh.read(), before)

    def test_a_title_cannot_add_html_to_the_page(self):
        self.assertEqual(run("catalog.py", os.path.join(FIX, "Star.pes"), "-o", self.path("c"), "--title", "</script><b>").returncode, 0)
        with open(self.path("c", "catalog.html"), encoding="utf-8") as fh:
            self.assertEqual(fh.read().count("</script>"), 2)

    def test_mixed_folder(self):
        self.copy("Star.pes", "in/a/star.pes")
        self.copy("Star.JEF", "in/b/star.jef")
        self.copy("Star.EMB", "in/star.emb")
        with open(self.path("in", "bad.pes"), "wb") as fh:
            fh.write(b"#PES0060")
        with open(self.path("in", "rose.art"), "wb") as fh:
            fh.write(b"x")
        p = run("convert.py", self.path("in"), "-o", self.path("out"), "--to", "brother")
        self.assertEqual(p.returncode, 3)
        for words in ("Bernina ART", "cut short", "only its preview picture"):
            self.assertIn(words, p.stdout)
        self.assertEqual(sorted(os.listdir(self.path("out"))), ["conversion-report.csv", "star (2).pes", "star (3).pes", "star.jpg"])

    def test_mistakes(self):
        star = os.path.join(FIX, "Star.pes")
        self.assertEqual(run("info.py", self.path("nope.pes")).returncode, 1)
        self.assertEqual(run("convert.py", star, "-o", self.path("o"), "--scale", "200").returncode, 2)
        self.assertEqual(run("convert.py", star, "-o", self.path("o"), "--to", "docx").returncode, 2)
        self.assertEqual(run("info.py", star, "--colors", "blurple").returncode, 2)
        self.assertEqual(run("info.py", star, "--hoop", "large").returncode, 2)

    def test_catalog(self):
        p = run("catalog.py", FIX, "-o", self.path("cat"), "--title", "A <b> & c", "--json")
        self.assertEqual(p.returncode, 0, p.stdout)
        got = json.loads(p.stdout)
        self.assertEqual(got["designs"], 26)
        self.assertGreater(got["look_alikes"], 5)
        with open(self.path("cat", "catalog.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("<title>A &lt;b> &amp; c</title>", page)
        with open(self.path("cat", "catalog.csv"), encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 26)
        self.assertEqual(run("catalog.py", FIX, "-o", self.path("cat")).returncode, 1)


if __name__ == "__main__":
    unittest.main()
