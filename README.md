# Embroidery File Viewer: Open PES, DST, JEF, EXP and VP3 Files, Convert DST to PES and More

An open-source **AI agent skill** that opens, checks, prints and converts machine embroidery designs. Give your AI assistant a design and ask in plain words: what does this .dst look like, will it fit my 4x4 hoop, turn it into a PES for my Brother, make a picture catalog of everything I've bought.

Your computer can't show you what's inside a `.pes` or `.dst`. The files are lists of needle moves, every machine brand has its own format, and a chat assistant can't read them either. This skill gives your assistant **tested Python scripts** that run on your computer, read the real stitches and report exactly what's there.

Works with **Claude Code, Claude.ai, ChatGPT, OpenAI Codex, Cursor, GitHub Copilot, Gemini CLI** and any agent that supports the open [Agent Skills](https://agentskills.io) format. The scripts are plain Python 3.9+ with no dependencies, need no embroidery software, and work offline.

**Guide and FAQ:** [lorchlabs.com/skills/embroidery-file-viewer](https://lorchlabs.com/skills/embroidery-file-viewer)

## What you get

One command (`convert.py rose.dst -o converted`) makes:

- **`rose.html`**: a viewer in one file. The design drawn stitch by stitch, a player that sews it from start to finish, a color picker for every thread, fabric color and hoop outlines. Opens in any browser, offline.
- **`rose.pdf`**: a worksheet to print. Picture, size, stitches and thread order, then the design at its real size with center lines for placing it on the garment.
- **`rose.png`**: a picture.

Add `--to pes`, `dst`, `jef`, `exp`, `vp3` or `xxx` for a file your machine can sew, `svg` or `csv` for the drawing or the thread list. `catalog.py` turns a whole folder into one page of thumbnails.

## Questions it answers

### Is there a free embroidery file viewer for Windows 10, Windows 11 or a Mac?
Yes, this one. The same scripts work as an embroidery file viewer for Mac, Windows, Chromebook and Linux, and the page they make opens in any browser. No embroidery software and no account.

### How do I open PES files and DST files on my computer?
Run `convert.py design.pes -o out` and open the .html in any browser, or just ask your assistant to show you the design. JEF, EXP, VP3, HUS, VIP, XXX, PEC, SEW, SHV, PCS, TAP, DSB, U01, EMD and 10O files open the same way.

### What is a DST file? What is a PES file?
Both are machine embroidery designs: a list of needle moves, not a picture, which is why photo programs can't open them. DST is Tajima's format. Nearly every commercial machine takes it, and it holds stitches but no thread colors. PES is Brother's format, also used by Baby Lock, and it holds the thread colors too.

### How do I convert DST to PES?
`convert.py design.dst -o out --to pes`. A DST has no colors in it, so add them in sewing order if you want them right on the screen: `--colors "navy,white,#C8102E"`. PES to DST, JEF to PES, EXP to VP3 and the other directions work the same way, for one file or a whole folder.

### Can I convert DST to PES online free?
This is free, but it isn't a website: your assistant runs it on your computer, so nothing is uploaded and there is no file limit. It works as an embroidery file converter for whole folders too.

### Embroidery file types: which format does my machine use?
Brother and Baby Lock use PES, Janome JEF, Bernina and Melco EXP, Husqvarna Viking and Pfaff VP3, Singer XXX, and Tajima, Ricoma and most multi-needle machines DST. Models differ, so check the manual. You can also write the brand: `--to brother`.

### Why are the colors of my DST file wrong?
Because a DST doesn't store any. It only says "stop and change thread". Every program makes up colors to show you. The stitches are fine: follow the maker's color list.

### Will this design fit my 4x4 hoop?
`info.py design.pes --hoop 4x4`. A 4x4 hoop sews 100 x 100 mm, a little less than 4 inches, which is why a "4 inch" design can be refused. Point it at a folder to see which designs fit.

### Can I open a DST or PES file on an iPhone or Android phone?
If your AI app runs skills for you, as Claude.ai does with code execution on, attach the file there and ask. Or make the .html on a computer and send it to the phone: the viewer fits a small screen.

### How do I see what's in a folder full of embroidery files?
`catalog.py ~/Embroidery -o catalog` makes one page with a picture, size, stitch count and colors for every design, also inside zips. Search it, show only what fits your hoop, and hide look-alikes. Nothing is moved or renamed.

### Can I resize an embroidery design?
Between 80 and 120 percent, with `--scale 90`. The number of stitches stays the same, so a bigger change would sew too thick or too thin. `--rotate` and `--mirror` work at any size.

### How do I open an EMB file?
EMB is Wilcom's private format. This skill shows the small preview and the stitch count saved in it, but can't read the stitches. Ask the maker for a DST or PES, or export one from Wilcom's TrueSizer app.

### Can it turn a picture into an embroidery file?
No. That is digitizing, and it needs decisions about stitch types and density. This skill works with designs that already exist.

### Is it safe? Do my files get uploaded?
No upload: the scripts run on your computer (or in your AI tool's sandbox) and make no network requests. The web pages hold everything in one file and their security policy blocks network requests. Your design files are only read, never changed.

A free **embroidery file viewer**, **PES file converter**, **DST to PES converter** and **embroidery file organizer** your AI assistant can run, with no upload and no embroidery software.

## How it compares

| | This skill | Embroidery software | Online converters |
|---|---|---|---|
| Upload needed | No | No | Often |
| Ask questions in plain words | Yes | No | No |
| Whole folders at once | Yes | Varies | Varies |
| Picture catalog of your designs | Yes | Some | No |
| Edit lettering, density or stitches | No | Yes | No |
| Digitize a picture | No | Yes | Some |

## Example output

`info.py Star.pes --hoop 4x4`:

```text
# Embroidery files: 1 read, 0 unreadable

## Star.pes

- Name in the file: Star
- File: Star.pes (Brother PES version 7)
- Size: 59.1 x 62.3 mm (2.33 x 2.45 in)
- Stitches: 2,550
- Colors: 2 (1 thread change)
- Smallest hoop: 100 x 100 mm (4x4 in)
- Sewing time: about 4 min at 600 stitches a minute, plus thread changes
- Top thread: about 7 m
- Hoop you asked about (100 x 100 mm): **fits**

| Stop | Color | Thread | Stitches | Length |
|---:|---|---|---:|---:|
| 1 | #ED171F | 800 | 1,456 | 4.5 m |
| 2 | #F0F0F0 | 001 | 1,094 | 2.1 m |
```

## Install

### Claude Code

```text
/plugin marketplace add LorchZachery/embroidery-file-viewer
/plugin install embroidery-file-viewer@embroidery-file-viewer
```

### Codex, Cursor, GitHub Copilot, Gemini CLI and other agents

```bash
npx skills add LorchZachery/embroidery-file-viewer
```

This uses the open-source [`skills`](https://github.com/vercel-labs/skills) installer (needs Node.js) and asks which agents to install for.

### Claude.ai and the Claude desktop app

1. Download `embroidery-file-viewer.zip` from this repo's [Releases](https://github.com/LorchZachery/embroidery-file-viewer/releases) page.
2. In Claude, open **Customize > Skills** (on some plans and versions this is under **Settings**), choose **Add**, then **Upload skill**, and select the zip.
3. Turn the skill on. Skills need code execution enabled; on Team and Enterprise plans an admin may need to allow uploads.

### ChatGPT

1. Download `embroidery-file-viewer.zip` from [Releases](https://github.com/LorchZachery/embroidery-file-viewer/releases).
2. In ChatGPT, open **Skills** (at the time of writing: **Plugins** in the sidebar, then the **Skills** tab), choose **Add**, then **Upload from your computer**.
3. Skills in ChatGPT are currently available on Business, Enterprise, Healthcare and Edu workspaces, and a workspace admin may need to enable skill uploads. Menu names change; check OpenAI's help center if yours differ.

### Remote MCP server: ChatGPT, Claude and other apps, nothing to install

The same scripts also run as a free remote MCP server. No account, no sign-in:

```text
https://embroidery-mcp.lorchlabs.com/mcp
```

- **ChatGPT**: open **Plugins**, choose **+**, then **Add custom MCP server**, paste the URL and pick **No authentication**. Then attach your file in a chat and ask.
- **Claude**: **Customize > Connectors > Add custom connector**, paste the URL, choose **No sign-in**.
- **Claude Code**: `claude mcp add --transport http embroidery-file-viewer https://embroidery-mcp.lorchlabs.com/mcp`
- **Codex**: `codex mcp add embroidery-file-viewer --url https://embroidery-mcp.lorchlabs.com/mcp`

ChatGPT passes attached files to the server. Other apps need a direct download link to the file, so for a file on your computer install the skill above instead.

With the server, your file is sent to it, processed in memory and deleted when the tool finishes. Results are deleted within an hour. Setup for VS Code, Cursor and other clients: [lorchlabs.com/mcp](https://lorchlabs.com/mcp).

### Manual install

Copy the `skills/embroidery-file-viewer` folder into your agent's skills folder (for example `~/.claude/skills/` for Claude Code).

## How to use it

Point to your file and just ask, for example:

- "I bought this design and all I have is a .dst. What does it look like?"
- "Convert everything in this zip to JEF for my Janome."
- "Which of these fit a 5x7 hoop?"
- "What threads do I need, and in what order?"
- "Print this at real size so I can place it on the shirt."
- "Make a catalog of my embroidery folder."

## The scripts

All in `skills/embroidery-file-viewer/scripts/`, Python 3.9+ standard library only, each with `--help`, a Markdown report by default and `--json`:

| Script | What it does |
|---|---|
| `info.py` | Size, stitches, thread order, hoop fit, sewing time and anything odd about a file |
| `convert.py` | Write PES, DST, JEF, EXP, VP3, XXX, a web viewer, PNG, SVG, PDF worksheet, CSV and JSON; recolor, resize, rotate, mirror |
| `catalog.py` | One page with a thumbnail of every design in a folder, plus a spreadsheet |
| `find_files.py` | Find designs in your usual folders when you don't remember where they are |

Inputs: design files, folders and `.zip` files. `convert.py` won't overwrite earlier results unless you pass `--overwrite`, and never writes over a file it is converting.

Run the tests with `python3 -m pytest -q tests` (or `python3 -m unittest discover -s tests`). They compare the same design saved by different programs in 19 formats, write every output format and read it back, and try damaged and wrong files.

## FAQ

**Has it been tried on real machines?**
Not yet. Every written file is checked by reading it back, and against another open-source reader during development. Sew a test on scrap fabric first, as with any converted design.

**Does converting change the stitches?**
The needle points stay the same, to a tenth of a millimeter. Stitches too long for the new format are split, and trims are written the way that format does it.

**Why does the stitch count differ a little from the shop's page?**
Some programs also count moves and trims.

**Can I open a PES file in Inkscape?**
Make an SVG with `--to svg` and open that: it has one group per thread. The free Ink/Stitch extension for Inkscape can open stitch files and edit them.

**Can it write HUS, VIP, ART or EMB?**
No. Husqvarna Viking and Pfaff machines that take VP3 don't need HUS or VIP. ART and EMB are private formats.

**Can I share designs I convert?**
Converting doesn't change who owns the design. Follow the license you bought it under.

## License

[MIT](LICENSE). See [NOTICE.md](NOTICE.md) for credits. Brand names belong to their owners; this project is not affiliated with any machine or software maker.

More free skills from Lorch Labs: [Cross stitch pattern maker (photo to pattern PDF)](https://github.com/LorchZachery/cross-stitch-pattern-maker) · [MPP file viewer (Microsoft Project files without Project)](https://github.com/LorchZachery/mpp-file-viewer) · [PUB file converter (open Publisher files without Publisher)](https://github.com/LorchZachery/pub-file-converter) · [DWG to PDF converter (open CAD drawings without AutoCAD)](https://github.com/LorchZachery/dwg-to-pdf-converter) · [MSG file viewer (open .msg, PST and OLM without Outlook)](https://github.com/LorchZachery/msg-file-viewer) · [MBOX viewer (Gmail Takeout, convert MBOX to PDF)](https://github.com/LorchZachery/mbox-viewer) · [CSV to ICS converter](https://github.com/LorchZachery/csv-to-ics-converter) · [Wrapped for any app](https://github.com/LorchZachery/wrapped-anything) · [Photo date fixer (Google Takeout photo dates)](https://github.com/LorchZachery/photo-date-fixer) · [VCF contacts converter (CSV to VCF, merge duplicates)](https://github.com/LorchZachery/vcf-contacts-converter) · [Spotify all-time stats](https://github.com/LorchZachery/spotify-all-time-stats) · [GPX file fixer (merge, convert, reduce points)](https://github.com/LorchZachery/gpx-file-fixer) · [Printable topo map (GPX to PDF map)](https://github.com/LorchZachery/printable-topo-map) · [Backcountry trip planner (hiking time calculator)](https://github.com/LorchZachery/backcountry-trip-planner) · [App store age verification (Texas SB 2420, California AB 1043)](https://github.com/LorchZachery/app-store-age-verification) · [App business review (legal review and launch checklist)](https://github.com/LorchZachery/app-business-review) · [Android developer verification (package name and signing key)](https://github.com/LorchZachery/android-developer-verification)

<sub>Made by Lorch Labs LLC · [lorchlabs.com](https://lorchlabs.com) · [admin@lorchlabs.com](mailto:admin@lorchlabs.com)</sub>
