"""Decide whether a verified reconstruction needs local changes."""

from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.ndimage import maximum_filter

from evidenceguard.images import Pixels
from evidenceguard.segmentation import Binary
from evidenceguard.tiles import Box


@dataclass(frozen=True)
class Limits:
    min_mask_iou: float = 0.98
    min_skeleton_dice: float = 0.98
    max_length_error: float = 1.0
    max_junction_error: int = 0
    max_endpoint_error: int = 0
    max_topology_error: int = 0

    def __post_init__(self) -> None:
        for value in (self.min_mask_iou, self.min_skeleton_dice):
            if type(value) not in (float, int) or not 0 <= value <= 1:
                raise ValueError("Overlap limits must be in [0, 1]")
        if (type(self.max_length_error) not in (float, int)
                or not isfinite(self.max_length_error) or self.max_length_error < 0):
            raise ValueError("Length tolerance must be finite and nonnegative")
        for value in (self.max_junction_error, self.max_endpoint_error, self.max_topology_error):
            if type(value) is not int or value < 0:
                raise ValueError("Count tolerances must be nonnegative integers")


def violations(report: dict, limits: Limits) -> dict[str, list[str]]:
    """Return failed checks by scope. No missing/extra objects or splits/merges allowed."""
    failed: dict[str, list[str]] = {}
    maximum = dict(length=limits.max_length_error, endpoints=limits.max_endpoint_error,
                   junctions=limits.max_junction_error, euler=limits.max_topology_error,
                   holes=limits.max_topology_error, component_count=limits.max_topology_error)

    def check(scope: str, metrics: dict) -> None:
        names = []
        if "mask" in metrics:
            if metrics["mask"]["iou"] < limits.min_mask_iou:
                names.append("mask_iou")
            if metrics["skeleton"]["dice"] < limits.min_skeleton_dice:
                names.append("skeleton_dice")
        for key, error in metrics.get("errors", {}).items():
            if key in maximum and error["absolute"] > maximum[key]:
                names.append(key)
        if names:
            failed[scope] = names

    check("global", report["global"])
    for i, region in enumerate(report["regions"]):
        check(f"region/{i}", region)
    for tile in report["tiles"]:
        check(f"tile/{tile['index']}", tile)
    events = [key for key in ("missing", "false_positives", "splits", "merges")
              if report["matching"][key]]
    if events:
        failed["matching"] = events
    return failed


def targets(report: dict, failed: dict, boxes: list[Box], available: set[int],
            mismatch: Binary, original: Pixels, rebuilt: Pixels, radius: int
            ) -> tuple[list[int], list[int]]:
    """Localize failures and seek nearby causes only for blocked or exact tiles."""
    if not failed:
        return [], []
    whole = "global" in failed or "matching" in failed
    scope = np.zeros_like(mismatch)
    for i, region in enumerate(report["regions"]):
        if f"region/{i}" in failed:
            y, x, bottom, right = region["bbox_rc"]
            scope[y:bottom, x:right] = True
    changed = original != rebuilt
    if changed.ndim == 3:
        changed = changed.any(axis=2)
    blocked = np.zeros_like(mismatch)
    direct = []
    for i, (tile, box) in enumerate(zip(report["tiles"], boxes, strict=True)):
        s = box.slices
        if tile["mask"]["iou"] == 1 and tile["skeleton"]["dice"] == 1:
            continue
        if not (whole or f"tile/{i}" in failed or scope[s].any()):
            continue
        if i in available and changed[s].any():
            direct.append(i)
        else:
            blocked[s] = mismatch[s]
    neighbors = []
    if blocked.any():
        # Closing performs dilation then erosion. Each stage reaches radius pixels.
        affected = maximum_filter(blocked, size=4 * radius + 1, mode="constant")
        eligible = (affected & changed) & ~blocked
        for i in sorted(available.difference(direct)):
            if eligible[boxes[i].slices].any():
                neighbors.append(i)
    return direct, neighbors
