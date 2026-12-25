"""Offline SVG comparison tables with quantitative bars and explicit gaps."""

from html import escape
from pathlib import Path

from evidenceguard.protocol import METHODS

NAMES = ("Full JPEG", "Uniform tiles", "Static ROI", "Adaptive")
COLORS = ("#395da5", "#95612b", "#784bb0", "#087865")


def chart(points: list[dict], mode: str, output: Path) -> None:
    budget = mode == "budget"
    items = [p for p in points if p["mode"] == mode]
    images = sorted({p["image"] for p in items})
    key = "cap" if budget else "profile"
    columns = list(dict.fromkeys(p[key] for p in items))
    lookup = {(p["image"], p["method"], p[key]): p for p in items}
    scale = max([1] + [p["total_bytes"] for p in items if p["feasible"]])
    step = 214 if budget else 320
    width, height = 242 + step * len(columns), 184 + len(images) * 206
    title = "Structural scores under byte caps" if budget else "Smallest qualifying files"
    subtitle = ("Bars show the lowest of mask IoU, skeleton Dice and component F1. Scores range from 0 to 1."
                if budget else "Bars show complete encoded bytes on one shared scale. Shorter bars mean smaller files.")
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" role="img"><title>{title}</title>',
             '<rect width="100%" height="100%" fill="#f7f9fc"/>',
             '<g font-family="Segoe UI, Arial, sans-serif">']

    def text(x: int, y: int, value: str, size: int = 15, weight: int = 400,
             color: str = "#14293c") -> None:
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                     f'font-weight="{weight}">{escape(value)}</text>')

    text(28, 39, title, 26, 700)
    text(28, 68, subtitle, 15)
    for j, c in enumerate(columns):
        text(212 + step * j, 107, f"{c:,} bytes" if budget else c.title(), 16, 700)
    for i, image in enumerate(images):
        y = 125 + i * 206
        parts.append(f'<rect x="18" y="{y}" width="{width-36}" height="194" rx="8" fill="white"/>')
        text(30, y + 24, image, 16, 700)
        for k, method in enumerate(METHODS):
            row = y + 56 + k * 39
            text(34, row, NAMES[k], 15, 600, COLORS[k])
            for j, c in enumerate(columns):
                p = lookup[image, method, c]
                x = 212 + j * step
                if not p["feasible"]:
                    text(x, row, "No fit", 14, 500, "#805446")
                    continue
                score = min(p["mask_iou"], p["skeleton_dice"], p["component_f1"])
                fraction = score if budget else p["total_bytes"] / scale
                length = (step - 32) * fraction
                value = f"{score:.3f}   /   {p['total_bytes']:,} B" if budget else f"{p['total_bytes']:,} B"
                text(x, row, value, 14)
                for bar, color in ((step - 32, "#e5ecf3"), (length, COLORS[k])):
                    parts.append(f'<rect x="{x}" y="{row+6}" width="{bar:.3f}" height="6" '
                                 f'rx="3" fill="{color}"/>')
    text(28, height - 22, "Inferred masks   /   No fit means no tested candidate qualified.", 14)
    parts.append("</g></svg>")
    with output.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(parts))
