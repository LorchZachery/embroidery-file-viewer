#!/usr/bin/env python3
"""Convert embroidery files: to another machine's format, or to a picture, a printable PDF or a web page.

Stitch files:  pes (Brother, Baby Lock), dst (Tajima and most commercial machines), jef (Janome), exp (Melco, Bernina),
               vp3 (Husqvarna Viking, Pfaff), xxx (Singer)
To look at:    html (web page: watch it sew, try colors and hoops), png, svg, pdf (worksheet with the thread order and
               the design at its real size), csv (thread list), json
Without --to you get html, png and pdf. A conversion-report.csv lists every file and anything to know about it.

Examples:
  python3 convert.py rose.dst -o converted                     # look at it
  python3 convert.py rose.dst -o converted --to pes            # sew it on a Brother
  python3 convert.py ~/Embroidery -o converted --to jef,png    # a whole folder
  python3 convert.py logo.dst -o converted --to pes --colors "navy,white,#C8102E"
  python3 convert.py rose.pes -o converted --to pes --scale 90 --rotate 90 --mirror

Exit code: 0 when every file converted, 1 when none did or the input/output is wrong, 2 for a mistyped option,
3 when some did and some didn't. Markdown summary by default, JSON with --json.
"""
import argparse
import functools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embkit  # noqa: E402
import embwrite  # noqa: E402
import htmlout  # noqa: E402
import info  # noqa: E402
import picture  # noqa: E402
import sheetpdf  # noqa: E402

LOOK = ["html", "png", "svg", "pdf", "csv", "json"]
FORMATS = list(embwrite.WRITERS) + LOOK
DEFAULT = ["html", "png", "pdf"]
ALIASES = {"brother": "pes", "babylock": "pes", "tajima": "dst", "janome": "jef", "melco": "exp", "bernina": "exp",
           "viking": "vp3", "husqvarna": "vp3", "pfaff": "vp3", "singer": "xxx", "web": "html", "htm": "html",
           "picture": "png", "image": "png"}


def parse_formats(value):
    if value.strip().lower() == "all":
        return list(FORMATS)
    out = []
    for part in value.split(","):
        f = part.strip().lower().lstrip(".").replace(" ", "")
        f = ALIASES.get(f, f)
        if f and f not in FORMATS:
            raise argparse.ArgumentTypeError("can't write %r (choose from %s, or all)" % (part.strip(), ", ".join(FORMATS)))
        if f and f not in out:
            out.append(f)
    if not out:
        raise argparse.ArgumentTypeError("no formats given")
    return out


def make(d, fmt, title, facts, about, fabric, paper):
    """(bytes, notes) for one output."""
    if fmt in embwrite.WRITERS:
        return embwrite.write(d, fmt)
    if fmt == "png":
        return picture.png(d, 1200, fabric), []
    if fmt == "pdf":
        return sheetpdf.build(d, title, facts, paper), []
    text = (picture.svg(d, fabric) if fmt == "svg" else htmlout.render(d, title, facts) if fmt == "html"
            else json.dumps(about, ensure_ascii=False, indent=1))
    return text.encode("utf-8"), []


def convert_one(a, src, stem):
    """Convert one file and return its report line (this runs in worker processes)."""
    row = {"file": src.label, "status": "failed", "format": "", "size_mm": "", "stitches": "", "colors": "", "written": [],
           "notes": []}
    d, err = embkit.load(src, a.colors)
    if err:
        row["notes"].append(err)
        return row
    if d.blocks:
        d.transform(a.scale, a.rotate, a.mirror)
    about = info.describe(d, src.label)
    row.update(format=about["format"], stitches=about.get("stitches", ""), colors=about.get("colors", ""))
    row["notes"] += about["notes"]

    def save(name, data):
        with open(os.path.join(a.out, name), "wb") as fh:
            fh.write(data)
        row["written"].append(name)
    if d.fmt == "emb":
        if d.preview:
            save(stem + ".jpg", d.preview)
            row["status"] = "preview only"
        return row
    row["size_mm"] = "%.1f x %.1f" % (about["width_mm"], about["height_mm"])
    title = d.name or os.path.splitext(os.path.basename(src.label))[0]
    facts = info.facts(about)
    for fmt in a.to:
        if fmt == "csv":
            name = stem + "-threads.csv"
            embkit.write_csv(os.path.join(a.out, name), ["stop", "color", "thread", "stitches", "thread_m"],
                             [[t["stop"], t["hex"] if t["known"] else "", t["name"], t["stitches"], t["thread_m"]] for t in about["threads"]])
            row["written"].append(name)
            continue
        try:
            data, notes = make(d, fmt, title, facts, about, a.fabric, a.paper)
        except embwrite.CantWrite as e:
            row["notes"].append(str(e))
            continue
        save("%s.%s" % (stem, fmt), data)
        row["notes"] += notes
    row["status"] = "ok" if row["written"] else "failed"
    return row


def outputs(stem, formats):
    return [stem + ("-threads.csv" if f == "csv" else "." + f) for f in formats] + [stem + ".jpg"]


def blocked(a, sources, stems):
    """Why these outputs can't be written, or ''."""
    def identity(path):  # not the name: on a Mac or Windows, Star.DST and Star.dst are one file
        st = os.stat(path)
        return st.st_dev, st.st_ino
    originals = {identity(s.path) for s in sources}
    for st in stems:
        for n in outputs(st, a.to):
            path = os.path.join(a.out, n)
            if not os.path.exists(path):
                continue
            if identity(path) in originals:
                return "%s is one of the files being converted; pick another -o" % path
            if not a.overwrite:
                return "%s already has %s; pick another -o or add --overwrite" % (a.out, n)
    return ""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", metavar="INPUT", help="embroidery files, folders, or .zip files of them")
    ap.add_argument("-o", "--out", required=True, help="output folder (created if needed)")
    ap.add_argument("--to", type=parse_formats, default=DEFAULT, metavar="LIST",
                    help="comma list from %s, or all (default %s)" % (",".join(FORMATS), ",".join(DEFAULT)))
    ap.add_argument("--colors", type=embkit.color_list, default=[], metavar="LIST",
                    help="thread colors in sewing order, as names or #RRGGBB")
    ap.add_argument("--fabric", type=embkit.one_color, metavar="COLOR", help="cloth color behind the PNG and SVG")
    ap.add_argument("--scale", type=info.scale_arg, default=1.0, metavar="PERCENT", help="80 to 120 percent")
    ap.add_argument("--rotate", type=int, choices=(0, 90, 180, 270), default=0, help="degrees clockwise")
    ap.add_argument("--mirror", action="store_true", help="flip left to right (before turning)")
    ap.add_argument("--paper", choices=sorted(sheetpdf.PAPER), default="letter", help="PDF paper size")
    ap.add_argument("--no-recursive", action="store_true", help="only the top level of folders")
    ap.add_argument("--overwrite", action="store_true", help="replace files this tool made earlier with the same names")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    a = ap.parse_args(argv)
    sources, skipped = embkit.gather(a.inputs, not a.no_recursive)
    if sources is None:
        return 1
    if os.path.exists(a.out) and not os.path.isdir(a.out):
        print("Error: %s is a file; -o needs a folder" % a.out, file=sys.stderr)
        return 1
    used = set()
    stems = [embkit.safe_stem(s.label, used) for s in sources]
    try:
        why = blocked(a, sources, stems)
        if why:
            print("Error: %s" % why, file=sys.stderr)
            return 1
        os.makedirs(a.out, exist_ok=True)
        rows = embkit.each(functools.partial(convert_one, a), sources, stems)
        report = os.path.join(a.out, "conversion-report.csv")
        embkit.write_csv(report, list(rows[0]), [[", ".join(v) if k == "written" else "; ".join(v) if k == "notes" else v
                                                  for k, v in r.items()] for r in rows])
    except OSError as e:
        print("Error: couldn't write to %s (%s)" % (a.out, e.strerror or e), file=sys.stderr)
        return 1
    ok = [r for r in rows if r["status"] == "ok"]
    if a.json:
        print(json.dumps({"converted": len(ok), "not_converted": len(rows) - len(ok), "output": a.out, "files": rows,
                          "skipped": skipped}, ensure_ascii=False, indent=1))
    else:
        print("# Converted %d of %d embroidery files\n\nOutput folder: %s\n" % (len(ok), len(rows), a.out))
        for r in rows:
            if r["status"] == "failed":
                print("- **%s**: not converted, %s" % (r["file"], "; ".join(r["notes"])))
                continue
            print("- **%s**: %s" % (r["file"], "%s mm, %s stitches, %s color%s" % (
                r["size_mm"], format(r["stitches"], ","), r["colors"], "" if r["colors"] == 1 else "s")
                                    if r["status"] == "ok" else "only its preview picture could be saved"))
            print("  - made: %s" % ", ".join(r["written"]))
            for n in r["notes"]:
                print("  - Note: %s" % n)
        for s in skipped:
            print("- Skipped: %s" % s)
        print("\nFull list: %s" % report)
    return 0 if len(ok) == len(rows) else 3 if any(r["written"] for r in rows) else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
