"""Bounded, verified reduction of an adaptive EGTC stream."""
from dataclasses import asdict
from io import BytesIO
import math
from time import perf_counter

import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter

from evidenceguard.container import _assemble, decode, inspect
from evidenceguard.directional import RidgeSettings, segment_ridges
from evidenceguard.images import Pixels
from evidenceguard.metrics import fidelity
from evidenceguard.policy import Limits, violations
from evidenceguard.protocol import PROFILES
from evidenceguard.refinement import Controls, refine_balanced
from evidenceguard.structural import compare_masks
from evidenceguard.tiles import decode_tile


def _jpeg(tile: Pixels, quality: int) -> bytes:
    stream = BytesIO()
    Image.fromarray(tile).save(stream, "JPEG", quality=quality, subsampling=0,
                               optimize=True, progressive=False)
    return stream.getvalue()


def compact(original: Pixels, data: bytes, controls: Controls, limits: Limits,
            settings: RidgeSettings, probes: int = 10) -> tuple[bytes, dict]:
    """Retain the input on failure. No labels or stored detector scales are used."""
    if type(probes) is not int or not 0 <= probes <= 32:
        raise ValueError("Expected 0..32 JPEG replacement probes")
    directory = inspect(data)
    entries = directory.entries
    boxes = [e.box for e in entries]
    rebuilt = decode(data)
    if rebuilt.shape != original.shape or directory.side != controls.tile_size:
        raise ValueError("Geometry mismatch")
    before = segment_ridges(original, settings)

    def check(pixels: Pixels) -> tuple[np.ndarray, dict]:
        mask = segment_ridges(pixels, settings)
        return mask.pixels, compare_masks(before, mask, directory.side, controls.min_iou)

    last_mask, report = check(rebuilt)
    guard = [limits] + [p for p in PROFILES.values() if p != limits and not violations(report, p)]
    stats = dict(input_bytes=len(data), input_png=directory.accounting.png_tiles,
                 entropy_saved=0, probes=[], protected=[asdict(p) for p in guard])
    if violations(report, limits):
        return data, stats
    payloads = [data[e.offset:e.offset+e.size] for e in entries]
    choices: dict[int, bytes] = {}
    for i, e in enumerate(entries):
        candidate = _jpeg(original[e.box.slices], e.quality or controls.ceiling)
        if len(candidate) >= e.size:
            continue
        if e.quality is None:
            choices[i] = candidate
        elif np.array_equal(decode_tile(candidate, e.box, directory.channels, False), rebuilt[e.box.slices]):
            payloads[i] = candidate

    def pack(indices: set[int]) -> bytes:
        return _assemble(directory.width, directory.height, directory.channels, directory.side,
                         boxes, [controls.ceiling if i in indices else e.quality for i, e in enumerate(entries)],
                         [choices[i] if i in indices else raw for i, raw in enumerate(payloads)])

    accepted: set[int] = set()
    best = pack(accepted)
    if not np.array_equal(decode(best), rebuilt):
        raise ValueError("Entropy optimization changed pixels")
    stats["entropy_saved"] = len(data) - len(best)
    pending = [set(choices)] if choices else []
    while pending and len(stats["probes"]) < probes:
        group = pending.pop(0)
        trial = pack(accepted | group)
        trial_mask, comparison = check(decode(trial))
        valid = all(not violations(comparison, p) for p in guard)
        stats["probes"].append(dict(tiles=sorted(group), total_bytes=len(trial), accepted=valid))
        if valid:
            accepted.update(group)
            best, last_mask = trial, trial_mask
        elif len(group) > 1:
            # Split by observed mask changes, favoring high savings away from them.
            impact = maximum_filter(trial_mask ^ last_mask, size=9)
            def priority(i: int) -> tuple[int, int, int]:
                return (int(impact[boxes[i].slices].sum()), len(choices[i])-entries[i].size, i)
            ordered = sorted(group, key=priority)
            cut = sum(priority(i)[0] == 0 for i in ordered)
            if cut in (0, len(group)):
                cut = len(group)//2
            pending.extend((set(ordered[:cut]), set(ordered[cut:])))
            pending.sort(key=lambda g: min(priority(i) for i in g))
    return best, stats


def refine_efficient(original: Pixels, controls: Controls = Controls(), limits: Limits = Limits(),
                     settings: RidgeSettings = RidgeSettings(), probes: int = 10) -> tuple[bytes, dict]:
    """Run the unchanged controller and a separately bounded byte-reduction pass."""
    start = perf_counter()
    data, result = refine_balanced(original, controls, limits, settings)
    final, stats = compact(original, data, controls, limits, settings, probes)
    rebuilt = decode(final)
    comparison = compare_masks(segment_ridges(original, settings), segment_ridges(rebuilt, settings),
                               controls.tile_size, controls.min_iou)
    failed = violations(comparison, limits)
    if failed != result["unmet"]:
        raise ValueError("Final preservation decision changed")
    psnr, ssim = fidelity(original, rebuilt)
    directory = inspect(final)
    result["controls"].update(policy="verified_compaction_v1", compaction=stats)
    result.update(verification=comparison, accounting=asdict(directory.accounting),
                  final_qualities=[e.quality for e in directory.entries],
                  psnr_db="Infinity" if math.isinf(psnr) else psnr, ssim=ssim,
                  elapsed_seconds=perf_counter()-start)
    return final, result
