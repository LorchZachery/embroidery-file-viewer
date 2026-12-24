# Outputs

`convert.py` writes into the `-o` folder, one set per design, named after the design file. Two designs with the same name get `(2)`, `(3)`. `conversion-report.csv` lists every file, what was made and every note.

| `--to` | File | What's in it |
|---|---|---|
| `html` | `rose.html` | One offline page: the design drawn stitch by stitch, a player that sews it, a checkbox and color picker per thread, fabric color, hoop outline, zoom and pan |
| `png` | `rose.png` | Picture, 1200 pixels on the long side, on cloth (`--fabric` sets its color) |
| `svg` | `rose.svg` | Real size in mm, one path per thread, clear background unless `--fabric` |
| `pdf` | `rose.pdf` | Worksheet: picture, facts, thread order. Then the design at real size with center lines for placing it, over several sheets when it is bigger than the paper |
| `csv` | `rose-threads.csv` | Stop, color, thread, stitches and thread length |
| `json` | `rose.json` | Everything `info.py` prints |
| `pes` `dst` `jef` `exp` `vp3` `xxx` | `rose.pes`... | Stitch file for the machine |

An EMB gives only `rose.jpg`, the small preview saved inside it.

`catalog.py` writes `catalog.html` (thumbnail, size, stitches, colors and time of every design; search, hoop, format and color filters) and `catalog.csv`. The page holds the pictures itself, so it can be moved or emailed.

## How the numbers are worked out

- **Size** is measured from needle point to needle point. Sewn thread adds a fraction of a millimetre on each side.
- **Stitches** counts needle points that sew. Machines and other programs may also count moves and trims, so their number can be a little higher.
- **Colors** counts thread stops. The same thread used twice counts twice, because the machine stops twice.
- **Thread length** is the length of the lines on top of the fabric. Real use is higher: thread also goes down through the fabric, and thickness, tension and trims add to it. Use it to compare colors, and buy with room to spare.
- **Sewing time** is stitches divided by speed (600 a minute unless `--speed`). Thread changes, trims and slowdowns come on top.
- **Smallest hoop** goes by the sewing fields in `machines-and-formats.md`, turning the design if that helps.
- **Look-alikes** in the catalog share the number of colors, almost the same stitches per color, and the same size within a couple of millimetres. Look at both before deleting one.

## Changes while converting

- The design is centered on the hoop's middle, where most machines start.
- Longer moves are cut into steps the format allows. Stitches longer than the format's limit (12.1 mm in DST, about 12.5 mm in the others except PES) become two or more.
- DST and JEF have no trim command, so a trim becomes three small moves in a row, which machines read as "cut the thread".
- `--mirror` flips left to right first, then `--rotate` turns clockwise, then `--scale` applies.
