"""Add slide transitions and entrance animations that pptxgenjs cannot write itself.

* Transitions: slide 1 fades in; every later slide uses Morph (PowerPoint 2019 / Microsoft 365),
  with an automatic Fade fallback for older versions. Shapes named with a "!!" prefix (the gold orb,
  its icon, the chapter tag, and the in-sample/out-of-sample chart) are matched across slides, so
  Morph glides and resizes them.
* Animations: motion.json (written by build_deck.js) lists, per slide, a sequence of steps. Each step
  is one click (or "auto", which plays right after the slide appears) and holds shapes, found by
  name, that enter together, each with an effect ("fade", "wipeL" = wipe from left, "wipeU" = wipe
  from bottom), a duration, and an optional delay so items can stagger.

Usage: python add_motion.py deck.pptx motion.json
"""
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
FADE_T = '<p:transition spd="med"><p:fade/></p:transition>'
MORPH_T = (f'<mc:AlternateContent xmlns:mc="{MC}"><mc:Choice xmlns:p159="{P159}" Requires="p159">'
           '<p:transition spd="slow"><p159:morph option="byObject"/></p:transition></mc:Choice>'
           f'<mc:Fallback>{FADE_T}</mc:Fallback></mc:AlternateContent>')

EFFECTS = {  # name -> (presetID, presetSubtype, filter)
    "fade": (10, 0, "fade"),
    "wipeL": (22, 8, "wipe(right)"),   # wipe from left
    "wipeU": (22, 4, "wipe(up)"),      # wipe from bottom
}
SHAPE_RE = re.compile(r'<p:(sp|pic|graphicFrame|cxnSp)>\s*<p:nv\w+>\s*<p:cNvPr id="(\d+)" name="([^"]*)"')


class Ids:
    def __init__(self):
        self.n = 2

    def __call__(self):
        self.n += 1
        return self.n


def effect_xml(ids, spid, eff, node_type, delay, dur):
    pid, sub, flt = EFFECTS[eff]
    a, b, c = ids(), ids(), ids()
    return (f'<p:par><p:cTn id="{a}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" '
            f'nodeType="{node_type}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
            f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName>'
            f'</p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            f'<p:animEffect transition="in" filter="{flt}"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')


def timing_xml(steps, shapes):
    ids = Ids()
    groups, built, missing = [], {}, []
    for k, step in enumerate(steps):
        auto = step["trigger"] == "auto" and k == 0
        effects = []
        for j, it in enumerate(step["items"]):
            if it["name"] not in shapes:
                missing.append(it["name"])
                continue
            kind, spid = shapes[it["name"]]
            node = ("afterEffect" if auto else "clickEffect") if not effects else "withEffect"
            effects.append(effect_xml(ids, spid, it.get("effect", "fade"), node, it.get("delay", 0), it.get("dur", 500)))
            built[spid] = kind
        if not effects:
            continue
        outer, inner = ids(), ids()
        start = ('<p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
                 if auto else '<p:cond delay="indefinite"/>')
        groups.append(f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst>{start}</p:stCondLst><p:childTnLst>'
                      f'<p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                      f'<p:childTnLst>{"".join(effects)}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    if not groups:
        return "", missing
    bld = "".join(f'<p:bldP spid="{sp}" grpId="0" animBg="1"/>' if kind in ("sp", "cxnSp")
                  else f'<p:bldGraphic spid="{sp}" grpId="0"><p:bldAsOne/></p:bldGraphic>' if kind == "graphicFrame" else ""
                  for sp, kind in built.items())
    xml = ('<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
           '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
           f'{"".join(groups)}</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/>'
           '</p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/>'
           '</p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
           f'{"<p:bldLst>" + bld + "</p:bldLst>" if bld else ""}</p:timing>')
    return xml, missing


def main(deck: str, motion: str) -> None:
    spec = {int(k): v for k, v in json.loads(Path(motion).read_text()).items()}
    src, tmp = Path(deck), Path(tempfile.mkdtemp())
    with zipfile.ZipFile(src) as z:
        z.extractall(tmp)
        names = z.namelist()
    slides = sorted((tmp / "ppt" / "slides").glob("slide*.xml"), key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    report = []
    for p in slides:
        n = int(re.search(r"(\d+)", p.stem).group(1))
        xml = p.read_text(encoding="utf-8")
        if "<p:transition" not in xml and "<mc:AlternateContent" not in xml.split("</p:clrMapOvr>")[-1]:
            trans = FADE_T if n == 1 else MORPH_T
            timing = ""
            if n in spec:
                shapes = {m.group(3): (m.group(1), m.group(2)) for m in SHAPE_RE.finditer(xml)}
                timing, missing = timing_xml(spec[n], shapes)
                report.append((n, len(spec[n]), sorted(set(missing))))
            xml = xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + trans + timing, 1)
            p.write_text(xml, encoding="utf-8")
    out = src.with_suffix(".tmp.pptx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            z.write(tmp / name, name)
    shutil.move(out, src)
    shutil.rmtree(tmp)
    for n, k, missing in report:
        print(f"slide {n}: {k} animation steps" + (f"  (skipped missing shapes: {missing})" if missing else ""))
    print(f"transitions added to {len(slides)} slides")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
