#!/usr/bin/env python3
"""Make a picture catalog of a folder of embroidery designs: one web page with a thumbnail of every design.

The page works offline: search by name or folder, show only what fits your hoop, filter by format and number of colors,
sort by size or stitches. Designs that look the same (the same design in another format, or a copy) are marked.
A catalog.csv with the same facts opens in Excel or Google Sheets. The design files are only read, never moved.

Examples:
  python3 catalog.py ~/Embroidery -o catalog
  python3 catalog.py ~/Downloads designs.zip -o catalog --title "My designs"

Exit code: 0 when every file was read, 1 when none was or the input/output is wrong, 2 for a mistyped option, 3 when
some were and some weren't. Markdown summary by default, JSON with --json.
"""
import argparse
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embkit  # noqa: E402
import htmlout  # noqa: E402
import info  # noqa: E402
import picture  # noqa: E402
from design import HOOPS  # noqa: E402

THUMB = 240


def entry(src):
    """Facts and thumbnail of one file, as plain data (this runs in worker processes)."""
    d, err = embkit.load(src)
    if err:
        return {"file": src.label, "error": err}
    about = info.describe(d, src.label)
    if d.blocks:
        image = "data:image/png;base64," + base64.b64encode(picture.png(d, THUMB)).decode("ascii")
        # stitch counts per color and rounded size: different designs practically never share all of them
        look = repr(([b.stitches // 20 for b in d.blocks], round(about["width_mm"] / 2), round(about["height_mm"] / 2)))
    else:
        image = "data:image/jpeg;base64," + base64.b64encode(d.preview).decode("ascii") if d.preview else ""
        look = ""
    return {"file": src.label, "type": d.fmt.upper(), "title": about["name"], "w": about.get("width_mm"), "h": about.get("height_mm"),
            "stitches": about.get("stitches"), "colors": about.get("colors"), "threads": [t["hex"] for t in about.get("threads", []) if t["known"]],
            "hoop": about.get("smallest_hoop") or "", "time": about.get("sewing_time", ""), "look": look, "image": image}


def mark_same(rows):
    first = {}
    for r in rows:
        look = r.pop("look")
        r["same"] = first.get(look, "") if look else ""
        first.setdefault(look, r["file"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", metavar="INPUT", help="folders, embroidery files or .zip files of them")
    ap.add_argument("-o", "--out", required=True, help="output folder (created if needed)")
    ap.add_argument("--title", default="Embroidery designs", help="heading of the page")
    ap.add_argument("--no-recursive", action="store_true", help="only the top level of folders")
    ap.add_argument("--overwrite", action="store_true", help="replace a catalog made earlier in the same folder")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON")
    a = ap.parse_args(argv)
    sources, skipped = embkit.gather(a.inputs, not a.no_recursive)
    if sources is None:
        return 1
    page, sheet = os.path.join(a.out, "catalog.html"), os.path.join(a.out, "catalog.csv")
    if os.path.exists(a.out) and not os.path.isdir(a.out):
        print("Error: %s is a file; -o needs a folder" % a.out, file=sys.stderr)
        return 1
    if not a.overwrite and (os.path.exists(page) or os.path.exists(sheet)):
        print("Error: %s already has a catalog; pick another -o or add --overwrite" % a.out, file=sys.stderr)
        return 1
    found = embkit.each(entry, sources)
    rows, bad = [r for r in found if "error" not in r], [r for r in found if "error" in r]
    mark_same(rows)
    try:
        os.makedirs(a.out, exist_ok=True)
        with open(page, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(htmlout.fill("catalog.html", a.title, {"title": a.title, "rows": rows, "bad": bad, "hoops": HOOPS}))
        embkit.write_csv(sheet, ["file", "format", "name", "width_mm", "height_mm", "stitches", "colors", "smallest_hoop",
                                 "sewing_time", "looks_like", "problem"],
                         [[r["file"], r["type"], r["title"], r["w"], r["h"], r["stitches"], r["colors"], r["hoop"], r["time"],
                           r["same"], ""] for r in rows] + [[r["file"]] + [""] * 9 + [r["error"]] for r in bad])
    except OSError as e:
        print("Error: couldn't write to %s (%s)" % (a.out, e.strerror or e), file=sys.stderr)
        return 1
    same = sum(bool(r["same"]) for r in rows)
    if a.json:
        print(json.dumps({"designs": len(rows), "look_alikes": same, "unreadable": bad, "skipped": skipped, "written": [page, sheet]},
                         ensure_ascii=False, indent=1))
    else:
        print("# Catalog of %d designs\n\n- Open: %s\n- Spreadsheet: %s" % (len(rows), page, sheet))
        if same:
            print("- %d look like another file in the list (same design in another format, or a copy)" % same)
        for b in bad:
            print("- **%s**: can't be read, %s" % (b["file"], b["error"]))
        for s in skipped:
            print("- Skipped: %s" % s)
    return 0 if not bad else 3 if rows else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
