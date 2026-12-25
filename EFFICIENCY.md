# Compression efficiency under unchanged preservation limits

## Main findings

All 48 images had a standard-qualified adaptive output. The new pass preserved every previously satisfied standard and relaxed profile per candidate. Each final candidate had no more bytes or PNG tiles than its own input. Because winners are reselected after compression, the winning configuration may change.

| Standard adaptive winners | CrackForest | DeepCrack |
|---|---:|---:|
| Images passing before and after | 24/24 | 24/24 |
| Previous mean bytes | 54,143 | 259,157 |
| Current mean bytes | 39,247 | 212,119 |
| Reduction in mean bytes | 27.51% | 18.15% |
| PNG tiles before | 0 | 513 |
| PNG tiles after | 0 | 343 |
| Images using PNG after | 0 | 22 |
| Smaller than source before | 0 | 1 |
| Smaller than source after | 0 | 6 |

CrackForest winners used JPEG throughout. On DeepCrack, PNG tile count fell 33.14% but the number of winners needing any PNG remained 22. Five of the six DeepCrack savings had some overlap with human labels. The sixth, 11271-5, still had no detected true-positive crack pixels. The mean DeepCrack output remained above the mean 179,109-byte source. The source JPEG is the strongest storage reference when unchanged detector output is acceptable.

### All adaptive trials

These totals cover 288 configurations per dataset, including repeated streams, not just 24 winners. Entropy savings count only JPEG tiles that were already lossy and remained pixel-identical. The second column of byte savings counts accepted PNG-to-JPEG replacements including their own JPEG entropy coding.

| Dataset | PNG before | PNG after | Reduction | Entropy bytes saved | Replacement bytes saved |
|---|---:|---:|---:|---:|---:|
| CrackForest | 1,503 | 1,134 | 24.55% | 4,603,884 | 1,558,983 |
| DeepCrack | 6,917 | 5,040 | 27.14% | 4,529,182 | 9,155,246 |

## Matched budgets

Counts out of 24 where at least one tested stream satisfied both the cap and standard limits. A budget winner selected by the historical similarity ranking can differ from this feasibility measure. The comparison CSV records that ranking.

| Dataset and KiB | JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| CrackForest 32 | 13 | 0 | 0 | 3 |
| CrackForest 64 | 24 | 23 | 0 | 24 |
| CrackForest 128 | 24 | 24 | 16 | 24 |
| CrackForest 256 | 24 | 24 | 24 | 24 |
| CrackForest 512 | 24 | 24 | 24 | 24 |
| DeepCrack 32 | 0 | 0 | 0 | 0 |
| DeepCrack 64 | 0 | 0 | 0 | 0 |
| DeepCrack 128 | 0 | 0 | 2 | 4 |
| DeepCrack 256 | 2 | 1 | 10 | 19 |
| DeepCrack 512 | 2 | 2 | 20 | 24 |


## Matched preservation thresholds

Mean complete bytes per qualifying image. Parentheses give coverage when fewer than 24 qualify. Means over different sets of images are not paired comparisons.

| Dataset and profile | Full JPEG | Uniform tiled | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| CrackForest standard | 32,116 | 57,440 | 128,248 | 39,247 |
| CrackForest relaxed | 32,116 | 57,440 | 110,268 | 38,005 |
| DeepCrack standard | 197,248 (2) | 231,783 (2) | 256,837 (20) | 212,119 |
| DeepCrack relaxed | 194,669 (10) | 229,199 (10) | 218,339 | 164,039 |

On CrackForest, adaptive beat uniform and static on every standard case. Full JPEG beat adaptive on all 24. On DeepCrack, adaptive beat static on 16 of the 20 shared standard cases, averaging 206,437 versus 256,837 bytes. Only two cases allowed four-way standard comparisons. Conclusions about superiority to full JPEG on DeepCrack would be premature.

The relaxed standard-pass counts in the CSV can change when different winners are selected. The pass protection applies to each individual input and its replacement. It does not force the smallest relaxed winner to satisfy standard. DeepCrack at 256 KiB has 19 feasible adaptive standard cases, while the similarity-ranked selection passes on 18.

## Verification and limitations

The full Python suite passed 236 tests. The paired study covered 1,728 candidate records, including 576 adaptive trials. Baseline regeneration reproduced all 1,152 original streams. End-to-end controller regeneration from source pixels reproduced all 48 selected adaptive standard outputs byte for byte. Every adaptive trial still passed its generation profile. All tables were checked for CSV/JSON agreement, selection consistency and readable SVGs.

Mean standard adaptive SSIM was 0.9561 on CrackForest and 0.9900 on DeepCrack. Mean IoU with human labels was 0.4003 and 0.3396 respectively. Zero candidates passed either full structural profile against human annotations directly. The preservation guarantee checked here concerns the original inferred structures on these finite trials. It does not certify the original detector, image identity or industrial reliability.


## What changed

The opt-in Python entry point evidenceguard.efficiency.refine_efficient runs the [existing adaptive controller](ADAPTIVE_REFINEMENT.md) and a bounded final coding pass. The original controller, EGTC v1 decoder, segmentation, thresholds, baselines, API and frontend remain unchanged. The final pass never uses annotations. Changing an unsuccessful input into an apparent success is disallowed.

1. Re-encode existing JPEG tiles from the source at their recorded quality and 4:4:4 sampling with optimized Huffman tables. Keep a shorter payload only after checking pixel equality. Reassemble the complete file and check equality again.
2. For each remaining PNG tile, try an optimized JPEG encoded from the original pixels at the controller's existing ceiling. Discard replacements that would increase or equal the tile size. The first proposal tests all smaller alternatives together.
3. Decode the full proposed EGTC and rerun directional segmentation with freshly measured normalization. Check the requested limits and every previously satisfied standard or relaxed structural profile. On failure, divide the group according to observed mask changes with a four-pixel margin. Prioritize low impact and high savings. Accepted changes remain in subsequent full-image checks. Stop after at most ten group probes. Unresolved tiles keep PNG. This heuristic does not guarantee the smallest feasible file.
4. Keep an explicit trace of the input bytes, PNG count, entropy savings, protected profiles, attempted tile sets, measured file sizes and decisions. The original six-revision controller history ends at the pre-compaction stream. The separate compaction trace is in controls.compaction. Final verification, accounting and qualities refer to the delivered stream.

The adaptive codec now uses entropy optimization. The historical JPEG, uniform and static controls retain their original encoder settings, so any relative gain combines coding and refinement effects. Separate entropy and PNG savings are reported against the same input streams. Additional JPEG encodes and verification probes cost CPU time. No speedup claim is made.

## Study design

The same 24 CrackForest cases from both [earlier cohorts](COMPRESSION_REVALIDATION.md) and the same 24 [DeepCrack cases](DEEPCRACK_VALIDATION.md) are reused. These are paired revalidations, not new unseen samples. Dataset links, attribution, masks and use restrictions are documented in those reports. All labels are reserved for evaluation. Originals, masks and streams are omitted from the report archive.

The comparison starts from the stored verified files for all six qualities (5, 45, 55, 75, 85, 100) and four methods. Each quality has one full JPEG, one uniform EGTC, two static ROI and two adaptive configurations. Each method pools its final outputs. Image geometry, 64-pixel tiles, 8-pixel margins, directional thresholds 1.15 and 3, minimum span 48 and matching IoU 0.1 are unchanged. Total file bytes include headers, indexes, metadata and payloads.

Standard requires at least 0.98 mask IoU and skeleton Dice, at most one pixel of skeleton length error and unchanged endpoint and junction counts. Relaxed requires 0.90, eight pixels and two counts. Both retain regional checks and disallow topology errors, missing or extra components, splits and merges. The threshold winner is the smallest qualifying file. Budget winners maximize the weakest of mask IoU, skeleton Dice and component F1 under the cap, then maximize their sum and favor smaller files. A fitting budget winner can fail standard. The 95% and 99% annotation-retention checks concern originally correct pixels in both classes. They are evaluated separately and are not optimization inputs. See the earlier reports for empty-class handling.

### Reproduce in PowerShell

Use the pinned project environment and unmodified outputs/cfd-balanced and outputs/deepcrack directories from the previous experiments, including inputs, compressed streams, detail files and reports. The prior studies linked above give creation commands. Choose a fresh output path for each replay. Leave Python assertions enabled.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m validation.efficiency outputs outputs/efficiency --workers 4
.\.venv\Scripts\python.exe -m validation.efficiency_summary outputs outputs/efficiency
~~~

The first runner checks old hashes, decoded masks and adaptive histories, then applies the new coding pass to each prior adaptive stream. Identical inputs and quality ceilings within one image share computed proposals. Every final adaptive file is stored and independently verified. Preservation and byte checks reject any loss of previous standard or relaxed eligibility, increase in PNG tiles or increase in total bytes per trial. Winner selection is rerun. The second runner re-encodes all three controls and runs the adaptive standard winners from original pixels to check byte equality.

The datasets CSV aggregates both CrackForest cohorts. Cohort folders include paired selections, full candidate CSV/JSON and threshold and budget SVGs. Nonadaptive paths are relative to the baseline root in metadata, adaptive paths to the new cohort folder. encode_seconds is the historical generation time. compact_seconds records the extra pass, with cached values marked. Source file size is a storage reference outside the four-method ranking.
