"""Additional quality-grid sensitivity run. Keep the first sweep intact."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from validation.cfd import IDS
from evidenceguard.trials import measure

EXTRA = (55, 75)


def supplement(args: tuple[Path, str]) -> None:
    root, image = args
    src = root/"inputs"/(image+".jpg")
    out = root/"extra"/image
    rows = list(measure(src, src.with_suffix(".png"), out, EXTRA, 64))
    for row in rows:
        row["path"] = "extra/" + row["path"]
    with (out/"rows.json").open("x") as stream:
        json.dump(rows, stream, allow_nan=False)
    print(image, len(rows), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    (args.root/"extra").mkdir()
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(supplement, [(args.root,i) for i in IDS]))
