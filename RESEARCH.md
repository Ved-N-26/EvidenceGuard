# Measurement protocol

## Phase 1

Compare the oriented, decoded input with the actual JPEG reconstruction. The input file may already be lossy. No resizing, color-profile transformation or intensity normalization is applied. RGB errors use encoded channel values. Metadata removal can change file size and color-managed display.

- jpeg_bytes counts the complete JPEG including markers, tables and headers. It excludes the console report. source_to_jpeg_ratio divides original file bytes by JPEG bytes. raw_to_jpeg_ratio uses uncompressed array bytes as numerator. A ratio below one means expansion against that reference.
- PSNR uses 10 log10(255 squared / MSE), averaging squared differences over all samples in float64. Exact equality yields positive infinity, serialized as the string "Infinity".
- SSIM uses scikit-image with data range 255, uniform weights, sample covariance and default K1 and K2 of 0.01 and 0.03. RGB scores average channels equally. The largest odd window up to 7 fitting both dimensions is used. A side under 3 yields JSON null. Compare scores with the same window convention.
- elapsed_seconds spans loading through file size verification including metrics and I/O. It excludes interpreter startup, imports and JSON output. Single timings are illustrative.

## Observed smoke run

The README fixture is a 256 x 192 grayscale image with a dark branching line. On Windows with Python 3.14.6, Pillow 12.3.0, libjpeg-turbo 3.1.4.1 and quality 75, the input PNG was 640 bytes, raw pixels occupied 49,152 bytes and the JPEG was 2,004 bytes. The source ratio was 0.31936 and the raw ratio was 24.52695. PSNR was 41.55711 dB and SSIM was 0.98665835. One run took 0.07089 seconds.

The flat background compresses efficiently in PNG. JPEG expanded this file despite the large raw ratio. This fixture tests measurement plumbing only. Pixel scores cannot establish crack continuity. Codec builds may change bytes and scores. The size cap is a conservative processing limit and peak memory at that limit has not been profiled.

## Planned evaluation

Record dataset identifiers, input hashes, versions, configurations and timings. Keep inferred masks and annotated ground truth in separate result groups. Define connectivity and skeleton conventions before comparing component counts, Euler number, skeleton length, junctions, endpoints, area, perimeter and shape descriptors. Evaluate mask IoU, skeleton agreement, matched component errors, misses and false positives globally and regionally. Treat both-empty and one-empty cases explicitly and mark undefined relative errors.

Use identical inputs and evaluation rules for all methods. At each byte cap compare feasible reconstructions using actual total sizes and report budget slack. At fixed tolerances report the smallest observed feasible file and flag infeasible runs. Log search limits, iteration history and fallback costs. Avoid claims of global optimality.

## Phase 2 conventions and observations

- Segmentation converts RGB to Pillow L grayscale. A reflected square grayscale closing minus the original (black top-hat) highlights narrow dark valleys. Default radius 5 gives an 11 by 11 window. Retain 8-connected regions of response >= 32 with at least one pixel >= 40 and area >= 5 pixels. No gap bridging is applied.
- The initial low threshold of 16 admitted 5,646 extra pixels on the textured branch fixture. Raising it to 32 excluded the fixture's 30-level background variation. This is development-set tuning. Low-contrast, broad or bright defects may be missed. Connected texture, shadows and scratches may be included. There is no independent industrial validation.
- Use 8-connected foreground and 4-connected background. Euler number equals component count minus enclosed holes. Areas count pixels. Perimeters count exposed unit pixel edges including inner and image borders, so diagonal lines can have large perimeters. Bounding boxes use row and column order with exclusive maxima. Centroids use zero-based pixel coordinates. Extent is occupied fraction of the box. Eccentricity describes the equivalent second-moment ellipse.
- Zhang thinning operates per component. Skeleton length adds 1 per orthogonal edge and sqrt(2) per diagonal edge, excluding diagonals with an orthogonal two-step alternative. Degree one defines an endpoint, including at the frame boundary. Each 8-connected cluster of degree >= 3 pixels counts as one junction. Isolated pixels have zero length and no endpoints. Thinning can shift corners or shorten strokes. Nearby junctions may merge. No physical calibration or spur pruning is assumed.
- For nearest foreground center distance d and integer margin m, weight is 1 - d/(m+1) for d <= m and zero elsewhere. Overlapping neighborhoods take the maximum. Margin zero gives the mask. An empty mask gives zero weights, zero counts and no components. Weights express spatial priority, not defect probability.
- The README drawing analyzed with default parameters produced one inferred component, 260 foreground pixels, 732 exposed edges, Euler number 1, zero holes, 302.492424 pixels of skeleton length, three endpoints and one junction. At margin 8, 4,545 pixels had positive weight. These are synthetic measurements. Large or highly fragmented masks can increase memory and per-component processing time.

## Phase 3 file accounting and smoke run

For N tiles, total_bytes = 20 + 22*N + jpeg_bytes + png_bytes. The index includes all per-tile metadata and checksums. Payload totals include each codec's own headers and trailers. The encoder checks serialized length against the closed file's size. Ratios divide original file bytes or oriented raw array bytes by the entire EGTC size. The CLI report, optional input importance map and decoded PNG are separate artifacts. None is needed to decode EGTC.

The README demo has 256 x 192 grayscale pixels, 49,152 raw bytes and a 640-byte source PNG. Each run used twelve 64 x 64 tiles and 284 bytes of container overhead. The mixed run used the inferred Phase 2 map at margin 8 with any positive weight selecting PNG.

| Policy | JPEG tiles | PNG tiles | JPEG bytes | PNG bytes | File bytes | Pixels differing from input |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Uniform JPEG 75 | 12 | 0 | 5651 | 0 | 5935 | 2561 |
| JPEG 75 with PNG ROI | 6 | 6 | 2274 | 1162 | 3720 | 0 |
| All PNG | 0 | 12 | 0 | 1900 | 2184 | 0 |

All three files exceeded the compact source PNG. The mixed reconstruction happened to be exact because its JPEG tiles covered flat background. Only the PNG tiles guarantee exact sample reconstruction. Independent JPEG encoding repeats tables and headers and can introduce seams. Smaller tiles improve spatial selection at the cost of more index entries and codec overhead. These are single-fixture correctness checks. No matched-budget comparison, structural verification or quality feedback was performed.

## Phase 4 measurement conventions

Preservation compares inferred original and reconstructed masks. A false positive in this comparison means foreground absent from the inferred reference. It need not indicate a physical defect or a detector error against ground truth. Optional supplied annotations are compared independently to both detections so that pre-existing segmentation errors remain visible. All coordinates must be aligned. PSNR and SSIM follow Phase 1. Verification elapsed time covers loading through measurement, excluding JSON serialization and writing.

- Mask IoU equals intersection divided by union. Skeleton similarity is Dice on Zhang-thinned pixels, twice the intersection divided by the sum of counts. Both overlap measures are provided for both masks and skeletons. Exact pixel locations are used without dilation or translation fitting. Two empty sets score 1 and only one empty scores 0. Missing and extra pixels are counted separately.
- Component association uses unshifted pixel IoU >= 0.1 by default. A nonoverlapping displacement produces a miss and an extra component. Overlapping matches also report Euclidean centroid displacement in pixels. A higher cutoff can reject partially preserved objects. The default has no industrial calibration.
- Matched count k with n reference and m reconstructed components gives precision k/m, recall k/n and F1 2k/(n+m). Undefined precision and recall are null. F1 is 1 for two empty sets. Missing and false-positive lists contain all unassigned IDs, including unmatched fragments. Split and merge dictionaries record any one-to-many and many-to-one pixel overlaps before thresholding. These are candidate events, possibly from incidental contact. They can coexist with perfect assignment F1. Tied assignments may be ambiguous.
- For each fingerprint field, delta is reconstruction minus reference. Absolute error is its magnitude. Relative error divides magnitude by absolute reference and is null at zero reference. Whole-image errors include component count, holes, Euler number, area, grid perimeter, skeleton length, endpoint and junction counts. Paired regions also include extent and eccentricity. An absent component contributes zero for additive fields. Its centroid displacement is null and shape ratios are omitted. Pairwise changes in a split or merge depend on the chosen assignment. Review overlap links and unassigned fragments together.
- Tile scores count local discrepancies on globally computed masks and skeletons. A zero global count change can hide spatially compensating errors. Tile scores are not averaged to obtain global scores. Empty regions can dominate such an average.

### Synthetic verification observations

Using the Phase 1 drawing, default Phase 2 detector, native 64-pixel grid and default matching cutoff, the following values came from decoding the Phase 3 files and a deliberately degraded uniform JPEG quality 5 EGTC. All references were inferred. The quality 5 stress file can be made by running the Phase 3 uniform command with --quality 5 and a new output name.

| File policy | SSIM | Mask IoU | Skeleton Dice | Component F1 | Missing pixels | Extra pixels | Junction delta | Length delta (px) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Uniform JPEG 75 | 0.986658 | 0.838710 | 0.920290 | 1 | 0 | 50 | +19 | +43.770 |
| Mixed JPEG 75 and PNG ROI | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| All PNG | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| Uniform JPEG 5 | 0.953813 | 0.212925 | 0.385925 | 0.4 | 3 | 947 | +55 | +476.279 |

Quality 75 retained one matched component but added one inferred hole, changing Euler number from 1 to 0. Tiles 0, 1, 5, 6 and 9 contributed 8, 2, 19, 5 and 16 extra foreground pixels respectively. Quality 5 produced one candidate split and three unmatched reconstructed components. These checks illustrate sensitivity to the detector and the image. No real industrial performance or general preservation guarantee follows from this drawing.

## Phase 5 decision protocol

The loop tests preservation between two inferred masks. It rejects every missing or additional component and every split or merge candidate. Matching uses IoU 0.1 by default. Global and per-tile mask IoU and skeleton Dice must each reach 0.98. Global and regional absolute errors allow 1 pixel of skeleton length difference and zero change in junctions, endpoints and Euler number. Global holes and component counts must also be unchanged. All limits are inclusive. Changing the topology count tolerance does not disable matching event checks. Empty masks follow Phase 4 conventions. A detector that misses a defect in both images can pass these checks.

The search returns the last measured candidate. It stops at the first pass, budget exhaustion or no eligible action. The final report always states the observed violations. Higher JPEG quality does not ensure monotone recovery or smaller files. The policy does not search for the smallest feasible file. Timing covers the in-memory loop and final metrics, excluding source loading and output writes. Report bytes are separate from the complete standalone EGTC.

### Observed Phase 5 runs

The README commands were run on the original 256 x 192 synthetic drawing with 12 tiles. Each final container was read back with the independent Phase 4 command's verify function. Full structural metrics, violations and on-disk lengths agreed with the recorded results.

| Default revision | Changed tiles | EGTC bytes | Mask IoU | Skeleton Dice | Junction delta |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | Initial Q45 background and Q65 ROI | 5781 | 0.533881 | 0.721311 | +64 |
| 1 | 0, 1, 5, 6, 9, 10 to Q75 | 5935 | 0.838710 | 0.920290 | +19 |
| 2 | 0, 1, 5, 6, 9 to Q85 | 6209 | 1.000000 | 1.000000 | 0 |

Default refinement passed in two updates with six background tiles unchanged, no PNG, PSNR 44.4828 dB and SSIM 0.992158. The file grew by 428 bytes from its initial state. The inferred masks matched despite pixel differences.

The fallback exercise started all tiles at Q5 (5022 bytes), raised six to Q15 (5186 bytes), then replaced those six with PNG (3720 bytes). The remaining six JPEG tiles stayed at Q5. Mask IoU and skeleton Dice both reached 1, PSNR was 45.1205 dB and SSIM was 0.999242. Exact samples were guaranteed only for the PNG tiles.

With Q5 initialization, one allowed update and no fallback, the 5186-byte candidate remained unmet. Mask IoU was 0.251208 and skeleton Dice 0.416300. Junction count error increased from 55 to 71 despite improved overlap. Exit code 3 and iteration_limit were observed. A separate deterministic seam test left a residual error after restoring a single tile to PNG. Updating its adjacent tile resolved the discrepancy and left a third tile untouched.

These are single-fixture functional checks with uncalibrated thresholds. The 640-byte input PNG is smaller than all three EGTC files. There is no claim of industrial validity or compression superiority.

## Phase 6 benchmark protocol

### Scope and inputs

Three 256 x 192 grayscale fixtures are generated locally. Branch is byte-identical to the original demo. Texture adds deterministic periodic variation, a gradient and a disconnected line. Ring uses NumPy default_rng seed 610, a gradient, noise, an outlined ellipse and two strokes. Geometry generates separate binary construction masks. Original inferred mask IoU against those labels was 1 on each fixture. Labels do not control the encoders or the selection rules. The annotation fields in candidates.csv are separate from inferred preservation fields. None of these images is an industrial validation sample.

### Candidate search

Use quality values 5, 20, 35, 45, 55, 65, 75, 85, 95 and 100 with a common 64-pixel reporting grid. For each quality q, test full JPEG and uniform tiled JPEG at q. Static ROI tests two variants, JPEG foreground and PNG foreground, both with background q. Adaptive runs the controller once per profile with background q. The initial higher JPEG quality for static and adaptive is min(q+20, max(95,q)). Both use inferred importance with margin 8. The adaptive ceiling is max(95,q), with ten-point steps, at most six revisions and local PNG fallback. Only final adaptive streams enter the search, including unmet outcomes. Each candidate can qualify under either profile regardless of its generation settings.

There are 10 full JPEG, 10 uniform, 20 static and 20 adaptive trials per image. This balances the two ROI methods by number of configurations but does not equalize compute or provide exhaustive optimization. Identical streams from distinct configurations remain as separate trials. The adaptive controller inherits the Phase 5 policy and does not optimize directly for a byte cap.

### Matched comparisons

- For each source and method, filter complete files by total bytes <= 6000, 9000, 16000 or 32000. An equal cap does not force equal byte usage. Report actual size and unused bytes. Maximize the minimum of inferred mask IoU, skeleton Dice and component F1. Break ties by larger sum of the three values, then smaller size and lexicographic candidate ID. This ranking is a declared heuristic. Check the separate pass flags for structural constraints.
- For each profile choose the smallest measured qualifying file independently of byte cap. Break ties by the budget ranking. The standard profile uses Phase 5 defaults. Relaxed requires mask IoU and skeleton Dice >= 0.90 globally and per tile, length error <= 8 pixels, junction and endpoint errors <= 2 each, and zero Euler, hole and component count errors. Both profiles apply the geometric limits globally and by component and forbid missing components, extras, candidate splits and merges. Matching uses component IoU >= 0.1. Empty masks follow Phase 4.
- No interpolation, padding, invented points or substitution of over-budget files is used. Infeasibility refers to the tested candidates alone. Ratios use complete file length. The EGTC header and index fields are zero for full JPEG because all of its internal marker overhead is included in jpeg_bytes.
- Encode timing includes in-memory generation, including ROI computation or feedback where applicable. Adaptive timing includes its internal verification and final metrics. Separate verification timing includes reading and measuring the saved output, original and any annotations. These are single observations with fixed order, warm-up and machine-load effects. Elapsed times are excluded from selection.

### Observed results

Each cell gives actual bytes for the smallest tested qualifying file. The threshold search is uncapped.

| Fixture and profile | Full JPEG | Uniform tiles | Static ROI | Adaptive |
| --- | ---: | ---: | ---: | ---: |
| Branch standard or relaxed | 2281 | 6222 | 3720 | 3987 |
| Texture standard or relaxed | 19898 | 23839 | 5772 | 5968 |
| Ring standard | 38047 | 41982 | 23247 | 16266 |
| Ring relaxed | 22644 | 26562 | 20461 | 15461 |

At 6000 bytes the respective structural scores were 1.000, 0.839, 1.000 and 1.000 for Branch, and 0.391, 0.309, 1.000 and 1.000 for Texture. Ring scored 0.785, 0.444 and 0.364 with no adaptive candidate fitting 6000 or 9000 bytes. At 16000 bytes Ring scored 0.800, 0.800, 0.884 and 0.998. Only the relaxed profile passed for that adaptive selection. See the full precision tables and plots for all budgets.

For Ring, the standard adaptive selection scored SSIM 0.77695 while full JPEG scored 0.99951. Identical inferred masks can coexist with substantial texture loss. Static ROI was smaller than adaptive on two fixtures. Original PNG sizes were 640, 2098 and 34559 bytes respectively for Branch, Texture and Ring. All qualifying minima for the first two exceeded the source PNG size. These observations do not establish general superiority.

Median generation times over the first sweep were 0.62, 2.44, 11.16 and 77.43 ms respectively for full JPEG, uniform, static and adaptive. A second full run took 37.54 s with a Windows process peak working set of 352292864 bytes including Python and libraries. This is a small-input observation, not a maximum-size memory bound.

### Audit

All 180 saved file sizes and digests were checked against the manifest. The CSV fields agreed with JSON. All 72 method comparisons were checked against their eligible pools. All 31 distinct selected files were independently reloaded and their structural comparisons and profile flags verified. A fresh repeat produced identical candidate hashes, non-timing candidate and selection fields, and byte-identical SVGs. Run paths and timing fields can differ.

## Phase 7 transport validation

A live Uvicorn loopback test uploaded the unchanged 640-byte branching demo, ran analysis, the four default encoders, independent verification of adaptive output and a one-image benchmark with quality 45 and a 6000-byte cap. The server returned 2004 bytes for full JPEG, 5935 for uniform, 5781 for static JPEG ROI and 6209 for adaptive. Static used background 45 and ROI 65. Adaptive met the configured limits in two revisions with PSNR 44.4828 dB and SSIM 0.992158. The independent comparison had 260 inferred foreground pixels in common with zero missing and zero extra, yielding IoU 1.

All four downloaded reconstruction PNGs matched decoded streams pixel for pixel. The small benchmark yielded six candidates and twelve selections. Seven completed jobs registered 34 artifacts. SQLite integrity_check returned ok and foreign_key_check returned no rows. These checks validate transport and persistence, not new industrial performance results. Tests used isolated data roots rather than the default runtime database.


## Phase 8 browser validation

The production site was served through Uvicorn on IPv4 loopback. The initial sample is a procedural 960 by 480 synthetic texture with branching strokes. Its default run expanded the 303717-byte PNG to 307434 EGTC bytes after six revisions. The final inferred mask IoU and skeleton Dice were both 1. The viewer showed PSNR 49.85 dB and SSIM 0.9959. Texture produces many inferred components on this sample. Agreement with those inferences cannot establish physical defect accuracy.

A separate upload through the browser used the original 256 by 192 demo. Default adaptive verification reported 260 foreground pixels, 302.4924 pixels of skeleton length and component F1 1. A browser benchmark using qualities 45 and 85, the four default caps and both profiles produced a standard adaptive selection of 6209 bytes. The matched results table, interactive threshold bars and selections.csv download were checked. Dragging the divider changed its position from 50 to 62 percent. Both overlay views rendered, the history restored a saved experiment and the narrower browser view retained its metrics and Plotly chart after reload. These checks validate integration on synthetic samples. They add no industrial evidence.


## External validation on public road imagery

See [the CrackForest validation report](VALIDATION.md) for label provenance, reproduction commands, exact protocols, matched byte caps and both quality grids. The unchanged detector averaged 0.1061 exact pixel IoU, 0.1413 precision and 0.6192 recall on the 117-image primary screen. The fixed 12-image subset had higher baseline IoU (0.1338). All four methods could preserve that inferred mask exactly with the expanded quality grid. None of 432 tested reconstructions satisfied either structural profile against the human annotations themselves.

At the standard inferred profile, the expanded-grid mean qualifying sizes were 31,625 bytes for JPEG, 56,951 for uniform tiles, 94,008 for static ROI and 56,124 for adaptive. Each was larger than the mean source JPEG of 29,715 bytes. The initial grid missed a quality matching the input quantization tables. Its infeasible JPEG results should not be used to claim a general adaptive advantage. No engine changes were made during validation.

## Directional segmentation

[Paired CrackForest study](SEGMENTATION.md) on 58 held-out images found 91.01% fewer false-positive pixels. Mean recall rose from 0.6267 to 0.6775, with declines on 19 images. Compression effects remain untested.

## Directional compression revalidation

[CrackForest compression revalidation](COMPRESSION_REVALIDATION.md) covers 864 trials. Adaptive standard coverage fell from 12/12 to 6/12 on the original cases and reached 9/12 on the separate held-out sample. Full JPEG was smallest on all 24. The final suite passed 222 tests.

## Adaptive refinement with global normalization

[Controller and paired benchmark](ADAPTIVE_REFINEMENT.md) documents refine_balanced, the opt-in directional path. Standard coverage increased from 15/24 to 24/24 on the repeated CrackForest samples. The 15 jointly qualifying images used 48.37% fewer bytes on average. Full JPEG remained smaller on all 24. All 228 tests passed.

## Independent DeepCrack validation

[Independent dataset results](DEEPCRACK_VALIDATION.md) cover 237 original test images, 24 compression cases, 864 audited trials and 231 passing tests. Adaptive met the standard inferred profile on 24/24. The only adaptive standard file smaller than its source was a case with zero overlap against annotated cracks.

## Adaptive compression efficiency

[Efficiency experiment and commands](EFFICIENCY.md) cover the opt-in evidenceguard.efficiency.refine_efficient function. Standard adaptive means fell by 27.51% on CrackForest and 18.15% on DeepCrack with all 48 cases still qualifying. DeepCrack winners used 343 PNG tiles versus 513 previously. The suite passed 236 tests.

## Laboratory integration

[Integration checks](INTEGRATION.md) cover the per-request directional detector, efficient adaptive controller, ROI analysis, independent verification, batch exports and history. New React runs select directional settings. Untagged API requests remain classic, with verification inheriting saved settings by default. No database migration or algorithm retuning. Passed 237 Python tests, 12 frontend tests and a Chrome end-to-end run.
