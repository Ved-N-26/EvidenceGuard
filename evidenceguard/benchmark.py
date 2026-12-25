"""Batch measurement, constrained selection and offline exports for Phase 6."""

import argparse
import csv
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path
import platform

from PIL import features

from evidenceguard.directional import RidgeSettings
from evidenceguard.figures import chart
from evidenceguard.fixtures import fixtures
from evidenceguard.protocol import CAPS, PROFILES, QUALITIES, selections
from evidenceguard.segmentation import Settings
from evidenceguard.trials import digest, measure


def export_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(output: Path, sources: list[Path] | None = None, labels: list[Path] | None = None,
        qualities: tuple[int, ...] = QUALITIES, caps: tuple[int, ...] = CAPS, side: int = 64, *,
        settings: Settings | RidgeSettings = Settings()) -> dict:
    if not qualities or any(type(q) is not int or not 1 <= q <= 100 for q in qualities):
        raise ValueError("Supply JPEG qualities 1..100")
    if type(side) is not int or not 1 <= side <= 65500:
        raise ValueError("Invalid tile size")
    selections([], caps)
    if labels is not None and (not sources or len(labels) != len(sources)):
        raise ValueError("Supply one aligned label per source, in the same order")
    if sources == []:
        raise ValueError("No input files")
    caps = tuple(sorted(set(caps)))
    qualities = tuple(sorted(set(qualities)))
    output.mkdir()
    if sources is None:
        samples = fixtures(output / "inputs")
    else:
        samples = [(s, labels[i] if labels else None) for i, s in enumerate(sources)]
    metadata = dict(python=platform.python_version(), platform=platform.platform(),
                    packages={p: version(p) for p in ("numpy", "scipy", "scikit-image", "pillow")},
                    jpeg=features.version("libjpeg_turbo"), tile_size=side, margin=8,
                    segmentation=asdict(settings),
                    adaptive_policy='verified_compaction_v1' if isinstance(settings, RidgeSettings) else 'classic', min_component_iou=0.1,
                    profiles={k: asdict(v) for k, v in PROFILES.items()}, caps=caps,
                    qualities=qualities, synthetic=sources is None,
                    code_sha256={str(p.relative_to(Path(__file__).parent)): digest(p)
                                 for p in sorted(Path(__file__).parent.rglob("*.py"))})
    rows = []
    inputs = []
    for i, (src, label) in enumerate(samples, 1):
        image = src.stem if sources is None else f"image-{i:03}"
        inputs.append(dict(image=image, source=str(src), sha256=digest(src), bytes=src.stat().st_size,
                           annotation=str(label) if label else None,
                           annotation_sha256=digest(label) if label else None))
        rows.extend(measure(src, label, output / image, qualities, side, settings=settings))
        if digest(src) != inputs[-1]["sha256"] or (label and digest(label) != inputs[-1]["annotation_sha256"]):
            raise ValueError("Input changed during measurement")
    points = selections(rows, caps)
    result = dict(metadata=metadata, inputs=inputs, candidates=rows, selections=points)
    export_csv(output / "candidates.csv", rows)
    export_csv(output / "selections.csv", points)
    for mode in ("budget", "threshold"):
        chart(points, mode, output / (mode + ".svg"))
    with (output / "results.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory under an existing parent")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--synthetic", action="store_true")
    group.add_argument("--images", nargs="+", type=Path)
    parser.add_argument("--labels", nargs="+", type=Path)
    parser.add_argument("--qualities", nargs="+", type=int, default=QUALITIES)
    parser.add_argument("--caps", nargs="+", type=int, default=CAPS)
    parser.add_argument("--tile-size", type=int, default=64)
    args = parser.parse_args()
    try:
        result = run(args.output, args.images, args.labels, tuple(args.qualities),
                     tuple(args.caps), args.tile_size)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"{len(result['candidates'])} candidates and {len(result['selections'])} comparisons")
    print(args.output / "results.json")


if __name__ == "__main__":
    main()
