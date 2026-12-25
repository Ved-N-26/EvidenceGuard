# Real-world validation on CrackForest

## Data and scope

This is an external road-pavement check of the unchanged Phase 6 protocol. It does not establish fitness for a particular manufacturing inspection task.

Source: [CrackForest Dataset, Limeng Cui](https://github.com/cuilimeng/CrackForest-dataset/tree/ed57c2d96754e6c7d105805cd29aeeb3a799f267). The authors restrict use to non-commercial research. They request attribution to Shi, Cui, Qi, Meng and Chen (2016), *Automatic road crack detection using random structured forests*, IEEE Transactions on Intelligent Transportation Systems 17(12), 3434-3445. The distribution of these results excludes the source images, masks, reconstructions and streams.

- Repository revision ed57c2d96754e6c7d105805cd29aeeb3a799f267. The master archive used here had SHA-256 e502a2a91a3cd8cab382bd22bfc6732756a4f398e4931ef4a0d2fc9e4cd4000f. GitHub archive packaging may vary. Cross-check individual JPEG and MATLAB hashes in originals.csv.
- The repository has 118 matching numeric image/NNN.jpg and groundTruth/NNN.mat pairs. Other images without matching labels were ignored. All images remained at 480 by 320, RGB, in the original JPEG encoding. Compression therefore recompresses already lossy inputs.
- Read groundTruth.Segmentation, not the boundary field. Following the class meanings described in [Improved Pixel-Level Pavement-Defect Segmentation Using a Deep Autoencoder, section 3.1](https://www.mdpi.com/1424-8220/20/9/2557), this experiment counts labels 2 and 4 as crack, including the thin crack class. Labels 1 and 3 are background, including enclosed pavement. This binary conversion is our evaluation choice. The paper also flags 042 as misregistered. It remains in the raw manifest for audit but is excluded from the primary original-image mean. Its crack pixels averaged 0.59 gray levels brighter than the five-pixel outer band. All twelve compression cases had darker marked pixels. This is a polarity check, not proof of perfect alignment.
- For a bounded CPU sweep, the compression subset used every tenth numeric ID from 001 through 111, selected before compression. The detector baseline includes the remaining labeled images. The systematic sample is not random, and ordering may correlate with scene conditions. The 12-image sweep cannot be extrapolated to all 118 images. No model training, threshold fitting, cropping or registration correction was performed.

## Original detector accuracy

All 118 source JPEGs had unique SHA-256 digests. The archive, manifest and working copies agreed byte for byte. The binary PNGs matched the chosen MATLAB label mapping pixel for pixel. Labels 3 and 4 appeared in 22 and 5 images respectively. Class meanings follow the cited secondary study, not a new expert relabeling.

| Original images | Mean mask IoU | Mean pixel Dice | Mean precision | Mean recall |
| --- | ---: | ---: | ---: | ---: |
| 117, excluding flagged pair 042 | 0.1061 | 0.1808 | 0.1413 | 0.6192 |
| All 118, sensitivity to pair 042 | 0.1053 | 0.1794 | 0.1402 | 0.6141 |
| 12 compression cases | 0.1338 | 0.2252 | 0.2099 | 0.6077 |

On the 117-image set, annotated cracks occupied 1.62% of pixels. The detector averaged 1,566 correct crack pixels, 930 missed pixels and 22,194 false foreground pixels per image. The median image IoU was 0.0816. The 12-case compression subset had higher initial IoU and precision than the larger set. These are exact-location measurements. They are sensitive to annotation thickness and include no spatial tolerance. Preserving detected components alone cannot correct this level of false detection.

## Main finding

Full-image JPEG at quality 75 had the smallest standard-profile output on each of the twelve cases in the expanded sweep. None of the four methods produced a standard-profile winner smaller than that image's existing JPEG. Mean source size was 29,715 bytes. Keeping the original was the smallest option for this objective on this sample.

All 48 expanded-grid standard winners exactly preserved their input's inferred mask. Consequently, every one retained the same IoU against the human labels as the original, averaging 0.1338. None of the 432 candidate trials met either profile when the ground-truth annotation directly replaced the original detector mask as reference. These findings distinguish reproducible detector output from correct crack detection.

### Matched preservation thresholds

Mean bytes per image for the smallest tested qualifying file, rounded to whole bytes. Every cell below includes the same twelve images. Retention profiles use the originally correct pixels of each class, not all annotated cracks.

| Expanded grid | Full JPEG | Uniform tiles | Static ROI | Adaptive |
| --- | ---: | ---: | ---: | ---: |
| Standard | 31,625 | 56,951 | 94,008 | 56,124 |
| Relaxed | 31,625 | 56,951 | 94,008 | 55,931 |
| 95% two-class retention | 31,347 | 56,673 | 56,140 | 55,931 |
| 99% two-class retention | 31,533 | 56,859 | 56,878 | 55,931 |

At standard limits, adaptive used 77.5% more bytes than full JPEG on the ratio of means. It used 1.45% fewer bytes than uniform tiles and 40.3% fewer than static ROI. Adaptive tied uniform on eight images and was smaller on four. Static ROI's mean reflects four large PNG-foreground selections. Mean SSIM was 0.9995 for full and uniform JPEG, 0.9836 for static ROI and 0.9815 for adaptive.

### Matched byte caps

Number of images whose budget-selected candidate passed all standard inferred constraints. Each denominator is 12. At 32 KiB, static ROI had just one fitting file and adaptive had none. Both JPEG methods fit all 12. There is no four-way paired comparison at that cap. From 64 KiB up, all methods had a fitting candidate for every image.

| Cap | Full JPEG | Uniform tiles | Static ROI | Adaptive |
| --- | ---: | ---: | ---: | ---: |
| 32 KiB | 7 | 0 | 0 | 0 |
| 64 KiB | 12 | 12 | 8 | 12 |
| 128 KiB | 12 | 12 | 9 | 12 |
| 256 KiB | 12 | 12 | 12 | 12 |
| 512 KiB | 12 | 12 | 12 | 12 |

At 64 KiB, the full JPEG, uniform tiled, static ROI and adaptive selections averaged 31,625, 56,951, 57,502 and 56,124 bytes. Their mean IoUs against annotations were 0.1338, 0.1338, 0.1316 and 0.1338. Higher agreement with the original detector is not evidence of better annotation accuracy.

### Sensitivity and audit

On the initial grid, full JPEG and uniform tiles each passed standard and relaxed on 0/12. Static ROI and adaptive passed both on 12/12. Standard means were 211,629 and 56,124 bytes for those two methods. Adding qualities 55 and 75 reversed the apparent full-image JPEG disadvantage. This is a post-hoc sensitivity analysis on the same images. Neither grid estimates performance on uncompressed capture data. The initial 288 candidates plus 144 additional candidates give 432 trials, not two independent studies. Each grid has 432 selection records including infeasible entries. The grids search differing numbers of variants per method and do not prove optimality.

The session was interrupted before four per-image batches wrote their final index. The four batches were rerun in fresh directories. All 37 existing intermediate JPEG or EGTC streams from those interrupted batches matched the replacements byte for byte. Partial trials were excluded. Every included file was checked for total stored bytes, SHA-256, decoded mask overlap, FP and FN counts and recorded preservation decisions. A separate check verified the selected candidates against the eligible pools, CSV/JSON agreement and SVG parsing for both grids.

## Method

The initial sweep used four methods and four starting qualities (5, 45, 85 and 100) at 64-pixel tiles. For each starting quality, the existing runner emits one full JPEG, one uniform tiled JPEG, two static ROI outputs (JPEG or PNG foreground) and two adaptive outputs (standard or relaxed generation settings). Each complete file is measured, including metadata. Both adaptive variants and both static variants enter the method pools. Variant counts and compute budgets differ. A repeated stream from distinct settings remains two measured trials. Four independent CPU processes worked on separate images. Timing fields are observations under contention.

The separate grid sensitivity check adds starting qualities 55 and 75 to all four methods. It was specified after inspecting the first adaptive trajectories. A start at 5 with foreground offset 20 and five increments of 10 can reach 75. The initial plain JPEG grid did not include that setting. A start at 55 permits static JPEG foreground quality 75 as well. The expanded search has 36 configurations per image, including all 24 original configurations. The sensitivity run is exploratory and retains the original outputs for comparison. No detector, controller, label or tolerance was changed. The JPEG quantization tables for all 12 originals match a Pillow quality-75 encoding. This check does not identify the original encoder or prove an exact quality setting. Recompressing JPEG at matching tables can give favorable results for particular quality levels.

1. Matched byte caps are 32, 64, 128, 256 and 512 KiB. The Phase 6 ranking maximizes the minimum of inferred mask IoU, skeleton Dice and component F1, then their sum, then favors smaller files and lexicographic candidate ID. The caps are ceilings. Slack records unused bytes. Ground truth does not select these winners.
2. The standard and relaxed threshold searches minimize complete file bytes under the existing preservation profiles. Both require no missing, extra, split or merged components, and zero Euler, component count and hole errors. Standard requires at least 0.98 mask IoU and skeleton Dice globally and per tile, length error at most 1 pixel and no endpoint or junction error. Relaxed uses 0.90, 8 pixels and 2 counts respectively. See RESEARCH.md for regional checks and matching. These tests compare reconstructed detections to original detections.
3. Separately compare the inferred masks on the original and decoded image directly with the binary ground truth, using exact pixels without dilation or a tolerance band. Record IoU, Dice, pixel precision and recall, false positives and misses. Component precision and recall are separate fields. Also apply both original profiles directly against the supplied annotations to check absolute agreement.
4. Additional annotation-based retention searches minimize tested bytes subject to retaining at least 95% or 99% of both the original true positives and original true negatives at their same locations. The two classes must qualify separately. A zero denominator is undefined and ineligible. These are post-hoc label-assisted evaluations, not operational encoders or absolute accuracy targets. Initially missed crack pixels do not enter the retention denominator. The encoders never receive annotations.
5. Report image-level means. The available columns average feasible cases separately for each method. Compare common columns for fair paired comparisons across all four methods. Empty intersections have blank means. No fit means no trial in the stated grid qualified. No interpolation or assumed global optimum is used.

## Reproduction

Run from the project root with the pinned Python dependencies installed. Use fresh destinations. The validation scripts do not change the engine or the API catalog. The first command downloads the authors' public data for non-commercial research. Skip the download if the original archive already exists.

```powershell
New-Item -ItemType Directory -Force data\cfd | Out-Null
curl.exe --fail --location "https://codeload.github.com/cuilimeng/CrackForest-dataset/zip/ed57c2d96754e6c7d105805cd29aeeb3a799f267" -o data\cfd\pinned.zip
$py = ".\.venv\Scripts\python.exe"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
& $py -m validation.cfd data\cfd\pinned.zip outputs\cfd-repeat --workers 4
& $py -m validation.report outputs\cfd-repeat outputs\cfd-repeat-results
& $py -m validation.sensitivity outputs\cfd-repeat --workers 4
& $py -m validation.report outputs\cfd-repeat outputs\cfd-expanded --extended
& $py -m validation.summary outputs\cfd-repeat-results outputs\cfd-expanded outputs\cfd-grid.svg
& $py -m pytest -q
```

When using the local archive, replace pinned.zip with original.zip. Python assertions must be enabled for the audit. Keep several GiB of disk space free for detailed intermediate reports. Each per-image directory in outputs/cfd contains the encoded trials and verification JSON. The compact report directory holds originals.csv, candidates.csv, selections.csv, summary.csv, results.json and the two standard Phase 6 SVG charts. Use image plus candidate as the trial key. The archive contains aggregate and tabular results only, with scripts and documentation.

## Reading the output

- originals.csv records every source ID, hashes, selection flag, baseline inclusion and original pixel scores. Read image as text to preserve leading zeros.
- candidates.csv records all measurements. The gt_ fields are pixel scores against the supplied annotations. Bare mask_iou and skeleton_dice compare inferred masks. annotation_vs_ fields include region measurements. pass_standard and pass_relaxed refer to inferred preservation. annotation_pass_ fields test the profiles against the annotation itself.
- selections.csv contains budget, threshold and retention comparisons. Each method keeps its own eligible count. A blank candidate means infeasible.
- summary.csv records available and common means for each method and target. Byte targets are integers. The terms retain95 and retain99 refer only to the additional two-class retention test.
