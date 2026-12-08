"""Add slide transitions to the deck that pptxgenjs cannot write itself.

* Slide 1: Fade (smooth entry into the slideshow).
* Slides 2-N: Morph (PowerPoint 2019 / Microsoft 365). Objects named with a "!!" prefix
  (the red orb, its icon and text, and the section tag) are matched across slides, so
  Morph animates them moving and resizing instead of cutting. Older PowerPoint versions
  that lack Morph fall back to Fade via mc:AlternateContent.

Usage: python add_transitions.py deck.pptx
"""
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"

FADE = '<p:transition spd="slow"><p:fade/></p:transition>'
MORPH = (f'<mc:AlternateContent xmlns:mc="{MC}">'
         f'<mc:Choice xmlns:p159="{P159}" Requires="p159">'
         '<p:transition spd="slow"><p159:morph option="byObject"/></p:transition>'
         '</mc:Choice>'
         f'<mc:Fallback>{FADE}</mc:Fallback>'
         '</mc:AlternateContent>')


def main(path: str) -> None:
    src = Path(path)
    tmp = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(src) as z:
        z.extractall(tmp)
        names = z.namelist()
    slides = sorted((tmp / "ppt" / "slides").glob("slide*.xml"),
                    key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    for p in slides:
        n = int(re.search(r"(\d+)", p.stem).group(1))
        xml = p.read_text(encoding="utf-8")
        if "<p:transition" in xml:
            continue
        trans = FADE if n == 1 else MORPH
        anchor = "</p:clrMapOvr>"
        assert anchor in xml, f"unexpected structure in {p.name}"
        xml = xml.replace(anchor, anchor + trans, 1)
        p.write_text(xml, encoding="utf-8")
    out = src.with_suffix(".tmp.pptx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        # keep the original part order ([Content_Types].xml first)
        for name in names:
            z.write(tmp / name, name)
    shutil.move(out, src)
    shutil.rmtree(tmp)
    print(f"added transitions to {len(slides)} slides")


if __name__ == "__main__":
    main(sys.argv[1])
