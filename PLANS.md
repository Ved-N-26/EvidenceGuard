# Phase checklist

- [x] 1. Inspect workspace and isolate dependencies. The initial checkout contained only .git.
- [x] 1a. Validate image loading and orientation. 7 tests passed.
- [x] 1b. Encode and decode full-frame JPEG. 18 cumulative tests passed.
- [x] 1c. Verify PSNR and SSIM analytically. 26 cumulative tests passed.
- [x] 1d. Verify CLI, byte counts, ratios and file protection. 29 cumulative tests passed. Dependency check and synthetic smoke run completed.
- [x] 2. Establish mask provenance, classical segmentation, fingerprints and importance maps. Test lines, branches, loops, empty masks and border cases.
- [x] 3. Validate tiled container round trips, edge tiles, malformed indexes, total overhead, uniform and static ROI baselines.
- [x] 4. Validate regional matching and topology errors on controlled splits, merges, displacement, omissions and false positives.
- [x] 5. Verify bounded feedback, neighbor selection, lossless fallback and explicit unmet outcomes.
- [x] 6. Validate benchmark matching and reproducible CSV, JSON and visualization export. Review engine accuracy and resource use.
- [x] 7. Implement local FastAPI and SQLite integration and test API contracts.
- [x] 8. Build and validate the interactive laboratory after engine and API approval.

All eight implementation phases are complete. A public road-image validation is recorded below. Manufacturing-site qualification remains outstanding.

## Phase 2 test record

- [x] Segmentation and provenance, 42 cumulative tests passed after threshold tuning.
- [x] Fingerprints, 50 cumulative tests passed.
- [x] Importance, 59 cumulative tests passed.
- [x] Analysis command and artifacts, 62 cumulative tests passed after normalizing NumPy scalars for JSON. Smoke run recorded in RESEARCH.md.

## Phase 3 test record

- [x] Independent JPEG and PNG tiles, clipped grid and invalid inputs. 78 cumulative tests passed.
- [x] EGTC v1 serialization, validated decoding, byte accounting and malformed directory cases. 97 cumulative tests passed.
- [x] Uniform and static ROI policies, including margin crossings and invalid maps. 105 cumulative tests passed.
- [x] File commands, on-disk sizes, source protection and reconstruction. 108 cumulative tests passed. Three demo files checked separately against actual file lengths and original tile pixels.

## Phase 4 test record

- [x] Sparse spatial assignment, split and merge links, threshold boundaries, displacement and empty masks. 117 cumulative tests passed.
- [x] Global, component and tile errors, loop opening, branch loss and compensating regional changes. 123 cumulative tests passed.
- [x] Actual EGTC and JPEG decoding, re-segmentation, independent annotation comparisons, invalid inputs and exclusive report creation. 129 cumulative tests passed.
- [x] Verified the three Phase 3 demo containers and a quality 5 stress case. Measurements recorded in RESEARCH.md.

## Phase 5 test record

- [x] Selective tile replacement and EGTC v1 compatibility. 139 cumulative tests passed.
- [x] Tolerance checks, regional cancellation and local neighbor selection. 149 cumulative tests passed.
- [x] Bounded controller, quality ceiling, local lossless recovery, deterministic histories and unmet outcomes. 165 cumulative tests passed.
- [x] Windows CLI, output protection and independent reconstruction checks. 168 cumulative tests passed.
- [x] End-to-end seam recovery with one versus two allowed updates. 170 cumulative tests passed.
- [x] Reopened and verified the default, fallback and intentionally limited demo runs. Results recorded in RESEARCH.md.

## Phase 6 test record

- [x] Matching, slack, infeasibility and tie handling. 176 cumulative tests passed.
- [x] Reproducible synthetic fixtures and construction masks. 177 cumulative tests passed.
- [x] All four methods, verification, accounting and provenance. 179 cumulative tests passed.
- [x] SVG generation and explicit infeasible points. 181 cumulative tests passed.
- [x] Batch CLI, metadata and CSV/JSON agreement. 187 cumulative tests passed.
- [x] Two synthetic sweeps, winner re-verification, runtime and working-set observations recorded in RESEARCH.md. Industrial performance remains unvalidated.

## Phase 7 test record

- [x] SQLite transactions, lifecycle, persistence and recovery. 189 cumulative tests passed.
- [x] Typed job schemas and input validation. 198 cumulative tests passed.
- [x] Engine adapter, file integrity, independent verification and unmet outcomes. 204 cumulative tests passed.
- [x] HTTP endpoints, input rejection, artifact downloads and startup persistence. 206 cumulative tests passed.
- [x] Exclusive service ownership and queue saturation. 208 cumulative tests passed.
- [x] Live loopback validation, seven completed jobs, 34 registered artifacts and SQLite checks recorded in RESEARCH.md.


## Phase 8 test record

- [x] API client, polling and errors. 3 frontend tests and 208 Python tests passed.
- [x] Viewer, colors, request mapping and controls. 5 frontend tests and 208 Python tests passed. Corrected a Windows declaration filename collision before production build.
- [x] Benchmark, history and report integration. 7 frontend tests and 208 Python tests passed.
- [x] Production build, typed rendering, static mount and route regression checks. 11 frontend tests and 209 Python tests passed.
- [x] Live browser upload, adaptive execution, segmentation, importance, comparison, history, Plotly, matched benchmark, CSV download and reload checks. See RESEARCH.md.


## Real-world validation only

- [x] Verify 118 CrackForest JPEG/MAT pairs and measure original detection with flagged 042 separated.
- [x] Run the systematic 12-case four-method subset under five shared caps and two Phase 5 profiles.
- [x] Audit 288 initial trials and 144 additional sensitivity trials. Add two label-based retention comparisons and absolute annotation checks.
- [x] Validate both grids, all eligible selections and recovered streams. Record 212 passing Python tests. See VALIDATION.md.

## Segmentation improvement only

- [x] Add opt-in directional ridge segmentation and synthetic tests (216 passed).
- [x] Compare against baseline on CrackForest, audit paired counts and document limitations in SEGMENTATION.md (218 passed).

## Directional compression revalidation

- [x] [CrackForest compression revalidation](COMPRESSION_REVALIDATION.md) covers 864 trials. Adaptive standard coverage fell from 12/12 to 6/12 on the original cases and reached 9/12 on the separate held-out sample. Full JPEG was smallest on all 24. The final suite passed 222 tests.

## Adaptive refinement with global normalization

- [x] [Controller and paired benchmark](ADAPTIVE_REFINEMENT.md) documents refine_balanced, the opt-in directional path. Standard coverage increased from 15/24 to 24/24 on the repeated CrackForest samples. The 15 jointly qualifying images used 48.37% fewer bytes on average. Full JPEG remained smaller on all 24. All 228 tests passed.

## Independent DeepCrack validation

- [x] [Independent dataset results](DEEPCRACK_VALIDATION.md) cover 237 original test images, 24 compression cases, 864 audited trials and 231 passing tests. Adaptive met the standard inferred profile on 24/24. The only adaptive standard file smaller than its source was a case with zero overlap against annotated cracks.

## Adaptive compression efficiency

- [x] [Efficiency experiment and commands](EFFICIENCY.md) cover the opt-in evidenceguard.efficiency.refine_efficient function. Standard adaptive means fell by 27.51% on CrackForest and 18.15% on DeepCrack with all 48 cases still qualifying. DeepCrack winners used 343 PNG tiles versus 513 previously. The suite passed 236 tests.

## Laboratory integration

- [x] [Integration checks](INTEGRATION.md) cover the per-request directional detector, efficient adaptive controller, ROI analysis, independent verification, batch exports and history. New React runs select directional settings. Untagged API requests remain classic, with verification inheriting saved settings by default. No database migration or algorithm retuning. Passed 237 Python tests, 12 frontend tests and a Chrome end-to-end run.

## Interactive homepage

- [x] Add locally rendered 3D sample, keyboard and drag controls, section links and direct lab route. Keep the engine unchanged.
- [x] Verify production build, 12 frontend tests and 237 Python tests. Inspect Chrome layouts at 390, 900 and 1280 pixels wide.
- [x] Run validation.browser_lab with a temporary catalog. Landing controls, navigation, upload, verification, history, exports and four-method benchmark passed. This UI check uses synthetic input. No dataset benchmark was rerun.

## Laboratory visual redesign

- [x] Share the homepage brand, local font, warm palette and orange accents across workspace, results, charts, benchmarks, history and help. Keep segmentation colors, analysis, storage and exports unchanged.
- [x] Check the production build, 12 frontend tests and 237 Python tests. Exercise Chrome at 390, 1280 and 1440 CSS pixels with the local API and a temporary catalog. The mobile checks emulate viewport sizes on desktop Chrome.
- [x] Verify expanded comparison, zoom/reset, guide, uploads, annotation, overlays, reload, both detector modes, history, four-method batch and downloads. Compare 24 workspace encodings from six annotated images with previous validation hashes. All 24 matched.
