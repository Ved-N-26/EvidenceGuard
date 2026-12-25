"""Check local image differences around residual mask errors in failed cases."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from evidenceguard.benchmark import export_csv
from evidenceguard.container import decode
from evidenceguard.directional import segment_ridges
from evidenceguard.images import Pixels, load_image


def scale(image: Pixels) -> float:
    gray = np.asarray(Image.fromarray(image).convert("L"), dtype=np.float32)
    residual = ndi.gaussian_filter(gray, 4) - ndi.gaussian_filter(gray, .85)
    return max(2., float(np.median(np.abs(residual))) * 1.4826)


def context(before: Pixels, after: Pixels) -> dict:
    changed = np.any(before != after, axis=2)
    near = ndi.maximum_filter(changed, 33)
    diff = segment_ridges(before).pixels ^ segment_ridges(after).pixels
    return dict(mask_changes=int(diff.sum()), unchanged_neighborhood=int((diff & ~near).sum()),
                original_scale=scale(before), reconstructed_scale=scale(after))


def diagnose(root: Path, group: str) -> list[dict]:
    results = json.loads((root/group/"results.json").read_text())
    rows = []
    for key in results["metadata"]["images"]:
        pool = [r for r in results["candidates"] if r["image"] == key and r["method"] == "adaptive"]
        if any(r["pass_standard"] for r in pool):
            continue
        best = max((r for r in pool if r["variant"] == "standard"), key=lambda r: r["mask_iou"])
        before = load_image(root/"inputs"/(key+".jpg"))
        after = decode((root/best["path"]).read_bytes())
        counts = context(before, after)
        if counts["mask_changes"] != best["missing_pixels"] + best["extra_pixels"]:
            raise ValueError("Residual count mismatch")
        rows.append(dict(group=group, image=key, candidate=best["candidate"],
                         stop_reason=best["stop_reason"], **counts))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    export_csv(root/"residuals.csv", diagnose(root, "expanded") + diagnose(root, "held-out"))
