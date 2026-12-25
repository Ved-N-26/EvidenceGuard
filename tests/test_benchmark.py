import csv
import json
from pathlib import Path

import pytest
from PIL import Image

from evidenceguard.benchmark import main, run


def test_batch_cli(tmp_path, monkeypatch):
    paths = [tmp_path / f"{i}.png" for i in range(2)]
    for i, path in enumerate(paths):
        Image.new("L", (12, 12), 128 + i).save(path)
    output = tmp_path / "report"
    monkeypatch.setattr("sys.argv", ["benchmark", str(output), "--images", *map(str, paths),
                                     "--qualities", "65", "65", "--caps", "1", "10000"])
    main()
    result = json.loads((output / "results.json").read_text())
    assert len(result["inputs"]) == 2
    assert not result["metadata"]["synthetic"]
    assert len(result["candidates"]) == 12
    assert len(result["selections"]) == 32
    for mode in ("threshold", "budget"):
        assert (output / (mode + ".svg")).is_file()
    for name in ("candidates", "selections"):
        with (output / (name + ".csv")).open(newline="") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == len(result[name])
        for row, item in zip(rows, result[name], strict=True):
            assert row["candidate"] == (item["candidate"] or "")
            assert row["total_bytes"] == str(item["total_bytes"] or "")
    with pytest.raises(FileExistsError):
        run(output)


@pytest.mark.parametrize("kw", [dict(qualities=(0,)), dict(side=-1), dict(caps=()),
                                dict(labels=[Path("x")]), dict(sources=[])])
def test_invalid_parameters(tmp_path, kw):
    output = tmp_path / "run"
    with pytest.raises(ValueError):
        run(output, **kw)
    assert not output.exists()
