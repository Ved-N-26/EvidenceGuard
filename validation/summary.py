"""Summarize both completed sweeps without distributing road imagery."""

from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET
import json
import sys

from evidenceguard.protocol import METHODS

NAMES = ("Full JPEG", "Uniform tiles", "Static ROI", "Adaptive")


def describe(run: dict) -> None:
    rows, points = run["candidates"], run["selections"]
    print("abs annotation pass counts", {k:sum(r["annotation_pass_"+k] for r in rows)
                                         for k in ("standard","relaxed")})
    for key in (*run["metadata"]["caps"], "standard", "relaxed", "retain95", "retain99"):
        print(key)
        for m in METHODS:
            summary = next(r for r in run["summary"] if r["target"] == key and r["method"] == m)
            subset = [r for r in points if r["method"] == m and r["feasible"]
                      and (r["cap"] or r["profile"]) == key]
            def average(field):
                values = [r[field] for r in subset if r[field] is not None]
                return round(mean(values), 4) if values else "-"
            print(m, len(subset), summary["common"], *(average(f) for f in (
                "total_bytes","gt_iou","mask_iou","skeleton_dice","component_f1","crack_retained","ssim")),
                "pass", sum(r["pass_standard"] for r in subset))
    for method in METHODS:
        winners = [p for p in points if p["profile"]=="standard" and p["method"]==method and p["feasible"]]
        print(method,"smaller",sum(r["source_ratio"]>1 for r in winners),
              "exact",sum(r["pixels_exact"] for r in winners),
              "qualities",[p["candidate"].split("-")[-1] for p in winners])


def chart(initial: dict, expanded: dict, file: Path) -> None:
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1060", height="676",
                     viewBox="0 0 1060 676", role="img")
    ET.SubElement(svg,"title").text="CrackForest systematic sample. Pass counts and file sizes."
    def rect(x,y,w,h,fill):
        ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,rx="4")
    def label(x,y,value,size=16,color="#20314d",weight=400):
        ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,
                      **{"font-size":str(size),"font-family":"Segoe UI,Arial","font-weight":str(weight)}).text=value
    rect(0,0,1060,676,"#f3f6fb")
    label(36,44,"CrackForest   /   Standard preservation",27,weight=700)
    label(36,75,"12 road images   |   Passing requires agreement with the original detector output.",17)
    rect(24,103,1012,255,"#ffffff")
    label(42,137,"Passing images by quality grid",19,weight=700)
    label(250,173,"Initial   /   5, 45, 85, 100",16,weight=600)
    label(650,173,"Expanded   /   55 and 75 added",16,weight=600)
    for i,method in enumerate(METHODS):
        y = 207 + 40*i
        label(42,y,NAMES[i])
        for x,run,color in ((250,initial,"#607aa6"),(650,expanded,"#077f77")):
            r = next(r for r in run["summary"] if r["target"]=="standard" and r["method"]==method)
            rect(x,y-13,246,14,"#e6ebf4")
            rect(x,y-13,246*r["feasible"]/12,14,color)
            label(x+260,y,str(r["feasible"])+" / 12")
    rect(24,375,1012,221,"#ffffff")
    label(42,409,"Expanded grid   /   Mean of smallest qualifying files",19,weight=700)
    cells = [r for r in expanded["summary"] if r["target"]=="standard"]
    common=cells[0]["common"]
    label(42,435,f"Same {common} images for all four methods. Complete file bytes including headers.",15)
    if common:
        scale=max(c["common_total_bytes"] for c in cells)
        for i,r in enumerate(cells):
            y=469+34*i
            label(42,y,NAMES[i])
            rect(250,y-13,565*r["common_total_bytes"]/scale,14,"#077f77")
            label(845,y,f"{r['common_total_bytes']:,.0f} B")
    label(36,628,"A pass can preserve false detections. See the annotation scores in the report.",16,weight=600)
    label(36,654,"Source: Cui et al., CrackForest. Systematic subset, full resolution, 64 px tiles.",14)
    with file.open("xb") as f:
        ET.ElementTree(svg).write(f,encoding="utf-8")
    ET.parse(file)


if __name__ == "__main__":
    first,second=[json.loads((Path(d)/"results.json").read_text()) for d in sys.argv[1:3]]
    for r in (first,second):
        describe(r)
    chart(first,second,Path(sys.argv[3]))
