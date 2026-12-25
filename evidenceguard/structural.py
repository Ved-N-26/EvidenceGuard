"""Structural errors measured in the original image coordinate system."""

from dataclasses import asdict
from math import dist

import numpy as np
from skimage.morphology import skeletonize

from evidenceguard.fingerprint import Component, Fingerprint, fingerprint
from evidenceguard.matching import match
from evidenceguard.segmentation import Binary, Mask
from evidenceguard.tiles import grid


def _errors(a: Component | Fingerprint | None,
            b: Component | Fingerprint | None) -> dict[str, dict]:
    fields = ["area", "perimeter", "euler", "length", "endpoints", "junctions"]
    if isinstance(a, Fingerprint):
        fields.extend(["component_count", "holes"])
    elif a is not None and b is not None:
        fields.extend(["extent", "eccentricity"])
    errors = {}
    for name in fields:
        before = getattr(a, name) if a is not None else 0
        after = getattr(b, name) if b is not None else 0
        delta = after - before
        errors[name] = dict(reference=before, reconstructed=after, delta=delta,
                            absolute=abs(delta), relative=abs(delta / before) if before else None)
    return errors


def _overlap(a: Binary, b: Binary) -> dict:
    common = int(np.count_nonzero(a & b))
    left, right = int(np.count_nonzero(a)), int(np.count_nonzero(b))
    union = left + right - common
    return dict(intersection=common, missing_pixels=left - common,
                false_positive_pixels=right - common,
                iou=common / union if union else 1.0,
                dice=2 * common / (left + right) if union else 1.0)


def _region(a: Component | None, b: Component | None) -> dict:
    boxes = [p.bbox_rc for p in (a, b) if p is not None]
    box = [op(axis) for op, axis in zip((min, min, max, max), zip(*boxes), strict=True)]
    return dict(reference=a.label if a else None, reconstructed=b.label if b else None,
                bbox_rc=box, centroid_distance=dist(a.centroid_rc, b.centroid_rc) if a and b else None,
                errors=_errors(a, b))


def compare_masks(reference: Mask, reconstructed: Mask, side: int = 64,
                  min_iou: float = 0.1) -> dict:
    """Measure complete components, plus pixel disagreement on a disjoint grid."""
    a, b = reference.pixels, reconstructed.pixels
    boxes = list(grid(a.shape[1], a.shape[0], side))
    matching = match(reference, reconstructed, min_iou)
    left, right = fingerprint(reference), fingerprint(reconstructed)
    regions = [_region(left.components[p.reference - 1], right.components[p.reconstructed - 1])
               for p in matching.pairs]
    regions.extend(_region(left.components[i - 1], None) for i in matching.missing)
    regions.extend(_region(None, right.components[j - 1]) for j in matching.false_positives)
    # Thin before slicing to avoid artificial endpoints at grid boundaries.
    sa = skeletonize(a, method="zhang")
    sb = skeletonize(b, method="zhang")
    tiles = []
    for index, box in enumerate(boxes):
        s = box.slices
        tiles.append(dict(index=index, **asdict(box), mask=_overlap(a[s], b[s]),
                          skeleton=_overlap(sa[s], sb[s])))
    return {
        "reference_source": reference.source, "reconstructed_source": reconstructed.source,
        "min_component_iou": min_iou, "tile_size": side,
        "global": {"mask": _overlap(a, b), "skeleton": _overlap(sa, sb),
                   "errors": _errors(left, right)},
        "matching": asdict(matching), "regions": regions, "tiles": tiles,
    }
