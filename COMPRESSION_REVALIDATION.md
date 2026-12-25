# Compression revalidation with directional crack masks

## Findings

Full JPEG was the smallest standard-qualified method on each of the 24 cases in the expanded search. No standard winner was smaller than its source JPEG. Keeping these already compressed originals preserves the detector input at lower or equal storage cost.

On the original 12 images the detector's mean annotation IoU rose from 0.1338 to 0.4000. On the held-out 12 it was 0.4007. Full JPEG and uniform standard winners exactly preserved those inferred masks. **Zero of 864 directional trials met either profile directly against annotations.** The standard targets change with the inferred structures even though tolerances stay fixed.

## Threshold results

Mean complete bytes per qualifying image, rounded. Parentheses show coverage when below 12/12. The last two columns restrict the comparison to cases where every method qualified for the standard profile.

| Method | Previous standard | Directional standard | Held-out standard | Directional common 6 | Held-out common 9 |
|---|---:|---:|---:|---:|---:|
| Full JPEG | 31,625 | 31,625 | 32,607 | 32,011 | 32,138 |
| Uniform | 56,951 | 56,951 | 57,929 | 57,339 | 57,459 |
| Static ROI | 94,008 | 131,263 | 125,233 | 114,558 | 122,384 |
| Adaptive | 56,124 | 100,538 (6/12) | 104,847 (9/12) | 100,538 | 104,847 |

For the same six adaptive successes, the previous mean was 56,793 bytes, a paired increase of 77.0%. Static ROI grew 39.6% on all 12. All 24 static and all 15 adaptive directional standard winners used PNG tiles. Previously 4 of 12 static and 1 of 12 adaptive winners used PNG. Full and uniform JPEG streams matched historical hashes at all six starting qualities.

| Profile and sample | Full JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| Relaxed previous | 31,625 | 56,951 | 94,008 | 55,931 |
| Relaxed directional | 31,625 | 56,951 | 106,496 | 81,258 (10/12) |
| Relaxed held-out | 32,607 | 57,929 | 114,040 | 101,903 |
| 95% retention previous | 31,347 | 56,673 | 56,140 | 55,931 |
| 95% retention directional | 20,088 | 45,402 | 49,069 | 88,943 |
| 95% retention held-out | 21,172 | 46,488 | 51,539 | 99,137 |
| 99% retention previous | 31,533 | 56,859 | 56,878 | 55,931 |
| 99% retention directional | 27,542 | 52,863 | 56,287 | 88,943 |
| 99% retention held-out | 28,142 | 53,463 | 51,539 | 99,137 |

Grid sensitivity was substantial. In the original four-quality grid the previous standard pass counts were 0, 0, 12 and 12 in table order. Directional counts were 1, 1, 7 and 6. The two added qualities brought the first three methods to full coverage. The finite search cannot establish an optimum over every quality or policy.


## Budget results

Cells show **standard passes / images with a fitting file** out of 12. A zero denominator means no fit. All grids below include Q55 and Q75. At 32 KiB there is no common four-way comparison. The 256 and 512 KiB counts coincide.

| Cohort and cap | Full JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| Previous 32 KiB | 7/12 | 0/12 | 0/1 | 0/0 |
| Directional 32 KiB | 7/12 | 0/12 | 0/3 | 0/0 |
| Held-out 32 KiB | 6/12 | 0/12 | 0/1 | 0/0 |
| Previous 64 KiB | 12/12 | 12/12 | 8/12 | 12/12 |
| Directional 64 KiB | 12/12 | 12/12 | 0/12 | 0/5 |
| Held-out 64 KiB | 12/12 | 11/12 | 0/12 | 0/0 |
| Previous 128 KiB | 12/12 | 12/12 | 9/12 | 12/12 |
| Directional 128 KiB | 12/12 | 12/12 | 8/12 | 5/11 |
| Held-out 128 KiB | 12/12 | 12/12 | 8/12 | 8/11 |
| Previous 256 and 512 KiB | 12/12 | 12/12 | 12/12 | 12/12 |
| Directional 256 and 512 KiB | 12/12 | 12/12 | 12/12 | 6/12 |
| Held-out 256 and 512 KiB | 12/12 | 12/12 | 12/12 | 9/12 |

The 64 KiB limit accommodated five adaptive files on the original cases, but none passed. The held-out run had no adaptive file that small. Increasing the cap to 512 KiB could not resolve the remaining structural failures in the tested pool.

## Failure analysis

For the directional detector, the 72 standard-generated adaptive trials on the original cohort ended with 12 successes, 30 iteration limits and 30 stops with no eligible tiles. Held-out counts were 16, 32 and 24. The threshold search also considers streams generated under relaxed limits, so these trial counts differ from image-level coverage.

For each of the six original cases without a standard adaptive winner, we inspected the standard-generated final output with highest inferred mask IoU. The failing IDs were 011, 021, 031, 061, 081 and 101. At 53 of 54 differing mask pixels, the entire centered 33 by 33 RGB neighborhood was unchanged. In 061 a single differing pixel remained, with a failed length check despite mask IoU above 0.999. The image-wide texture scale changed in all six. Global normalization and connected-component filtering can transmit changes beyond the controller's local search. This is a plausible explanation, not an isolation of either cause. No control parameters were retuned.

To reproduce the residual check after the benchmark, run the following command.

~~~powershell
.\.venv\Scripts\python.exe -m validation.residuals outputs/cfd-ridges
~~~

## Scope and controls

The comparison replays [the earlier experiment](VALIDATION.md) on the original 12 CrackForest JPEGs (001, 011, ..., 111). These odd IDs were in the detector development set. The second sample uses every tenth ID from 008 through 118, twelve even IDs outside development. Both lists were fixed before encoding. The second sample checks performance on images held out from detector selection. It has no previous compression run for paired comparison. Both samples come from the same pavement dataset. They do not cover manufacturing defects.

The original [CrackForest release](https://github.com/cuilimeng/CrackForest-dataset/tree/ed57c2d96754e6c7d105805cd29aeeb3a799f267) is restricted to non-commercial research. See VALIDATION.md for attribution, the 042 exclusion and mask conversion. The binary reference uses MATLAB classes 2 and 4. No annotations enter the encoders, feedback loop or inferred-mask selection. All source images remain unchanged.

The offline runner binds the [directional detector](SEGMENTATION.md) for original masks, static importance, adaptive initialization and feedback, independent verification and final decoded-stream audit. Low and high responses are 1.15 and 3 with minimum span 48. The recorded radius 5 preserves the original controller's neighbor search distance of 10 pixels. It is not a ridge filter setting. All bindings are scoped to offline processes. No codec, detector, application default or stopping policy changed.

- Each image gets full JPEG, uniform EGTC, static ROI EGTC with JPEG or PNG foreground, and adaptive EGTC generated under each of two profiles. Each method pools its final outputs. The two ROI methods have twice the number of configurations. Timing includes CPU contention.
- Tile side 64, ROI margin 8, foreground offset 20 bounded by the quality ceiling, feedback increments 10, six iterations maximum, lossless fallback enabled. Only complete final files count, including headers, indexes, payload and metadata. Unsuccessful outputs remain in the tables.
- The original grid uses starting qualities 5, 45, 85 and 100. The expanded grid adds 55 and 75 for every method. It includes the original grid. Each 12-image expanded cohort contributes 432 candidate trials, including any byte-identical streams from different settings.
- Each cap is a ceiling. Within it the selection maximizes the minimum of mask IoU, skeleton Dice and component F1, then their sum, then favors fewer bytes and candidate ID. A budget winner can fail the structural profile even if it fits. Reports record both feasibility and preservation.
- Threshold searches select the smallest passing candidate per method and image. Both inferred profiles require no unmatched components, splits, merges or topology errors. Standard requires mask IoU and skeleton Dice at least 0.98 globally and per tile, length error at most 1 pixel and unchanged endpoint and junction counts. Relaxed uses 0.90, 8 pixels and 2 counts. Regional checks still apply.
- The supplemental annotation searches require retaining at least 95% or 99% of both correctly detected crack pixels and correctly classified background pixels at their original locations. The sets change with the detector. Absolute annotation IoU and direct structural checks are separate. Passing the inferred profile alone does not demonstrate annotation accuracy.

## Reproduction from the workspace root

Use the pinned archive and prior outputs/cfd-initial and outputs/cfd-expanded reports described in VALIDATION.md. Use a fresh output directory for each run. Four CPU workers process independent images. Keep Python assertions enabled.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m validation.revalidate data/cfd/original.zip outputs/cfd-ridges
.\.venv\Scripts\python.exe -m validation.compression_comparison outputs outputs/cfd-ridges
~~~

The initial, expanded and held-out subdirectories contain CSV, JSON and SVG reports. The shared originals manifest's selected field denotes membership in the historical 12-image cohort. Use metadata.images in each results.json for that run's actual cases. The paired CSVs record directional minus historical bytes only for jointly feasible selections. In comparison.csv the means cover feasible outputs per method and common counts images shared by all four. Do not compare unpaired means as size savings.

## Verification

The suite passed 220 tests after the runner, 221 after the paired comparison and 222 in 37.31 seconds after the residual diagnostic. Both 432-trial cohorts were decoded and audited. The initial report reuses 288 of the first cohort's trials. CSV and JSON tables matched, selections were recomputed, and SVG files parsed. The original image, mask and annotation hashes matched the earlier run. All 117 eligible detector confusion counts matched the segmentation study.
