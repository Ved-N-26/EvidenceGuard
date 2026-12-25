# Adaptive refinement with global normalization

## Main result

All nine previously failing images recovered under the standard inferred-mask profile. Coverage rose from 15/24 to 24/24, including 24/24 at the 64 KiB ceiling. On the 15 jointly qualifying images, every new adaptive winner was smaller. Mean size fell from 103,124 to 53,238 bytes (48.37% on the ratio of means). The nine recovered cases have no qualifying previous byte count and do not enter this calculation.

Across all 24 images, the improved controller averaged 54,143 bytes, 5.74% below uniform tiled JPEG at 57,440 bytes. Eighteen selected files used mixed tile qualities and beat uniform. Six were byte-identical to the selected uniform streams. No adaptive standard winner used PNG. Full-image JPEG remained smaller on every image (32,116 bytes on average). No adaptive standard winner was smaller than its source JPEG.

## Matched thresholds

The following tables use both expanded grids. Values are mean complete bytes for the smallest passing stream per image, rounded to the nearest byte. All current cells have 12/12 qualifying images. A and B denote the original and second cohorts, respectively.

| Sample and threshold | Full JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| A standard | 31,625 | 56,951 | 131,263 | 54,399 |
| B standard | 32,607 | 57,929 | 125,233 | 53,887 |
| A relaxed | 31,625 | 56,951 | 106,496 | 52,795 |
| B relaxed | 32,607 | 57,929 | 114,040 | 53,177 |
| A 95% retention | 20,088 | 45,402 | 49,069 | 52,795 |
| B 95% retention | 21,172 | 46,488 | 51,539 | 53,177 |
| A 99% retention | 27,542 | 52,863 | 56,287 | 52,795 |
| B 99% retention | 28,142 | 53,463 | 51,539 | 53,177 |

Only the following matched images enter the controller-to-controller size comparisons.

| Profile | Previous passes | Current passes | Previous paired bytes | Current paired bytes | Reduction |
|---|---:|---:|---:|---:|---:|
| A standard | 6 | 12 | 100,538 | 53,623 | 46.66% |
| B standard | 9 | 12 | 104,847 | 52,982 | 49.47% |
| A relaxed | 10 | 12 | 81,258 | 51,012 | 37.22% |
| B relaxed | 12 | 12 | 101,903 | 53,177 | 47.82% |

## Matched budgets

Standard passes among the budget winners, each out of 24 images. The five limits are exact powers-of-two byte caps expressed in KiB. At 32 KiB no adaptive output fit. Static ROI fit four cases, with zero standard passes. Both JPEG methods fit all 24. From 64 KiB every current method had a fitting file on every image.

| KiB | Full JPEG | Uniform | Static ROI | Previous adaptive | Current adaptive |
|---|---:|---:|---:|---:|---:|
| 32 | 13 | 0 | 0 | 0 | 0 |
| 64 | 24 | 23 | 0 | 0 | 24 |
| 128 | 24 | 24 | 16 | 13 | 24 |
| 256 | 24 | 24 | 24 | 15 | 24 |
| 512 | 24 | 24 | 24 | 15 | 24 |

## Interpretation and verification

- The 288 adaptive trials all met their respective generation limits, up from 75/288. PNG appeared in 79 final trials, down from 270. This includes costly fallback cases. The selected standard winners were entirely JPEG tiles. At starting Q45 all 24 images selected Q75 from the luminance probes. The original four-quality grid also reached standard coverage of 12/12 in A. Its adaptive policy can reach Q75 internally, whereas the four-quality JPEG baselines cannot. The expanded comparisons include Q75 for everyone.
- The standard winners averaged inferred mask IoU of 0.99965 in A and 0.99989 in B. Exact mask reproduction occurred on 14/24. Mean SSIM was 0.9637 and 0.9514. Mean IoU against human annotations was 0.4000 and 0.4006. None of the 864 trials met either structural profile directly against annotations. Detector preservation still leaves substantial segmentation errors.
- The new controller changes initialization, quality selection, global compensation and fallback together. The measured gains apply to the combined policy. We did not isolate the causal effect of any single change. The previously examined JPEG pavement samples favor requantization at similar quality. These measurements do not demonstrate superiority to standard JPEG or generalization to new surfaces.
- The comparison verified source records, all 576 nonadaptive candidate measurements except timing (including hashes), CSV/JSON consistency, recomputed selections and parsed SVGs. All 288 adaptive histories were checked against actual final tile plans, revision bounds, stored sizes and independent violation reports. The audit decoded all 864 files. The initial grid repeats 288 of those measurements. The final Python test run passed 228 tests.


## Scope and reproducibility

This experiment changes only adaptive encoding. The detector, tile format, three comparison codecs, structural thresholds and independent verification remain unchanged. The existing black top-hat workflow and earlier directional experiment remain available. For the improved directional controller, call evidenceguard.refinement.refine_balanced on an RGB or grayscale uint8 array. No API or frontend behavior changed.

Use the non-commercial research [CrackForest release](https://github.com/cuilimeng/CrackForest-dataset/tree/ed57c2d96754e6c7d105805cd29aeeb3a799f267) and the prior directional reports from [compression revalidation](COMPRESSION_REVALIDATION.md). See [dataset notes](VALIDATION.md) for attribution and the conversion of labels 2 and 4 to foreground. Keep assertions enabled. Use fresh output paths for reruns.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m validation.revalidate data/cfd/original.zip outputs/cfd-balanced --balanced --workers 4
.\.venv\Scripts\python.exe -m validation.repair_comparison outputs/cfd-ridges outputs/cfd-balanced
~~~

The expanded set repeats 001, 011, ..., 111. The second set (held-out in the files) repeats 008, 018, ..., 118. These even IDs were originally held out from detector tuning. Both groups have been examined in prior experiments and neither is an unseen external test for this policy. Pilot checks used 011, 021 and 061. The samples have 12 images each at 480 by 320 pixels. No annotation enters the encoding or refinement decision.

## Why local repair could stop early

The detector divides ridge contrast by a robust image-wide scale. Recompressing distant texture can change the median even when the pixels near a crack are exact. Prior failed outputs had 53 of 54 differing mask pixels within unchanged 33 by 33 neighborhoods on the first cohort. The connected-component filter also couples distant pixels. This diagnostic alone cannot isolate the two effects.

## Controller

1. Encode uniform tiles at the requested base quality and verify the complete decoded image. Stop immediately if it passes. This avoids spending bytes on foreground tiles that already pass. A uniform winner is identified explicitly.
2. For failed streams, sample up to four evenly spaced row-major tiles from the original. Probe higher JPEG qualities on the configured step grid (spacing at least five), the ROI quality and the ceiling. Minimize decoded luminance squared error, then sample bytes and quality. This chooses an upgrade quality without reading source quantization tables. The choice may favor the original encoding quality of already-compressed JPEGs.
3. Prioritize the inferred ROI with its margin and changed pixels within 16 pixels of mask differences. For background tiles, count how many absolute residuals cross the source median in each direction. Try an intermediate quality two steps below the selected upgrade when it is above the current level. Greedily offset the signed imbalance. Upgrade further tiles when their estimated contribution moves the count closer to its source value.
4. Verify by decoding and **recomputing normalization on the reconstruction**. The source median only guides encoding. No scale or annotation is supplied to the verifier or added to the container. The rank model approximates tile interactions near seams, so every failed proposal receives another measured check. Persistent drift can expand repair to all remaining lower-quality tiles. Subsequent local increases and lossless upgrades are bounded by the original controls. In the final allowed revision, a remaining global shift can require lossless replacement of all changed tiles if fallback is enabled.
5. Keep the first passing stream or explicitly report unmet limits. Accepted revisions only increase tile quality or switch to PNG. The iteration cap counts full reconstruction revisions. Sample encodes and intermediate tile probes cost CPU time but are not transmitted. The objective is stored bytes, with no claim of faster encoding.

## Protocol

Each starting quality yields full JPEG, uniform tiled JPEG, two static ROI variants and two adaptive profiles. The four-quality grid (5, 45, 85, 100) is a subset of the expanded grid adding 55 and 75. Both expanded cohorts together have 864 candidate trials, including repeated streams. The policy may choose intermediate qualities internally, so starting grids do not restrict feedback to those qualities. All methods use their earlier search budgets. The adaptive runs allow six revisions, 64-pixel tiles and an 8-pixel ROI margin.

For thresholds, minimize complete stored bytes over passing candidates. Both profiles require exact component counts and topology, with no unmatched, split or merged components. Standard uses mask IoU and skeleton Dice at least 0.98, length error at most one pixel and unchanged endpoints and junctions. Relaxed uses 0.90, eight pixels and two counts. The verifier includes regional and tile checks. Supplemental 95% and 99% retention requires retaining both originally correct crack and background pixels at their original positions. It does not assess all annotated cracks.

For byte caps, maximize the minimum of inferred mask IoU, skeleton Dice and component F1, then their sum, then prefer fewer bytes and candidate ID. A fitting candidate can still fail the standard profile. All EGTC headers, indexes, metadata and payloads count. Each method pools its own generation variants. Timing reflects concurrent CPU work.

## Files

Each cohort folder includes results.json, CSV tables and budget and threshold SVGs. Use metadata.images for the evaluated IDs. The originals manifest's selected column records membership in the historical cohort. In comparison.csv means use feasible cases per method. In paired CSVs, delta_bytes is new minus previous, blank unless both qualified. adaptive-winners.csv distinguishes actual mixed-quality files from exact matches to uniform streams. For a uniform winner the listed starting quality may differ from the final tile quality.
