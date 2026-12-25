"""Global median compensation for the directional detector's adaptive controller."""
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from evidenceguard.images import Pixels
from evidenceguard.segmentation import Binary
from evidenceguard.tiles import Box, decode_tile, encode_tile


def residual(image: Pixels) -> np.ndarray:
    gray = np.asarray(Image.fromarray(image).convert("L"), dtype=np.float32)
    return np.abs(ndi.gaussian_filter(gray, 4) - ndi.gaussian_filter(gray, .85))


def scale(values: np.ndarray) -> float:
    return max(2., float(np.median(values)) * 1.4826)


def anchor(original: Pixels, boxes: list[Box], start: int, roi: int, step: int, ceiling: int) -> int:
    """Estimate a low-distortion upgrade from at most four sampled tiles."""
    if start == ceiling:
        return start
    samples = [boxes[i] for i in np.linspace(0, len(boxes)-1, min(4, len(boxes)), dtype=int)]
    levels = set(range(start + max(5, step), ceiling, max(5, step))) | {roi, ceiling}

    def cost(q: int) -> tuple[float, int, int]:
        error, size = 0., 0
        for box in samples:
            tile = original[box.slices]
            data = encode_tile(tile, q)
            decoded = decode_tile(data, box, 1 if original.ndim == 2 else 3, False)
            # The directional detector operates on luminance.
            a = np.asarray(Image.fromarray(tile).convert("L"), dtype=np.float32)
            b = np.asarray(Image.fromarray(decoded).convert("L"), dtype=np.float32)
            error += float(np.square(a - b).sum())
            size += len(data)
        return error, size, q

    return min((q for q in levels if q > start), key=cost)


def contributions(reference: np.ndarray, current: np.ndarray, boxes: list[Box]) -> list[int]:
    """Signed excess pixel counts at the original median, per tile."""
    threshold = np.median(reference)
    delta = (current <= threshold).astype(np.int8) - (reference <= threshold)
    return [int(delta[b.slices].sum()) for b in boxes]


def balance(counts: list[int], eligible: set[int]) -> list[int]:
    """Prefer the fewest large corrections, then reduce the remaining rank error."""
    drift = sum(counts)
    selected = []
    for i in sorted(eligible, key=lambda i: (-abs(counts[i]), i)):
        if abs(drift - counts[i]) < abs(drift):
            selected.append(i)
            drift -= counts[i]
    return selected


@dataclass
class MedianRepair:
    reference: np.ndarray
    quality: int
    roi: set[int]

    def propose(self, boxes: list[Box], plan: list[int | None], original: Pixels,
                rebuilt: Pixels, mismatch: Binary, iteration: int, last: bool,
                fallback: bool, step: int, ceiling: int) -> dict[int, tuple[int | None, str]]:
        current = residual(rebuilt)
        shifted = scale(current) != scale(self.reference)
        changed = original != rebuilt
        if changed.ndim == 3:
            changed = changed.any(axis=2)
        available = {i for i, b in enumerate(boxes) if plan[i] is not None
                     and (fallback or plan[i] < ceiling) and changed[b.slices].any()}
        # Gaussian background sigma 4 has a 16-pixel support radius.
        near = ndi.maximum_filter(mismatch, 33) & changed
        direct = {i for i in available if near[boxes[i].slices].any()}
        if last and fallback:
            return {i: (None, "global_fallback" if shifted else "local_fallback")
                    for i in sorted(available if shifted else direct)}
        updates: dict[int, tuple[int | None, str]] = {}
        pending = {i for i in available if plan[i] < self.quality}
        if pending:
            local = pending & (direct | self.roi)
            for i in sorted(local):
                updates[i] = (self.quality, "ridge_support")
            if shifted:
                counts = contributions(self.reference, current, boxes)
                for i in local:
                    counts[i] = 0
                # Predict rank correction, then check the actual decoded stream.
                background = pending - local
                # A lower intermediate quality can offset signed median errors
                # without upgrading all background tiles to the anchor.
                mid = self.quality - 2 * step
                if iteration == 0 and background and mid > max(plan[i] for i in background):
                    trial = rebuilt.copy()
                    for i in background:
                        box = boxes[i]
                        payload = encode_tile(original[box.slices], mid)
                        trial[box.slices] = decode_tile(payload, box, 1 if original.ndim == 2 else 3, False)
                    alternate = contributions(self.reference, residual(trial), boxes)
                    drift = sum(counts)
                    for i in sorted(background, key=lambda j: (-abs(counts[j]-alternate[j]), j)):
                        proposed = drift - counts[i] + alternate[i]
                        if abs(proposed) < abs(drift):
                            updates[i] = (mid, "median_offset")
                            counts[i], drift = alternate[i], proposed
                chosen = balance(counts, background)
                if iteration >= 2 or (iteration == 1 and not chosen and not local):
                    chosen = sorted(background)
                for i in chosen:
                    updates[i] = (self.quality, "median_repair")
            if updates:
                return updates
        for i in sorted(direct):
            old = plan[i]
            assert old is not None
            updates[i] = (min(old + step, ceiling) if old < ceiling else None, "local")
        if shifted and not updates:
            counts = contributions(self.reference, current, boxes)
            for i in balance(counts, available) or sorted(available):
                old = plan[i]
                assert old is not None
                updates[i] = (min(old + step, ceiling) if old < ceiling else None, "median_repair")
        return updates
