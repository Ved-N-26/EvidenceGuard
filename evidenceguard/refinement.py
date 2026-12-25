"""Bounded local JPEG refinement with verification after every EGTC revision."""

from dataclasses import asdict, dataclass
import math
from time import perf_counter

from evidenceguard.container import decode, encode, inspect, replace_tiles
from evidenceguard.directional import RidgeSettings, segment_ridges
from evidenceguard.median_repair import MedianRepair, anchor, residual, scale
from evidenceguard.images import Pixels, validate
from evidenceguard.importance import importance
from evidenceguard.metrics import fidelity
from evidenceguard.policy import Limits, targets, violations
from evidenceguard.segmentation import Settings, segment
from evidenceguard.structural import compare_masks
from evidenceguard.tiles import grid


@dataclass(frozen=True)
class Controls:
    tile_size: int = 64
    quality: int = 45
    roi_quality: int = 65
    margin: int = 8
    step: int = 10
    ceiling: int = 95
    max_iterations: int = 6
    fallback: bool = True
    min_iou: float = 0.1

    def __post_init__(self) -> None:
        integers = (self.tile_size, self.quality, self.roi_quality, self.margin, self.step,
                    self.ceiling, self.max_iterations)
        if any(type(v) is not int for v in integers) or type(self.fallback) is not bool:
            raise ValueError("Use integer controls and boolean fallback")
        if not 1 <= self.quality <= self.roi_quality <= self.ceiling <= 100:
            raise ValueError("Require 1 <= quality <= roi_quality <= ceiling <= 100")
        if not (1 <= self.step <= 100 and 0 <= self.max_iterations <= 100):
            raise ValueError("Step must be 1..100 and max_iterations 0..100")
        if not (1 <= self.tile_size <= 65500 and 0 <= self.margin <= 65500):
            raise ValueError("Invalid tile size or margin")
        if type(self.min_iou) not in (int, float) or not 0 < self.min_iou <= 1:
            raise ValueError("Component association IoU must be in (0, 1]")


def refine(original: Pixels, controls: Controls = Controls(), limits: Limits = Limits(),
           settings: Settings = Settings()) -> tuple[bytes, dict]:
    return _refine(original, controls, limits, settings, False)


def refine_balanced(original: Pixels, controls: Controls = Controls(), limits: Limits = Limits(),
                    settings: RidgeSettings = RidgeSettings()) -> tuple[bytes, dict]:
    """Verify a low-cost starting stream before spending bytes on directional repairs."""
    return _refine(original, controls, limits, settings, True)


def _refine(original: Pixels, controls: Controls, limits: Limits,
            settings: Settings | RidgeSettings, balanced: bool) -> tuple[bytes, dict]:
    start = perf_counter()
    validate(original)
    h, w = original.shape[:2]
    boxes = list(grid(w, h, controls.tile_size))
    detect = segment_ridges if balanced else segment
    before = detect(original, settings)
    weights = importance(before, controls.margin)
    plan: list[int | None] = [controls.roi_quality if weights[b.slices].any() else controls.quality
                              for b in boxes]
    repair = None
    if balanced:
        roi = {i for i, b in enumerate(boxes) if weights[b.slices].any()}
        plan = [controls.quality] * len(boxes)
        reference = residual(original)
    del weights
    data = encode(original, controls.tile_size, plan)
    initial = plan.copy()
    history = []
    changes = []
    for iteration in range(controls.max_iterations + 1):
        rebuilt = decode(data)
        after = detect(rebuilt, settings)
        report = compare_masks(before, after, controls.tile_size, controls.min_iou)
        failed = violations(report, limits)
        history.append(dict(iteration=iteration, total_bytes=len(data), changes=changes,
                            metrics=report["global"], violations=failed))
        if balanced:
            history[-1].update(original_scale=scale(reference), decoded_scale=scale(residual(rebuilt)))
        if not failed:
            reason = "constraints_met"
            break
        if iteration == controls.max_iterations:
            reason = "iteration_limit"
            break
        if balanced:
            if repair is None:
                q = anchor(original, boxes, controls.quality, controls.roi_quality,
                           controls.step, controls.ceiling)
                repair = MedianRepair(reference, q, roi)
            proposals = repair.propose(boxes, plan, original, rebuilt, before.pixels ^ after.pixels,
                                       iteration, iteration + 1 == controls.max_iterations,
                                       controls.fallback, controls.step, controls.ceiling)
            if not proposals:
                reason = "no_eligible_tiles"
                break
            changes = [dict(tile=i, reason=kind, previous=plan[i], quality=new)
                       for i, (new, kind) in proposals.items()]
            revisions = {i: value[0] for i, value in proposals.items()}
            data = replace_tiles(data, original, revisions)
            for i, quality in revisions.items():
                plan[i] = quality
            continue
        available = {i for i, q in enumerate(plan)
                     if q is not None and (q < controls.ceiling or controls.fallback)}
        direct, neighbors = targets(report, failed, boxes, available,
                                    before.pixels ^ after.pixels, original, rebuilt, settings.radius)
        if not direct and not neighbors:
            reason = "no_eligible_tiles"
            break
        updates: dict[int, int | None] = {}
        changes = []
        for kind, indices in (("direct", direct), ("neighbor", neighbors)):
            for i in indices:
                old = plan[i]
                assert old is not None
                last = iteration + 1 == controls.max_iterations
                use_png = controls.fallback and (old == controls.ceiling or last)
                new = None if use_png else min(old + controls.step, controls.ceiling)
                updates[i] = new
                plan[i] = new
                changes.append(dict(tile=i, reason=kind, previous=old, quality=new))
        data = replace_tiles(data, original, updates)

    psnr, ssim = fidelity(original, rebuilt)
    result = dict(constraints_met=not failed, stop_reason=reason, iterations=iteration,
                  unmet=failed, controls=asdict(controls), limits=asdict(limits),
                  segmentation=asdict(settings), initial_qualities=initial,
                  final_qualities=plan, history=history, verification=report,
                  accounting=asdict(inspect(data).accounting),
                  psnr_db="Infinity" if math.isinf(psnr) else psnr, ssim=ssim,
                  elapsed_seconds=perf_counter() - start)
    if balanced:
        result["controls"]["policy"] = "median_repair_v1"
        result["controls"]["anchor"] = repair.quality if repair else None
    return data, result
