# Troubleshooting

| What happens | Why, and what to do |
|---|---|
| The colors are wrong | DST, EXP, TAP, DSB, U01, EMD and 10O hold no colors. The stitches are fine: thread the machine from the maker's color list, or pass `--colors` and convert to PES or VP3 |
| Colors are close but not the same in PES or JEF | Those files point into Brother's or Janome's own thread list. The note says which thread each color became. Use any thread you like: the machine only stops for the change |
| The machine doesn't list the file | Wrong format for the model, still zipped, too big for the hoop (many home machines hide those), a long file name, or a USB stick the machine can't read. See `machines-and-formats.md` |
| "Too big" by a millimetre or two | 4x4 means 100 x 100 mm. Try `--scale 95`, or `--rotate 90` when it says it fits turned |
| It needs to be much bigger or smaller | Past 80 to 120 percent stitches get too sparse or too dense. Ask the seller for the other size (shops often include several), or use software that recalculates stitches |
| `.emb` won't convert | EMB is Wilcom's private design file. Ask whoever made it for a DST, PES or JEF, or export one from Wilcom's TrueSizer app, which opens EMB |
| `.art`, `.vp4`, `.phc`, `.ksm`, `.csd` and similar | Private or rare formats this tool can't read. Ask for the design as PES, DST, JEF, EXP or VP3; most shops sell all of them in one download |
| A `.dst` that isn't embroidery | AutoCAD sheet sets also end in `.dst` |
| "I want my logo as a PES" | That is digitizing: deciding stitch types, directions and density. This tool converts existing designs only. A digitizer or digitizing software makes the first file; then this tool handles every format after it |

## Notes the scripts print

- **"the ones shown are made up to tell the parts apart"**: no colors in the file, see above.
- **"thread colors come from NAME next to it"**: a color file with the same name was found and used.
- **"the name ends in .pes but it is really a DST file"**: someone renamed it. A machine may refuse it; convert it instead of renaming.
- **"cut short"**: the download broke off. Get the file again; don't sew it.
- **"an unknown command stopped the reading partway"**: the part before it is shown. The design may be incomplete, so compare the stitch count with the shop's page.
- **"its longest stitch is N mm"**: long stitches snag, and machines split them. Look at that spot in the web page before sewing.
- **"it also places N sequins"**: sequins aren't drawn or converted.
- **"PES holds at most 250 color changes", "XXX holds at most 21 colors"**: choose another format.
