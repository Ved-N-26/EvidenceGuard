# Independent validation on DeepCrack

## Findings

The adaptive controller met the standard inferred preservation limits on 24/24 images. It produced a smaller file than the source JPEG on only one. That case, 11271-5, had zero overlap with the annotated crack before and after reconstruction. None of the 23 cases with any original true positives achieved both standard adaptive preservation and storage savings over the source.

The mean standard adaptive size was 259,157 bytes versus 179,109 source bytes, an increase of 44.69% on the ratio of means. The range was 88,634 to 380,883 bytes. On the earlier 24 CrackForest cases the adaptive mean was 54,143 bytes and all 24 passed at 64 KiB. Here no adaptive output fit 64 KiB. The earlier size advantage over uniform tiles cannot be generalized from these tests.

All 288 adaptive trials met the limits of their respective generation profiles. The selected standard winners included 22 files with PNG tiles, 23 with mixed tile settings and none composed only of PNG. Eleven reproduced the inferred mask exactly. Mean inferred mask IoU was 0.9996, mean SSIM was 0.9905 and mean IoU against human annotations was 0.3397, essentially unchanged from the source. No trial out of 864 passed either structural profile directly against the human annotations.

## Matched preservation thresholds

Each entry shows qualifying images out of 24 and mean complete bytes for those images only. Different coverage makes these means unsuitable for direct size comparisons.

| Method | Standard count | Standard bytes | Relaxed count | Relaxed bytes |
|---|---:|---:|---:|---:|
| Full JPEG | 2 | 197,248 | 10 | 194,669 |
| Uniform tiled JPEG | 2 | 231,783 | 10 | 229,199 |
| Static ROI | 20 | 256,837 | 24 | 218,339 |
| Adaptive | 24 | 259,157 | 24 | 214,591 |

On the 20 jointly qualifying standard cases, adaptive averaged 259,364 bytes versus 256,837 for static ROI. Adaptive was smaller eight times, tied once and larger eleven times. The four-way standard intersection contained only two images. On those, adaptive beat full JPEG once and lost once. On the relaxed profile all 24 qualified for both ROI methods, with adaptive smaller on 12, tied on two and larger on ten.

Mean bytes on identical four-way intersections follow. The two supplemental retention rows exclude 11271-5. Those targets are less restrictive about changes to the original mask and its topology.

| Target | Common images | JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|---:|
| Standard | 2 | 197,248 | 231,783 | 134,514 | 130,538 |
| Relaxed | 10 | 194,669 | 229,199 | 163,833 | 157,346 |
| Retention 95% | 23 | 28,302 | 62,715 | 53,242 | 220,387 |
| Retention 99% | 23 | 100,726 | 135,209 | 95,320 | 220,387 |

## Matched byte ceilings

The table follows the earlier benchmark ranking. Cells show standard passes among budget-selected winners, followed by the number of images with any fitting stream. Each method attempted 24 cases at every cap. A dash means no file fit.

| KiB | Full JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| 32 | 0/24 | - | - | - |
| 64 | 0/24 | 0/24 | 0/24 | - |
| 128 | 0/24 | 0/24 | 2/24 | 2/8 |
| 256 | 2/24 | 1/24 | 9/24 | 11/13 |
| 512 | 2/24 | 2/24 | 19/24 | 24/24 |

A second question is whether **any** tested stream met both the cap and standard profile. This differs only for static ROI at 256 and 512 KiB, with 10 and 20 qualifying cases respectively. The budget ranking optimizes three similarity scores and may overlook a passing stream with a lower score. The full four-way budget intersections contained 0, 0, 8, 13 and 24 images in ascending cap order.

## Verification

The full suite passed 230 tests after the runner and 231 after the paired summary. The audit reloaded and decoded all 864 streams, checked hashes and complete byte counts, recomputed pixel scores and profile decisions, and checked 288 adaptive histories against final tile plans. Selection reconstruction, CSV versus JSON consistency and SVG parsing passed. The 864 selection rows include unavailable results.


## Dataset and independence

The [DeepCrack authors](https://github.com/yhlleo/DeepCrack/tree/8202a60701068645c883ed68b95fd3f30914d90c) provide manually annotated test images and restrict use to non-commercial research and education. Credit Yahui Liu, Jian Yao, Xiaohu Lu, Renping Xie and Li Li, [DeepCrack: A Deep Hierarchical Feature Learning Architecture for Crack Segmentation](https://doi.org/10.1016/j.neucom.2019.01.036), Neurocomputing 338 (2019), 139-153. This validation uses their data only, with no neural network or pretrained weights.

The archive was pinned at revision 8202a60701068645c883ed68b95fd3f30914d90c. Its SHA-256 is ec3fc2bee3b71c2cc3c74739cbc51c97b77f78193d08ce3dda0e16d7d41bf585. All 237 test_img JPEGs paired with test_lab PNGs by stem. Every mask was single-channel and had both 0 (background) and 255 (crack). There were 190 landscape and 47 portrait RGB images at 544 by 384 or 384 by 544. No cropping, resampling, registration changes or new training were used. The test images were distinct by RGB hash. Neither JPEG hashes nor decoded RGB hashes matched the 118 CrackForest originals. This screen cannot exclude transformed images or similar views of the same scene.

Before scoring, we fixed 24 compression cases using lexicographically sorted test IDs at zero-based indices floor((2i+1)*237/48) for i from 0 through 23. The manifest marks these IDs. The subset includes 19 landscape and 5 portrait cases. All 237 test images contribute to original detector scores. Only the 24 selected cases contribute to compression results. Multiple filenames can come from the same larger scene. This systematic sample does not establish statistically independent scenes or dataset-wide compression performance.

## Original segmentation against annotations

Each image has equal weight. Precision counts an empty prediction as zero for the aggregate. The per-image CSV leaves undefined precision blank. Mean source bytes are the sizes of the original stored JPEGs.

| Group | IoU | Dice | Precision | Recall | Mean source bytes |
|---|---:|---:|---:|---:|---:|
| All 237 | 0.3139 | 0.4578 | 0.5461 | 0.4981 | 171,563 |
| Compression sample of 24 | 0.3397 | 0.4800 | 0.5629 | 0.4956 | 179,109 |

The original detector had no true-positive pixels on 11271-1, 11271-4, 11271-5 and 11271-6. One prediction was empty. Case 11271-5 remains in the compression sample. Neither supplemental retention target is defined there because the reference detector had no correctly detected crack pixels. The selection tables mark that case infeasible. It remains eligible for every inferred-mask check.

## Frozen experiment

The [prior controller study](ADAPTIVE_REFINEMENT.md) defines the same directional detector (low 1.15, high 3, minimum span 48 pixels) and median_repair_v1 controller. All image sizes, budgets, thresholds and search controls were held fixed for each method within this experiment. No algorithm or threshold was tuned on DeepCrack. The detector scale and tile upgrades are computed from the pixels of the current input and its reconstructions. Human annotations are only used for evaluation.

- Starting qualities were 5, 45, 55, 75, 85 and 100. Per starting quality we measured full-image JPEG, uniform tiled JPEG, static ROI with JPEG or PNG foreground, and adaptive encoding under standard and relaxed profiles. The two ROI methods each pool two variants. The adaptive policy may select intermediate qualities. These methods do not have equal computational cost. A duplicate stream produced by another configuration counts as a trial.
- Tile side was 64, ROI margin 8, component association IoU 0.1, with up to six revisions and PNG fallback. Only complete files count. EGTC includes its header, index, metadata and payloads. It is a custom tile container. No original-file passthrough participates in the four-method ranking. The original is an important storage reference because it trivially preserves its own detections.
- For each budget, choose the fitting stream maximizing the minimum of inferred mask IoU, skeleton Dice and component F1. Break ties by their sum, fewer bytes and candidate ID. Caps are ceilings. Report the fit count separately from standard passes.
- Threshold searches minimize complete bytes over candidates satisfying all checks. Both inferred profiles forbid topology and component-count errors, missing or extra components, splits and merges. Standard requires at least 0.98 mask IoU and skeleton Dice, length error at most one pixel and unchanged endpoint and junction counts. Relaxed uses 0.90, eight pixels and two counts. Regional and tile checks apply.
- Direct annotation checks replace the inferred source mask with the manual label. Supplemental retention requires at least 95% or 99% of both originally correct crack and background locations to remain correct. This metric can ignore originally missed cracks. It is not absolute annotation recall.
- The original sample JPEG quantization tables matched Pillow quality 100 in 19 cases and 94 in one, with four other tables. A table match does not identify the encoder. The previous CrackForest sample matched quality 75. Different content, resolution and source encoding prevent attributing cross-dataset changes to a single factor.

## Reproduction on Windows

Use the pinned environment and the original 118 CrackForest JPEGs for the exact-overlap check. The default path is outputs/cfd-ridges/inputs. Use --cfd with another folder of those originals if needed. Use a new output directory for a repeat run. Python assertions must be enabled.

~~~powershell
New-Item -ItemType Directory -Force data/deepcrack
curl.exe -fLsS "https://raw.githubusercontent.com/yhlleo/DeepCrack/8202a60701068645c883ed68b95fd3f30914d90c/dataset/DeepCrack.zip" -o data/deepcrack/DeepCrack.zip
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m validation.deepcrack data/deepcrack/DeepCrack.zip outputs/deepcrack --workers 4
.\.venv\Scripts\python.exe -m validation.deepcrack_summary outputs/deepcrack
~~~

The comparison CSV gives feasible counts and means over available selections. The expanded summary CSV includes four-way common counts and means. audit.json contains pairwise success intersections and sizes. The expanded directory includes CSV, JSON and SVG files. Inputs, annotations and encoded reconstructions stay out of the shareable package.
