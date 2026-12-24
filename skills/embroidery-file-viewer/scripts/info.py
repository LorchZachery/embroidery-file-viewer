#!/usr/bin/env python3
"""See what's in an embroidery file without embroidery software: size, stitches, colors, hoop and sewing time.

Reads PES, PEC, DST, EXP, JEF, SEW, VP3, HUS, VIP, SHV, PCS, XXX, TAP, DSB, U01, EMD and 10O, and the picture and facts
saved in Wilcom EMB files. With --hoop it says whether each design fits.

Examples:
  python3 info.py rose.pes
  python3 info.py ~/Embroidery --hoop 4x4          # which designs fit a 4x4 hoop?
  python3 info.py logo.dst --colors "navy,white"   # name the threads of a file that has none
  python3 info.py rose.dst --scale 110             # what would 110% do?

Exit code: 0 when every file was read, 1 when none was or the input is wrong, 2 for a mistyped option, 3 when some
were and some weren't. Markdown by default, JSON with --json.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as dz  # noqa: E402
import embkit  # noqa: E402

DEFAULT_SPEED = 600


def hoop_arg(value):
    try:
        return dz.parse_hoop(value)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def scale_arg(value):
    try:
        v = float(value.strip().rstrip("%"))
    except ValueError:
        raise argparse.ArgumentTypeError("%r isn't a percentage like 110" % value)
    if not 80 <= v <= 120:
        raise argparse.ArgumentTypeError("use 80 to 120 percent: the number of stitches stays the same, so a bigger "
                                         "change makes the design too thin or too thick to sew. Resize it further in "
                                         "embroidery software that recalculates stitches")
    return v / 100


def minutes(stitches, speed):
    m = max(1, round(stitches / speed))
    return "%d min" % m if m < 60 else "%d h %02d min" % (m // 60, m % 60)


def describe(d, label, speed=DEFAULT_SPEED):
    """Everything about one design as plain data."""
    out = {"file": label, "format": d.kind, "name": d.name, **{k: v for k, v in d.info.items()}}
    if d.fmt == "emb":
        for key, number in (("colors", 3), ("trims", 5), ("stitches", 6)):
            if number in d.saved:
                out[key] = int(d.saved[number])
        out.update(has_preview=bool(d.preview), notes=d.notes)
        return out
    s = d.stats()
    name, how = dz.smallest_hoop(d.size_mm())
    per_block = s.pop("thread_m_per_block")
    out.update(s, smallest_hoop=name, turn_to_fit=how == "rotate", sewing_time=minutes(s["stitches"], speed), speed=speed)
    out["threads"] = [{"stop": n, "hex": b.thread.hex, "name": b.thread.label() if b.thread.known else "", "known": b.thread.known,
                       "stitches": b.stitches, "thread_m": m} for n, (b, m) in enumerate(zip(d.blocks, per_block), 1)]
    out["notes"] = list(d.notes)
    if s["longest_stitch_mm"] > 12.1:
        out["notes"].append("its longest stitch is %.1f mm; most machines split anything over 12.1 mm" % s["longest_stitch_mm"])
    return out


def facts(info):
    """(label, value) rows shared by the web page and the PDF."""
    rows = [("File", "%s (%s)" % (os.path.basename(info["file"]), info["format"])),
            ("Size", "%.1f x %.1f mm (%.2f x %.2f in)" % (info["width_mm"], info["height_mm"], info["width_in"], info["height_in"])),
            ("Stitches", format(info["stitches"], ",")),
            ("Colors", color_words(info)),
            ("Smallest hoop", hoop_words(info)),
            ("Sewing time", "about %s at %d stitches a minute, plus thread changes" % (info["sewing_time"], info["speed"])),
            ("Top thread", "about %.0f m" % max(1, info["thread_m"]))]
    if info["trims"]:
        rows.append(("Trims", str(info["trims"])))
    return rows


def color_words(info):
    n, threads = info["colors"], info["threads"]
    if n == 1:
        return "1"
    out = "%d (%d thread change%s)" % (n, n - 1, "" if n == 2 else "s")
    different = len({t["hex"] for t in threads})
    if different < n and all(t["known"] for t in threads):  # the same thread comes back later
        out += ", %d different thread%s" % (different, "" if different == 1 else "s")
    return out


def hoop_words(info):
    if not info["smallest_hoop"]:
        return "bigger than 272 x 408 mm (10.6x16 in)"
    return info["smallest_hoop"] + (", turned 90 degrees" if info["turn_to_fit"] else "")


def show(info, fits):
    print("## %s\n" % info["file"])
    if info["name"]:
        print("- Name in the file: %s" % info["name"])
    if "width_mm" not in info:
        print("- Format: %s" % info["format"])
        for key in ("stitches", "colors", "trims"):
            if key in info:
                print("- %s, as saved in the file: %s" % (key.capitalize(), format(info[key], ",")))
        print("- Preview picture: %s" % ("yes, convert.py saves it" if info["has_preview"] else "none"))
    else:
        for label, value in facts(info):
            print("- %s: %s" % (label, value))
        if fits:
            print("- Hoop you asked about (%s): **%s**" % fits)
    for key in ("author", "copyright", "category", "keywords", "comments"):
        if info.get(key):
            print("- %s: %s" % (key.capitalize(), " ".join(info[key].split())))
    for note in info["notes"]:
        print("- Note: %s" % note)
    if info.get("threads"):
        print("\n| Stop | Color | Thread | Stitches | Length |\n|---:|---|---|---:|---:|")
        for t in info["threads"][:60]:
            print("| %d | %s | %s | %s | %.1f m |" % (t["stop"], t["hex"] if t["known"] else "?", t["name"].replace("|", "\\|")
                                                      if t["known"] else "not in the file", format(t["stitches"], ","), t["thread_m"]))
        if len(info["threads"]) > 60:
            print("\n...and %d more" % (len(info["threads"]) - 60))
    print()


FIT_WORDS = {"fits": "fits", "rotate": "fits when turned 90 degrees", "too big": "too big"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*", metavar="INPUT", help="embroidery files, folders, or .zip files of them; "
                    "none: look in the usual folders")
    ap.add_argument("--hoop", type=hoop_arg, help="your hoop's sewing field: 4x4, 5x7, 6x10 or 130x180mm")
    ap.add_argument("--speed", type=int, default=DEFAULT_SPEED, help="stitches a minute for the time estimate (default %(default)s)")
    ap.add_argument("--colors", type=embkit.color_list, default=[], metavar="LIST", help="thread colors in sewing order")
    ap.add_argument("--scale", type=scale_arg, default=1.0, metavar="PERCENT", help="numbers at 80 to 120 percent size")
    ap.add_argument("--no-recursive", action="store_true", help="only the top level of folders")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    if a.speed < 1:
        ap.error("--speed must be 1 or more")
    if not a.inputs:
        import find_files
        return find_files.main(["--json"] if a.json else [])
    sources, skipped = embkit.gather(a.inputs, not a.no_recursive)
    if sources is None:
        return 1
    good, bad = [], []
    for src in sources:
        d, err = embkit.load(src, a.colors)
        if err:
            bad.append({"file": src.label, "error": err})
            continue
        d.transform(a.scale)
        info = describe(d, src.label, a.speed)
        if a.hoop and d.blocks:
            info["hoop"] = dz.fit(d.size_mm(), a.hoop)
        good.append(info)
    if a.json:
        print(json.dumps({"files": good, "unreadable": bad, "skipped": skipped}, ensure_ascii=False, indent=1))
    else:
        print("# Embroidery files: %d read, %d unreadable\n" % (len(good), len(bad)))
        if len(good) > 5:
            print("| File | Size (mm) | Size (in) | Stitches | Colors | %s |\n|---|---|---|---:|---:|---|" % (
                "Fits your hoop" if a.hoop else "Smallest hoop"))
            for i in good:
                sized = "width_mm" in i
                print("| %s | %s | %s | %s | %s | %s |" % (
                    i["file"].replace("|", "\\|"), "%.0f x %.0f" % (i["width_mm"], i["height_mm"]) if sized else "?",
                    "%.1f x %.1f" % (i["width_in"], i["height_in"]) if sized else "?",
                    format(i["stitches"], ",") if "stitches" in i else "?", i.get("colors", "?"),
                    "?" if not sized else FIT_WORDS[i["hoop"]] if a.hoop else hoop_words(i)))
            print("\nRun it on one file for its thread list and notes.\n")
        else:
            for i in good:
                show(i, ("%g x %g mm" % a.hoop, FIT_WORDS[i["hoop"]]) if "hoop" in i else None)
        for b in bad:
            print("- **%s**: can't be read, %s" % (b["file"], b["error"]))
        for s in skipped:
            print("- Skipped: %s" % s)
    return 0 if not bad else 3 if good else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
