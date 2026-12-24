---
name: embroidery-file-viewer
description: "Machine embroidery file viewer and converter that runs tested scripts on the real file instead of guessing. Use when someone has a PES, DST, JEF, EXP, VP3, HUS, VIP, XXX, PEC, SEW, PCS or Wilcom EMB embroidery design and asks to open, view, print or convert it without embroidery software, on a Mac, Windows, Chromebook or Linux. Converts between formats (DST to PES, PES to DST, PES to JEF, EXP, VP3, XXX) for Brother, Baby Lock, Janome, Bernina, Husqvarna Viking, Pfaff, Singer, Tajima and other machines, and to PNG, SVG, a PDF worksheet with a real-size template, and a web page that plays the stitches. Answers: how big is this design, how many stitches, which thread colors in what order, does it fit a 4x4 or 5x7 hoop, how long will it sew, why are my DST colors wrong. Makes a picture catalog of a whole folder of designs, finds look-alikes, and resizes 80 to 120 percent, rotates or mirrors. Doesn't digitize pictures into stitches."
license: MIT
compatibility: Python 3.9+ standard library. Works offline; no embroidery software, no account, no upload.
metadata:
  author: Lorch Labs LLC
  version: "1.0.0"
---

# Embroidery File Viewer

Open, check, print and convert machine embroidery designs with deterministic scripts. These files are binary stitch lists: **never try to read one in the chat, guess its contents, or describe a design you haven't drawn**. Run the scripts, then report what they printed. To see the design yourself, make a PNG and look at it.

## Ground rules (always)

- **Inspect first.** Run `info.py` on the input. It gives size, stitches, thread order, hoop, sewing time and notes, and lists files it can't read with the reason.
- **Never change the user's files.** The scripts only read them and write to a new output folder (`-o`). `convert.py` refuses to write over a file it is converting, even with `--overwrite`.
- **DST, EXP, TAP, DSB, U01, EMD and 10O files hold no thread colors.** The colors shown are stand-ins. Say so, and ask for the maker's color list if colors matter; pass it with `--colors "navy,white,#C8102E"` in sewing order.
- **Converting doesn't redigitize.** The needle points stay the same; only the packaging changes. PES and JEF get the closest thread from Brother's or Janome's list, and the script prints which.
- **Resizing is limited to 80 to 120 percent** because the number of stitches stays the same. Beyond that, send the user to software that recalculates stitches.
- **Recommend a test sew-out** on scrap fabric before the real garment. The converted files are checked by reading them back, not on every machine model.
- **Report every note** the scripts print. Never summarize one away.

## Running the scripts

Scripts are in `scripts/` next to this file and need only Python 3.9+. Paths are relative to this skill's folder, for example `python3 scripts/info.py ~/Downloads/rose.pes`. All have `--help`, print Markdown by default and JSON with `--json`. Exit code 0 means every file worked, 3 means some did and some didn't, 1 means none did or the input was wrong (the message says why), 2 is a mistyped option.

Inputs: design files, folders (subfolders included; `--no-recursive` for the top level only) and `.zip` files, mixed freely.

## Which command for which request

| The user says | Run |
|---|---|
| "I downloaded a design somewhere", no path given | `info.py` with no file (or `find_files.py FOLDER`): it lists designs, newest first; ask which one |
| "What is this .dst?", "how many stitches?", "what colors do I need?" | `info.py FILE` |
| "Will it fit my 4x4 hoop?", "which of these fit a 5x7?" | `info.py FILE_OR_FOLDER --hoop 4x4` |
| "Show me the design", "open this .pes" | `convert.py FILE -o converted` (web page, PNG and PDF), then show the PNG |
| "I have a Brother / Janome / Singer...", "DST to PES" | `convert.py FILE -o converted --to pes` (brand names work: `--to brother`) |
| "Convert this whole folder to JEF" | `convert.py FOLDER -o converted --to jef` and show `conversion-report.csv` |
| "Print it", "placement template", "thread list" | `convert.py FILE -o converted --to pdf` (`--paper a4`), `--to csv` for the threads alone |
| "Make it 10% smaller", "turn it", "mirror it" | `convert.py FILE -o converted --to pes --scale 90 --rotate 90 --mirror` |
| "How would it look in red on black?" | `convert.py FILE -o converted --to png --colors "red" --fabric black` |
| "Organize my designs", "I can't see what's in these files" | `catalog.py FOLDER -o catalog` |
| "For Cricut / Illustrator / a website" | `--to svg` (thread lines, not filled shapes) or `--to png` |

Pick the format from the machine with `references/machines-and-formats.md`. If the user names only a brand, use its usual format and say which one you chose.

## Workflow

1. **Inspect**: `python3 scripts/info.py INPUT`.
2. **Ask only what changes the result**: the machine brand, if they want to sew it and didn't say. If they only asked a question, answer it from `info.py`.
3. **Run** `convert.py` or `catalog.py`.
4. **Report** in this shape:

```markdown
**Done:** <what was made, where>

| | |
|---|---|
| Size | ... x ... mm (... x ... in) |
| Stitches | ... |
| Colors | ... |
| Hoop | ... |

- <each file made, one line each>
- <each note, in plain words>

Next: <one line, e.g. copy rose.pes to a USB stick and sew a test>
```

5. Tell the user how to open what was made: double-click the `.html` (any browser, offline; play the stitches, switch threads off, try colors, fabric and hoops), print the `.pdf` at 100 percent, copy the stitch file to the machine's USB stick.

Can't do: turn a photo or logo into stitches (digitizing), edit lettering or density, read the stitches of a Wilcom `.emb` (only its small preview and facts), read ART, VP4, PHC, KSM and a few other private formats, or write HUS, VIP and EMB. Say so plainly and give the way around it from `references/troubleshooting.md`.

No code execution available? Explain what the scripts would do and point the user to the repository; don't try to parse a design in the chat.

## References

- `references/machines-and-formats.md`: which format each brand takes, what each format keeps, hoop sizes, and getting the file onto the machine.
- `references/outputs.md`: what every output holds and how the numbers are worked out.
- `references/troubleshooting.md`: wrong colors, "machine doesn't see the file", EMB and ART files, oversized designs, damaged files, and what each note means.
