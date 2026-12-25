# EvidenceGuard product requirements

## Research goal

Help industrial inspection researchers find the smallest encoding that retains specified features of fine cracks and surface defects. Each decision must be auditable against the reconstruction. A run may finish with unmet tolerances.

## Phase 1 acceptance

A local Windows user can provide an image and quality, obtain an independently readable standard JPEG and inspect its exact file size, two compression ratios, PSNR, SSIM and elapsed time. Invalid input and existing outputs must fail clearly. Tests must use deterministic synthetic inputs and verify source integrity and on-disk measurements.

## Planned capabilities

1. Segment structures using classical image processing. Accept separate annotations and retain the reference provenance. Extract geometry and topology, then map spatial importance with configurable margins.
2. Independently encode JPEG and optional lossless tiles. Decode a versioned custom format with full storage accounting.
3. Match reconstructed structures spatially. Identify missing and spurious regions and localize failures. Increase quality only on implicated tiles and necessary neighbors. Bound the search and allow lossless recovery.
4. Compare full JPEG, uniform tiles, static ROI and feedback under matched size and preservation conditions. Export experiment tables, configuration and visual evidence.
5. After engine validation, expose local experiments through FastAPI and SQLite. After API validation, build a React, TypeScript, Vite, Tailwind CSS and Plotly laboratory for uploads, comparison, overlays, importance maps, controls, iteration history, metrics, batch runs and reports.

## Constraints

No paid services, external hardware or mandatory learned models. Keep originals unchanged. No inspection safety certification or guaranteed preservation is implied. Defect datasets, annotation quality and acceptable tolerances remain open decisions.

## Phase 2 acceptance

Given one supported image, identify fine dark structures or accept an aligned binary annotation. Preserve the mask source. Produce global and component measurements and a bounded spatial weight map with configurable pixel margin. Validate synthetic geometry including disconnected structures, branches, holes, borders and empty inputs. No compression decisions are made at this stage.

## Phase 3 acceptance

Encode grayscale and RGB images into independently decodable, clipped tiles. Support uniform JPEG, static ROI quality selection and lossless PNG for any subset of tiles. Store a versioned index with geometry, codecs, quality, offsets, lengths and checksums. Decode from the container alone. Count all bytes and reject invalid directories, truncated data, corrupt checksums and incompatible tile payloads. Preserve originals and previous outputs. Decisions are fixed before encoding.

## Phase 4 acceptance

Read an actual reconstruction, segment it independently and compare with the original on the same coordinate grid. Preserve inferred and annotated reference provenance. Measure component correspondences, candidate splits and merges, omissions, false positives, topology and geometry changes. Localize disagreement by component and by grid cell. Cover empty masks, displacement, topology changes, compensating regional errors and lossless round trips with deterministic tests. Phase 4 measures errors without adjusting quality or applying acceptance tolerances.

## Phase 5 acceptance

Initialize local JPEG qualities from inferred importance. Reconstruct and measure every candidate including the initial and final files. Apply explicit global, component and tile constraints. Increase quality from original samples only for affected tiles and nearby implicated tiles. Allow bounded local PNG recovery. Retain untouched streams and existing EGTC v1 compatibility. Report each revision, byte count, changes, unmet checks and stopping reason. Always identify a remaining failure after budget exhaustion or unsuccessful fallback. Leave baselines unchanged and do not perform parameter sweeps or matched-budget comparisons in this phase.

## Phase 6 acceptance

Measure complete full-frame JPEG, uniform tiled JPEG, static ROI and adaptive outputs under common byte caps and common preservation criteria. Record actual slack, missing solutions and the smallest observed qualifying files per image. Preserve all tested streams, separately labeled mask comparisons, search parameters and environment details. Provide offline CSV, JSON and graphical comparisons. Verify saved outcomes independently and distinguish synthetic checks from industrial validation.

## Phase 7 acceptance

Provide a local versioned HTTP API for immutable uploads, analysis, all four compression methods, reconstruction, structural verification, benchmark submission, run history and artifact retrieval. Persist settings, associations, status, metadata and outcomes in SQLite. Keep image files and artifacts on disk. Distinguish execution errors from unmet constraints. Bound concurrent work and preserve completed results across restarts. Test the API without a frontend.


## Phase 8 acceptance

Provide a responsive, local research workspace with file upload, stored source selection, four methods, adjustable detector and refinement parameters, comparison slider, overlays, metrics, interactive iteration history, matched batch plots and downloadable reports. Identify synthetic inputs, inferred masks, supplied annotations and unmet results. Preserve prior run artifacts and expose run history. Keep processing in the validated engine and require no external runtime services.
