"""Run one full-frame JPEG experiment."""

import argparse
import json
import math
from pathlib import Path
from time import perf_counter

from PIL import features

from evidenceguard.baselines.jpeg import decode_jpeg, encode_jpeg
from evidenceguard.images import load_image
from evidenceguard.metrics import fidelity


def run(source: Path, output: Path, quality: int) -> dict[str, int | float | str | None]:
    if output.suffix.lower() not in (".jpg", ".jpeg"):
        raise ValueError("Use a .jpg or .jpeg output")
    start = perf_counter()
    reference = load_image(source)
    source_bytes = source.stat().st_size
    payload = encode_jpeg(reference, quality)
    decoded = decode_jpeg(payload)
    psnr, ssim = fidelity(reference, decoded)

    # Exclusive creation protects inputs, aliases and earlier experiments.
    with output.open("xb") as stream:
        stream.write(payload)
    size = output.stat().st_size
    if size != len(payload):
        raise OSError("Output length differs from the encoded JPEG")
    return {
        "codec": "JPEG", "libjpeg_turbo": features.version("libjpeg_turbo"),
        "quality": quality, "width": reference.shape[1], "height": reference.shape[0],
        "mode": "RGB" if reference.ndim == 3 else "L",
        "source_bytes": source_bytes, "raw_bytes": reference.nbytes,
        "jpeg_bytes": size, "source_to_jpeg_ratio": source_bytes / size,
        "raw_to_jpeg_ratio": reference.nbytes / size,
        "psnr_db": "Infinity" if math.isinf(psnr) else psnr,
        "ssim": ssim, "elapsed_seconds": perf_counter() - start,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New JPEG in an existing directory")
    parser.add_argument("-q", "--quality", type=int, default=75)
    args = parser.parse_args()
    try:
        report = run(args.source, args.output, args.quality)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
