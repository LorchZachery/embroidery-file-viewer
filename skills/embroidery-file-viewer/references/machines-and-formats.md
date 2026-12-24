# Machines and formats

## Which format for which machine

| Brand | Give it | Notes |
|---|---|---|
| Brother, Baby Lock, Deco | PES | Commercial models also take DST |
| Janome | JEF | Some models also read DST; some older ones want SEW (this tool reads SEW but can't write it) |
| Bernina | EXP | Many current models also read DST, PES and JEF. ART is for Bernina's software |
| Husqvarna Viking, Pfaff | VP3 | Older models take HUS, VIP, SHV or PCS, which this tool reads but can't write |
| Singer | XXX | Newer models may take PES or DST |
| Melco | EXP | Newer models use OFM and also read DST |
| Tajima, Ricoma, SWF, Happy, Barudan, ZSK, Toyota and other multi-needle machines | DST | Send the thread list too: DST has no colors |

The machine's manual has the last word: models of one brand differ. When unsure, `--to pes,dst,jef,exp,vp3,xxx` makes them all.

## What each format keeps

| Format | Thread colors | Read | Write |
|---|---|---|---|
| PES | yes (version 5 and up: any color; older: Brother's list of 64) | yes, versions 1 to 10 | yes, version 1, which the widest range of machines opens |
| PEC | Brother's list | yes | no |
| JEF, JEF+ | Janome's list | yes | JEF |
| VP3 | any color, with names | yes | yes |
| XXX | any color, 21 at most | yes | yes |
| HUS, SHV | the maker's own list | yes | no |
| VIP, PCS | any color | yes | no |
| SEW | Janome's list | yes | no |
| DST, EXP | none | yes | yes |
| TAP, DSB, U01, EMD, 10O | none | yes | no |
| EMB (Wilcom) | in the file, but private | small preview picture and saved facts only | no |

Colors for a DST or EXP may be in a file with the same name ending in `.inf`, `.edr`, `.rgb` or `.col`. Keep it in the same folder (or zip) and the scripts use it.

## Hoops

A hoop's name is rounded; the sewing field is what counts.

| Name | Sewing field |
|---|---|
| 2x2 in | 50 x 50 mm |
| 4x4 in | 100 x 100 mm, so a design of exactly 4.00 in (101.6 mm) doesn't fit |
| 5x7 in | 130 x 180 mm |
| 6x10 in | 160 x 260 mm |
| 8x8 in | 200 x 200 mm |
| 7x12 in | 180 x 300 mm |
| 8x12 in | 200 x 300 mm |
| 9.5x14 in | 240 x 360 mm |
| 10.6x16 in | 272 x 408 mm |

For any other hoop pass its field in millimetres: `--hoop 140x200mm`. "Fits when turned 90 degrees" means: turn it on the machine, or convert with `--rotate 90`.

## Getting the file onto the machine

1. Unzip downloads first. Machines can't open a zip.
2. Copy only the format the machine reads to a USB stick (many machines want a small stick formatted FAT32).
3. Keep names short, with plain letters and digits, and don't bury files in deep folders.
4. Some brands want a certain folder on the stick, often made by the machine itself the first time: check the manual.
