"""Offline cross-check of real, browser-exported workspace and batch artifacts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from evidenceguard.benchmark import export_csv
from evidenceguard.container import decode, inspect
from evidenceguard.directional import segment_ridges
from evidenceguard.fingerprint import fingerprint
from evidenceguard.images import load_image
from evidenceguard.importance import importance
from evidenceguard.policy import violations
from evidenceguard.protocol import METHODS, PROFILES, selections
from evidenceguard.trials import digest, _metrics
from evidenceguard.verify import verify
from validation.cfd import pixel_scores
from validation.final_lab import fixtures
from validation.revalidate import Experiment

SETTINGS = dict(detector="directional",low=1.15,high=3.,min_span=48)


def read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf8"))


def verify_files(src: Path, lab: Path, file: Path, saved: dict) -> dict:
    fresh = verify(src, file, annotation=lab, settings=Experiment())
    assert saved["settings"] == SETTINGS
    for k in ("comparisons","psnr_db","ssim","shape_rc"):
        assert saved[k] == json.loads(json.dumps(fresh[k])), (file,k)
    return fresh["comparisons"]


def check_case(args: tuple[Path,dict,str,list[dict]]) -> list[dict]:
    root, case, alias, trials = args
    src, label = map(Path,case["paths"])
    key = case["key"]
    original = load_image(src)
    truth = load_image(label) == 255
    before = segment_ridges(original)
    gt = pixel_scores(truth,before.pixels)
    weights = importance(before,8)
    rows = []
    for method, variant in zip(METHODS,("full","grid","jpeg","standard"),strict=True):
        folder = root/key/method
        file = folder/("result.jpg" if method=="jpeg" else "result.egtc")
        run = read(folder/"run.json")
        size = file.stat().st_size
        assert run["summary"]["encoded_bytes"] == size and run["summary"]["sha256"] == digest(file)
        assert run["request"]["settings"] == SETTINGS
        report = read(folder/"report.json")
        check = read(folder/"verification.json")
        comparisons = verify_files(src,label,file,check)
        measured = comparisons["preservation"]
        if method=="jpeg":
            reconstructed=load_image(file)
            assert report["jpeg_bytes"]==size
        else:
            payload=file.read_bytes()
            reconstructed=decode(payload)
            counts=asdict(inspect(payload).accounting)
            assert all(report.get("accounting",report)[k]==v for k,v in counts.items())
        if method=="adaptive":
            assert report["verification"]==check["comparisons"]["preservation"]
            assert report["constraints_met"]== (not violations(measured,PROFILES["standard"]))
            assert report["controls"]["policy"]=="verified_compaction_v1"
        np.testing.assert_array_equal(reconstructed,load_image(folder/"reconstruction.png"))
        np.testing.assert_array_equal(before.pixels,load_image(folder/"mask.png")==255)
        np.testing.assert_array_equal(weights,np.load(folder/"importance.npy",allow_pickle=False))
        np.testing.assert_array_equal(np.rint(weights*255).astype(np.uint8),load_image(folder/"importance.png"))
        features=read(folder/"features.json")
        assert features["segmentation"]==SETTINGS
        assert features["fingerprint"]==json.loads(json.dumps(asdict(fingerprint(before))))
        scores=pixel_scores(truth,segment_ridges(reconstructed).pixels)
        assert scores["gt_iou"]==comparisons["annotation_vs_reconstruction"]["global"]["mask"]["iou"]
        equivalent=next(r for r in trials if r["method"]==method and r["variant"]==variant and r["quality"]==45)
        assert file.read_bytes()==(root/"batch"/equivalent["path"]).read_bytes()
        rows.append(dict(dataset=case["dataset"],image=key,batch_id=alias,method=method,source_bytes=src.stat().st_size,
                         total_bytes=size,sha256=digest(file),original_gt_iou=gt["gt_iou"],**scores,
                         psnr_db=check["psnr_db"],ssim=check["ssim"],**_metrics(measured),
                         **{"pass_"+k:not violations(measured,p) for k,p in PROFILES.items()}))
    for row in trials:
        path=root/"batch"/row["path"]
        assert path.stat().st_size==row["total_bytes"]==sum(row[k+"_bytes"] for k in ("header","index","jpeg","png"))
        assert digest(path)==row["sha256"] and row["annotated"] and row["detector"]=="directional"
        detail=read(path.with_suffix(".json"))
        comparisons=verify_files(src,label,path,detail["verification"])
        if row["method"]!="jpeg":
            assert all(row[k]==v for k,v in asdict(inspect(path.read_bytes()).accounting).items())
        for name,c in comparisons.items():
            prefix="" if name=="preservation" else name+"_"
            assert all(row[prefix+k]==v for k,v in _metrics(c).items())
        for k,p in PROFILES.items():
            assert row["pass_"+k]==(not violations(comparisons["preservation"],p))
            row["annotation_pass_"+k]=not violations(comparisons["annotation_vs_reconstruction"],p)
        assert row["ssim"]==detail["verification"]["ssim"] and row["psnr_db"]==detail["verification"]["psnr_db"]
    print("Verified",key,len(rows),len(trials),flush=True)
    return rows


def main(root: Path) -> None:
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cases=fixtures()
    assert read(root/"cases.json")==cases
    batch=root/"batch"
    d=read(batch/"results.json")
    assert d["metadata"]["adaptive_policy"]=="verified_compaction_v1"
    assert d["metadata"]["segmentation"]==SETTINGS
    assert d["metadata"]["qualities"]==[5,45,55,75,85,100]
    assert d["metadata"]["caps"]==[32768,65536,131072,262144,524288]
    assert len(d["candidates"])==216 and len(d["selections"])==168
    for table in ("candidates","selections"):
        with (batch/(table+".csv")).open(newline="",encoding="utf8") as stream:
            actual=list(csv.DictReader(stream))
        assert actual==[{k:"" if v is None else str(v) for k,v in r.items()} for r in d[table]]
    assert d["selections"]==selections(d["candidates"],tuple(d["metadata"]["caps"]))
    for mode in ("budget","threshold"):
        svg=ElementTree.parse(batch/(mode+".svg"))
        text=" ".join(svg.getroot().itertext())
        assert all(i["image"] in text for i in d["inputs"])
    tasks=[]
    for case in cases:
        original=next(i for i in d["inputs"] if i["sha256"]==case["hashes"][0])
        assert original["annotation_sha256"]==case["hashes"][1]
        alias=original["image"]
        trials=[r for r in d["candidates"] if r["image"]==alias]
        assert len(trials)==36
        tasks.append((root,case,alias,trials))
    with ProcessPoolExecutor(3) as pool:
        rows=[r for results in pool.map(check_case,tasks) for r in results]
    export_csv(root/"workspace.csv",rows)
    print("Checked all 240 streams and 168 selections")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    main(parser.parse_args().root)
