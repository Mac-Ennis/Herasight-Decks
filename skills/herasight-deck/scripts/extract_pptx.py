#!/usr/bin/env python3
"""Dump a .pptx so it can be rebuilt as a Herasight deck.

Usage: python3 -I extract_pptx.py DECK.pptx [--images OUTDIR]
Prints, per slide: layout, every text box and table, and the speaker notes. With --images, saves each picture as
OUTDIR/s<slide>-<n>.<ext> so the ones worth keeping can be uploaded. Needs python-pptx (pip install python-pptx).
Run with -I: a .pptx someone sent is untrusted input.
"""
import os
import sys

from pptx import Presentation
from pptx.util import Emu


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = sys.argv[sys.argv.index("--images") + 1] if "--images" in sys.argv else None
    if out:
        os.makedirs(out, exist_ok=True)
    p = Presentation(sys.argv[1])
    print(f"{len(p.slides)} slides, {Emu(p.slide_width).inches:.2f} x {Emu(p.slide_height).inches:.2f} in")
    for i, s in enumerate(p.slides, 1):
        print(f"\n===== SLIDE {i} (layout: {s.slide_layout.name})")
        n = 0
        for sh in s.shapes:
            t = ""
            if sh.has_text_frame:
                t = " | ".join(par.text for par in sh.text_frame.paragraphs if par.text.strip())
            elif getattr(sh, "has_table", False) and sh.has_table:
                t = " || ".join(" | ".join(c.text for c in r.cells) for r in sh.table.rows)
            if sh.shape_type == 13:
                n += 1
                t = f"[picture {sh.image.content_type}, {sh.width // 9525} x {sh.height // 9525} px]"
                if out:
                    f = os.path.join(out, f"s{i:02d}-{n}.{sh.image.ext}")
                    open(f, "wb").write(sh.image.blob)
                    t += f" saved {f}"
            if t:
                print(f"  [{sh.name}] {t[:800]}")
        if s.has_notes_slide:
            notes = s.notes_slide.notes_text_frame.text.strip()
            if notes:
                print("  NOTES:", notes[:2000])


if __name__ == "__main__":
    main()
