"""Independent, fixed-parameter DeepCrack validation. No training split is used."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from evidenceguard.benchmark import export_csv
from evidenceguard.directional import segment_ridges
from evidenceguard.images import load_image
from evidenceguard.trials import digest
from validation import report
from validation.cfd import pixel_scores
from validation.compression_comparison import load, summarize
from validation.repair_comparison import audit_history, winners
from validation.revalidate import directional_protocol, run_case

REV = "8202a60701068645c883ed68b95fd3f30914d90c"
HASH = "ec3fc2bee3b71c2cc3c74739cbc51c97b77f78193d08ce3dda0e16d7d41bf585"


def sample(keys: list[str], count: int = 24) -> tuple[str, ...]:
    if not 0 < count <= len(keys) or len(set(keys)) != len(keys):
        raise ValueError("Require enough unique test IDs")
    ordered = sorted(keys)
    return tuple(ordered[(2*i+1)*len(keys)//(2*count)] for i in range(count))


def truth_mask(image: np.ndarray, label: np.ndarray) -> np.ndarray:
    if label.shape != image.shape[:2] or not np.array_equal(np.unique(label), [0, 255]):
        raise ValueError("Expected a matching binary crack mask with both classes")
    return label == 255


def prepare(archive: Path, root: Path, cfd: Path) -> list[dict]:
    if digest(archive) != HASH:
        raise ValueError("Unexpected DeepCrack archive")
    old = list(cfd.glob("*.jpg"))
    if len(old) != 118:
        raise ValueError("Expected 118 original CFD images for overlap screening")
    hashes = {digest(p) for p in old}
    rgb = {sha256(load_image(p).tobytes()).hexdigest() for p in old}
    inputs = root/"inputs"
    inputs.mkdir()
    records = []
    with ZipFile(archive) as z:
        keys = sorted(Path(s).stem for s in z.namelist() if s.startswith("test_img/") and s.endswith(".jpg"))
        labels = sorted(Path(s).stem for s in z.namelist() if s.startswith("test_lab/") and s.endswith(".png"))
        if keys != labels or len(keys) != 237:
            raise ValueError("Unexpected test pairs")
        chosen = sample(keys)
        for key in keys:
            src, lab = inputs/(key+".jpg"), inputs/(key+".png")
            src.write_bytes(z.read("test_img/"+src.name))
            lab.write_bytes(z.read("test_lab/"+lab.name))
            image = load_image(src)
            truth = truth_mask(image, load_image(lab))
            pixels = sha256(image.tobytes()).hexdigest()
            if digest(src) in hashes or pixels in rgb:
                raise ValueError("Exact CrackForest overlap: "+key)
            records.append(dict(image=key, selected=key in chosen, width=image.shape[1],
                                height=image.shape[0], source_bytes=src.stat().st_size,
                                jpeg_sha256=digest(src), mask_sha256=digest(lab), rgb_sha256=pixels,
                                **pixel_scores(truth, segment_ridges(image).pixels)))
    export_csv(root/"originals.csv", records)
    return records


def evaluate(args: tuple[Path, dict]) -> list[dict]:
    root, record = args
    key = record["image"]
    run_case((root, key), balanced=True)
    with directional_protocol(balanced=True):
        rows = report.audit(root, key, record, True)
    for row in rows:
        if row["method"] == "adaptive":
            if row["policy"] != "median_repair_v1":
                raise ValueError("Wrong controller")
            audit_history(root, row)
    print("Verified", key, len(rows), flush=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--cfd", type=Path, default=Path("outputs/cfd-ridges/inputs"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions for stream audits")
    root = args.root
    root.mkdir()
    (root/"extra").mkdir()
    records = prepare(args.archive, root, args.cfd)
    cases = [(root, r) for r in records if r["selected"]]
    print(len(records), "test pairs verified,", len(cases), "selected", flush=True)
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [r for result in pool.map(evaluate, cases) for r in result]
    provenance = dict(source="https://github.com/yhlleo/DeepCrack", revision=REV,
                      archive_sha256=HASH, split="test", foreground=[255], excluded_baseline=[],
                      license="Non-commercial research and educational purposes",
                      controller="median_repair_v1", sampling="24 lexicographic bin midpoints")
    with directional_protocol(balanced=True):
        report.write_tables(root/"expanded", records, rows, True,
                            tuple(r["image"] for _, r in cases), provenance)
    result = load(root/"expanded")
    export_csv(root/"comparison.csv", summarize("DeepCrack", result))
    export_csv(root/"adaptive-winners.csv", winners("DeepCrack", result))


if __name__ == "__main__":
    main()
