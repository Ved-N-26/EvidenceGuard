"""Sparse spatial correspondence between 8-connected foreground components."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import min_weight_full_bipartite_matching

from evidenceguard.segmentation import CONNECTIVITY, Mask


@dataclass(frozen=True)
class Pair:
    reference: int
    reconstructed: int
    intersection: int
    iou: float


@dataclass(frozen=True)
class Matching:
    pairs: tuple[Pair, ...]
    missing: tuple[int, ...]
    false_positives: tuple[int, ...]
    splits: dict[int, list[int]]
    merges: dict[int, list[int]]
    precision: float | None
    recall: float | None
    f1: float


def match(reference: Mask, reconstructed: Mask, min_iou: float = 0.1) -> Matching:
    if reference.pixels.shape != reconstructed.pixels.shape:
        raise ValueError("Masks must share a coordinate grid")
    if isinstance(min_iou, bool) or not 0 < min_iou <= 1:
        raise ValueError("Minimum component IoU must be in (0, 1]")
    a, n = ndi.label(reference.pixels, structure=CONNECTIVITY)
    b, m = ndi.label(reconstructed.pixels, structure=CONNECTIVITY)
    area_a, area_b = np.bincount(a.ravel()), np.bincount(b.ravel())
    common = reference.pixels & reconstructed.pixels
    codes = a[common].astype(np.int64) * (m + 1) + b[common]
    unique, counts = np.unique(codes, return_counts=True)
    forward: dict[int, list[int]] = {}
    reverse: dict[int, list[int]] = {}
    candidates: dict[tuple[int, int], Pair] = {}
    for code, count in zip(unique, counts, strict=True):
        i, j = divmod(int(code), m + 1)
        forward.setdefault(i, []).append(j)
        reverse.setdefault(j, []).append(i)
        iou = float(count / (area_a[i] + area_b[j] - count))
        if iou >= min_iou:
            candidates[i, j] = Pair(i, j, int(count), iou)

    pairs: list[Pair] = []
    if candidates:
        # A private dummy column per row makes unmatched references possible.
        # Its cost dominates the total possible variation in real edge costs.
        rows = list(range(n))
        cols = list(range(m, m + n))
        costs = [float(2 * n + 1)] * n
        for (i, j), pair in candidates.items():
            rows.append(i - 1)
            cols.append(j - 1)
            costs.append(2.0 - pair.iou)
        graph = csr_matrix((costs, (rows, cols)), shape=(n, m + n))
        left, right = min_weight_full_bipartite_matching(graph)
        pairs = [candidates[int(i) + 1, int(j) + 1]
                 for i, j in zip(left, right, strict=True) if j < m]
    k = len(pairs)
    used_a = {p.reference for p in pairs}
    used_b = {p.reconstructed for p in pairs}
    return Matching(
        tuple(pairs), tuple(i for i in range(1, n + 1) if i not in used_a),
        tuple(j for j in range(1, m + 1) if j not in used_b),
        {i: ids for i, ids in forward.items() if len(ids) > 1},
        {j: ids for j, ids in reverse.items() if len(ids) > 1},
        k / m if m else None, k / n if n else None, 2 * k / (m + n) if m + n else 1.0,
    )
