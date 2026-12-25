"""Fixed Phase 6 comparisons. Select only complete measured outputs."""

from evidenceguard.policy import Limits

METHODS = ("jpeg", "uniform", "static", "adaptive")
PROFILES = {"standard": Limits(), "relaxed": Limits(0.90, 0.90, 8, 2, 2, 0)}
QUALITIES = (5, 20, 35, 45, 55, 65, 75, 85, 95, 100)
CAPS = (6000, 9000, 16000, 32000)


def _rank(row: dict) -> tuple:
    scores = row["mask_iou"], row["skeleton_dice"], row["component_f1"]
    return -min(scores), -sum(scores), row["total_bytes"], row["candidate"]


def selections(rows: list[dict], caps: tuple[int, ...]) -> list[dict]:
    """Compare inside each image. Unavailable points retain a row with no winner."""
    if not caps or any(type(c) is not int or c <= 0 for c in caps):
        raise ValueError("Supply positive integer caps in bytes")
    results = []
    for image in sorted({r["image"] for r in rows}):
        for method in METHODS:
            pool = [r for r in rows if r["image"] == image and r["method"] == method]
            for cap in sorted(set(caps)):
                eligible = [r for r in pool if r["total_bytes"] <= cap]
                winner = min(eligible, key=_rank, default=None)
                results.append(dict(image=image, method=method, mode="budget", cap=cap,
                                    profile=None, eligible=len(eligible), feasible=bool(winner),
                                    slack=cap - winner["total_bytes"] if winner else None,
                                    **_point(winner)))
            for profile in PROFILES:
                eligible = [r for r in pool if r["pass_" + profile]]
                winner = min(eligible, key=lambda r: (r["total_bytes"], _rank(r)), default=None)
                results.append(dict(image=image, method=method, mode="threshold", cap=None,
                                    profile=profile, eligible=len(eligible), feasible=bool(winner),
                                    slack=None, **_point(winner)))
    return results


def _point(row: dict | None) -> dict:
    keys = ("candidate", "total_bytes", "mask_iou", "skeleton_dice", "component_f1",
            "pass_standard", "pass_relaxed", "psnr_db", "ssim", "encode_seconds")
    return {key: row[key] if row else None for key in keys}
