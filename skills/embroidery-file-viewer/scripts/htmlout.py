"""One web page that works offline: the design drawn stitch by stitch, with a sewing player, colors and hoops."""
import json
import os

import picture
from design import HOOPS


def _data(design, title, facts):
    left, top, right, bottom = design.bounds()
    blocks = []
    for b in design.blocks:
        lines = []
        for line in design.lines(b):  # first point, then steps: a third of the size of plain coordinates
            flat, px, py = [], 0, 0
            for x, y in line:
                x, y = round(x - left), round(y - top)
                flat += [x - px, y - py]
                px, py = x, y
            lines.append(flat)
        blocks.append({"c": b.thread.hex.lower(), "n": b.thread.label() if b.thread.known else "color not in the file",
                       "s": b.stitches, "l": lines})
    return {"title": title, "facts": facts, "w": round(right - left), "h": round(bottom - top),
            "fabric": "#%06x" % picture.fabric_for(design), "notes": design.notes, "blocks": blocks, "hoops": HOOPS}


def render(design, title, facts):
    return fill("viewer.html", title, _data(design, title, facts))


def fill(template, title, data):
    """A page template from this folder with its title and data put in, escaped so file names can't add HTML."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, template), encoding="utf-8") as fh:
        page = fh.read()
    data = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return page.replace("@TITLE@", title.replace("&", "&amp;").replace("<", "&lt;")).replace("@DATA@", data)
