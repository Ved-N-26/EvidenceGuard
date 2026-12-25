import json

import pytest
from PIL import Image

from evidenceguard.refine import main, run
from evidenceguard.verify import verify


@pytest.mark.parametrize("fallback", [True, False])
def test_cli(crack, tmp_path, monkeypatch, capsys, fallback):
    source = tmp_path / "source.png"
    Image.fromarray(crack).save(source)
    before = source.read_bytes()
    output = tmp_path / "new"
    args = ["refine", str(source), str(output), "--quality", "5", "--roi-quality", "5",
            "--tile-size", "32", "--max-iterations", "1", "--min-mask-iou", "1"]
    if fallback:
        monkeypatch.setattr("sys.argv", args)
        main()
    else:
        monkeypatch.setattr("sys.argv", args + ["--no-fallback"])
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 3
    summary = json.loads(capsys.readouterr().out)
    report = json.loads((output / "report.json").read_text())
    file = output / "result.egtc"
    assert report["constraints_met"] is summary["constraints_met"] is fallback
    assert bool(report["unmet"]) != fallback
    assert summary["total_bytes"] == file.stat().st_size == report["history"][-1]["total_bytes"]
    assert report["raw_to_egtc_ratio"] == crack.nbytes / file.stat().st_size
    assert report["source_to_egtc_ratio"] == len(before) / file.stat().st_size
    check = verify(source, file)
    assert report["verification"] == json.loads(json.dumps(check["comparisons"]["preservation"]))
    assert report["ssim"] == check["ssim"]
    assert report["psnr_db"] == check["psnr_db"]
    assert source.read_bytes() == before
    with pytest.raises(FileExistsError):
        run(source, output)


def test_invalid_controls(tmp_path, monkeypatch):
    output = tmp_path / "bad"
    monkeypatch.setattr("sys.argv", ["refine", "x", str(output), "--step", "0"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert not output.exists()
