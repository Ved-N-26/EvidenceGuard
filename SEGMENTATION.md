# Directional crack segmentation on CrackForest

The new detector reduced false-positive pixels by 91.01% on the 58 images reserved for evaluation. IoU increased on all 58. The number of false-positive pixels fell on 50. Recall fell on 19, with the largest loss on 082 (66.41% to 26.43%). Neither detector should be assumed to find every critical crack.

## Reproduce in PowerShell

Use the existing environment and the pinned, unmodified [CrackForest archive](https://github.com/cuilimeng/CrackForest-dataset/archive/ed57c2d96754e6c7d105805cd29aeeb3a799f267.zip) at data/cfd/original.zip. The authors limit the dataset to non-commercial research. See [VALIDATION.md](VALIDATION.md) for attribution, acquisition and annotation conventions.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m validation.segmentation data/cfd/original.zip outputs/cfd-segmentation
~~~

The second command writes development.csv (40 settings), paired.csv (234 rows with source hashes and pixel counts) and summary.json (split means and counts). Running it again replaces those reports. The archive is read only. The detector is available directly in Python.

~~~python
from pathlib import Path
from evidenceguard.images import load_image
from evidenceguard.directional import segment_ridges

mask = segment_ridges(load_image(Path("surface.jpg")))
~~~

The Phase 2 black top-hat detector remains the default for existing experiments. This experiment only compares segmentation on original images. There are no new compression or topology results.

## Method and selection

The detector smooths grayscale intensities with a Gaussian of sigma 0.85 pixels. At eight orientations it compares an 11-sample center line with the darker of two parallel strips four pixels away. This favors valleys over single edges. The best positive contrast contributes 75% and a local darkness residual (sigma 4 background minus smoothed intensity) contributes 25%. Divide by the larger of 2 and 1.4826 times the median absolute residual to accommodate texture. Keep 8-connected responses at least 1.15 with a seed of at least 3 and a bounding box at least 48 pixels wide or tall. Both methods output inferred masks.

We split by ID before tuning this detector. The 59 odd IDs were used for development. The 58 even IDs excluding misaligned 042 were held out from parameter selection. The earlier baseline study already examined this dataset. This is an internal holdout without scene grouping or independent acquisition. All images are 480 by 320. Ground truth uses MATLAB labels 2 and 4 as foreground, with exact pixel correspondence and no dilation.

The first sweep crossed low thresholds 0.6/0.9/1.2/1.5, high thresholds 2/3/4 and spans 16/32. After seeing these development scores we chose a 65% mean recall floor and explored lows 1.1/1.15/1.2/1.25, highs 2.5/3 and spans 48/64. We screened all 40 settings and selected the highest mean IoU among those meeting the recall floor. The selected setting scored 0.3763 IoU and 0.6525 recall on development. The runner verifies selection before scoring even IDs.

## Measurements

Each image has equal weight. FP is mean incorrectly labeled background pixels per image. Relative FP reduction uses the ratio of summed counts. Empty predictions on positive images score zero macro precision. The directional detector made no empty predictions.

| Group | Detector | FP | Precision | Recall | IoU | Dice |
|---|---|---:|---:|---:|---:|---:|
| Test (58) | Baseline | 21378.79 | 0.1527 | 0.6267 | 0.1163 | 0.1937 |
| Test (58) | Directional | 1921.53 | 0.4739 | 0.6775 | 0.3819 | 0.5407 |
| All eligible (117) | Baseline | 22193.68 | 0.1413 | 0.6192 | 0.1061 | 0.1808 |
| All eligible (117) | Directional | 1864.09 | 0.4792 | 0.6649 | 0.3791 | 0.5373 |

The 117-image figures include development cases. Original JPEG and annotation hashes and baseline TP, FP and FN matched the prior validation for all 117. The test suite passed 216 tests after the detector and 218 after the validation runner.

Fixed pixel widths and minimum span can reject short, fragmented, wide or faint cracks. Long dark markings may still pass. Mean test precision remains below 50%. The results do not establish industrial reliability or preservation after compression.

