"""Encode, inspect or reconstruct a local EvidenceGuard tiled container."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np
from PIL import Image

from evidenceguard.baselines.tiled import static_roi, uniform
from evidenceguard.container import MAX_BYTES, VERSION, decode, inspect
from evidenceguard.images import load_image


def quality(value: str) -> int | None:
    if value.lower() == "png":
        return None
    number = int(value)
    if not 1 <= number <= 100:
        raise ValueError("Use quality 1..100 or png")
    return number


def read_container(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Container exceeds 256 MiB")
    return data


def summary(data: bytes) -> dict[str, object]:
    d = inspect(data)
    return dict(format="EGTC", version=VERSION, width=d.width, height=d.height,
                channels=d.channels, tile_size=d.side, **asdict(d.accounting))


def compress(source: Path, output: Path, side: int, background: str,
             importance: Path | None, roi_quality: str | None) -> dict[str, object]:
    if output.suffix.lower() != ".egtc":
        raise ValueError("Use .egtc for the custom container")
    if (importance is None) != (roi_quality is None):
        raise ValueError("Specify --importance and --roi-quality together")
    pixels = load_image(source)
    q = quality(background)
    if importance is not None and roi_quality is not None:
        with importance.open("rb") as stream:
            weights = np.load(stream, allow_pickle=False, mmap_mode=None)
            if not isinstance(weights, np.ndarray):
                weights.close()
                raise ValueError("Expected a single .npy array")
        data = static_roi(pixels, side, weights, q, quality(roi_quality))
    else:
        data = uniform(pixels, side, q)
    report = summary(data)
    with output.open("xb") as stream:
        stream.write(data)
    size = output.stat().st_size
    if size != len(data):
        raise OSError("File size differs from serialized EGTC size")
    source_size = source.stat().st_size
    report.update(source_bytes=source_size, raw_bytes=pixels.nbytes,
                  source_to_egtc_ratio=source_size / size,
                  raw_to_egtc_ratio=pixels.nbytes / size,
                  quality=background, roi_quality=roi_quality,
                  importance=str(importance) if importance else None)
    return report


def reconstruct(source: Path, output: Path) -> None:
    if output.suffix.lower() != ".png":
        raise ValueError("Use .png to save the reconstruction")
    pixels = decode(read_container(source))
    with output.open("xb") as stream:
        Image.fromarray(pixels).save(stream, format="PNG")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    enc = commands.add_parser("encode")
    dec = commands.add_parser("decode")
    info = commands.add_parser("inspect")
    for command in (enc, dec, info):
        command.add_argument("source", type=Path)
    for command in (enc, dec):
        command.add_argument("output", type=Path)
    enc.add_argument("--tile-size", type=int, default=64)
    enc.add_argument("--quality", default="75", help="1..100 or png")
    enc.add_argument("--importance", type=Path, help="Phase 2 importance.npy")
    enc.add_argument("--roi-quality", help="1..100 or png")
    args = parser.parse_args()
    try:
        if args.command == "encode":
            report = compress(args.source, args.output, args.tile_size, args.quality,
                              args.importance, args.roi_quality)
        elif args.command == "inspect":
            report = summary(read_container(args.source))
        else:
            reconstruct(args.source, args.output)
            print(args.output)
            return
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, EOFError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
