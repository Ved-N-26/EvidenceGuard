"""Refine local tile qualities and save the last verified EGTC with its history."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from evidenceguard.directional import RidgeSettings
from evidenceguard.efficiency import refine_efficient
from evidenceguard.images import load_image
from evidenceguard.policy import Limits
from evidenceguard.refinement import Controls, refine
from evidenceguard.segmentation import Settings


def run(source: Path, output: Path, controls: Controls = Controls(), limits: Limits = Limits(),
        settings: Settings | RidgeSettings = Settings()) -> dict:
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    original = load_image(source)
    if isinstance(settings, RidgeSettings):
        data, report = refine_efficient(original, controls, limits, settings)
    else:
        data, report = refine(original, controls, limits, settings)
    report.update(source=str(source), source_bytes=source.stat().st_size,
                  source_to_egtc_ratio=source.stat().st_size / len(data),
                  raw_to_egtc_ratio=original.nbytes / len(data))
    body = json.dumps(report, indent=2, allow_nan=False)
    output.mkdir()
    artifact = output / "result.egtc"
    with artifact.open("xb") as stream:
        stream.write(data)
    if artifact.stat().st_size != report["accounting"]["total_bytes"]:
        raise OSError("EGTC file length differs from verified bytes")
    with (output / "report.json").open("x", encoding="utf-8") as stream:
        stream.write(body)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New directory under an existing parent")
    for title, defaults in (("Refinement", Controls()), ("Preservation", Limits()),
                            ("Segmentation", Settings())):
        group = parser.add_argument_group(title)
        for name, value in asdict(defaults).items():
            flag = "--" + name.replace("_", "-")
            if isinstance(value, bool):
                group.add_argument(flag, action=argparse.BooleanOptionalAction, default=value,
                                   help="Allow local PNG fallback")
            else:
                group.add_argument(flag, type=type(value), default=value,
                                   help=name.replace("_", " "))
    args = parser.parse_args()
    try:
        controls = Controls(**{k: vars(args)[k] for k in asdict(Controls())})
        limits = Limits(**{k: vars(args)[k] for k in asdict(Limits())})
        settings = Settings(**{k: vars(args)[k] for k in asdict(Settings())})
        report = run(args.source, args.output, controls, limits, settings)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(dict(constraints_met=report["constraints_met"],
                          stop_reason=report["stop_reason"], iterations=report["iterations"],
                          total_bytes=report["accounting"]["total_bytes"],
                          report=str(args.output / "report.json")), indent=2))
    if not report["constraints_met"]:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
