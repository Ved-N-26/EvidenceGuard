"""Run the original CFD protocol with directional masks in isolated CLI processes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

from evidenceguard import refinement, trials, verify
from evidenceguard.directional import RidgeSettings, segment_ridges
from evidenceguard.segmentation import Settings
from validation import cfd, report, sensitivity

HELD_OUT = tuple(f"{i:03}" for i in range(8, 119, 10))


@dataclass(frozen=True)
class Experiment(RidgeSettings):
    detector: str = "directional"
    # Keep the original controller's neighborhood search unchanged.
    radius: int = Settings().radius


@contextmanager
def directional_protocol(balanced: bool = False) -> Iterator[None]:
    """Bind only the offline experiment, including independent re-verification."""
    with ExitStack() as stack:
        for module in (cfd, report, trials, refinement, verify):
            stack.enter_context(patch.object(module, "segment", segment_ridges))
        if balanced:
            stack.enter_context(patch.object(trials, "refine", refinement.refine_balanced))
        for name in ("refine", "verify"):
            function = partial(getattr(trials, name), settings=Experiment())
            stack.enter_context(patch.object(trials, name, function))
        stack.enter_context(patch.object(report, "Settings", Experiment))
        yield


def run_case(args: tuple[Path, str], balanced: bool = False) -> None:
    with directional_protocol(balanced):
        cfd.sweep(args)
        sensitivity.supplement(args)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--balanced", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions for stream audits")
    root = args.root
    root.mkdir()
    (root/"extra").mkdir()
    with directional_protocol():
        cfd.prepare(args.archive, root)
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(partial(run_case, balanced=args.balanced), [(root, key) for key in cfd.IDS + HELD_OUT]))
    with directional_protocol():
        report.report(root, root/"initial")
        report.report(root, root/"expanded", True)
        with patch.object(report, "IDS", HELD_OUT):
            report.report(root, root/"held-out", True)


if __name__ == "__main__":
    main()
