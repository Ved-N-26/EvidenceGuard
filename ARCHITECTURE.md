# Architecture

## Implemented data flow

1. `evidenceguard/images.py` opens JPEG or PNG read-only through Pillow, checks dimensions before loading, rejects unsupported modes and normalizes orientation. Its output is a NumPy uint8 array shaped H x W or H x W x 3 in RGB order.
2. `baselines/jpeg.py` accepts validated pixels and integer quality. Pillow encodes the entire frame to bytes with progressive and optimize disabled and RGB chroma subsampling disabled (4:4:4). Fixed settings isolate the quality parameter. The decoder reads JPEG bytes back to pixels.
3. `metrics.py` compares equal shapes in the same sample domain. It releases the float64 error buffer before computing SSIM to reduce peak memory.
4. `__main__.py` orchestrates one run. It scores the decoded stream, writes those same bytes once using exclusive creation, checks file length and emits strict JSON. Errors return a nonzero CLI status. A failed disk write may leave a partial new file.

The package runs directly from the repository root. Tests cover each layer and invoke the CLI in a subprocess. The environment is pinned in requirements.txt.

## Future boundaries

Keep codecs independent of segmentation and feedback. Planned OpenCV and scikit-image analysis consumes pixels and returns masks and region descriptors in the oriented image coordinate system. A separate verifier will compare original and reconstructed descriptors. The controller will consume violations and a tile index, with explicit iteration and quality bounds.

A future custom container will require a version, dimensions, tile coordinates, codecs, lengths and offsets. Count the complete serialized artifact. Validate bounds before decoding. Keep the standard JPEG path separate.

FastAPI and SQLite will wrap validated engine functions. The browser will consume API results without reimplementing measurements. No service or UI is present in Phase 1.

## Phase 2 analysis path

The independent evidenceguard.analyze command uses images.load_image and passes oriented pixels to segmentation.segment or loads a supplied label. Mask combines a boolean array with explicit source provenance. Settings holds validated integer thresholds and scale. SciPy implements grayscale morphology, component labeling and Euclidean distance transforms. scikit-image supplies region properties and thinning. All dependencies were already pinned.

fingerprint.fingerprint and importance.importance independently consume the same Mask. The former returns typed global and per-component records. The latter returns a float32 array aligned with the input. analyze writes a new directory only after computation and JSON serialization. A write failure can leave a partial directory. The Phase 1 JPEG baseline has no dependency on this analysis path.

## Phase 3 - EGTC v1 binary specification

The egtc command uses baselines/tiled.py to build uniform or static ROI plans. container.encode accepts one integer JPEG quality or None for PNG per row-major tile. tiles.py uses the Phase 1 JPEG encoder and Pillow PNG level 6. A tile is cropped at the right or bottom edge, without padding or blending. The index records the final tile decisions, so the importance map is unnecessary for reconstruction.

All integers are unsigned little endian. The entire format consists of the header, index and consecutive tile streams. There are no optional fields, alignment gaps or external decoding dependencies on source metadata.

| Section | Bytes | Fields in order |
| --- | ---: | --- |
| Header | 20 | ASCII EGTC (4), version 1 (1), channels 1 or 3 (1), width (2), height (2), tile side (2), tile count (4), directory CRC32 (4) |
| Index entry | 22 | x (2), y (2), actual width (2), actual height (2), codec (1), quality (1), absolute offset (4), payload length (4), payload CRC32 (4) |
| Payload | variable | One complete JPEG or PNG stream per entry |

Coordinates start at the top left, x increasing right and y increasing down. Codec 1 denotes JPEG quality 1..100. Codec 2 denotes PNG with quality field zero. Samples are 8-bit L or RGB in display orientation. Directory CRC32 uses zlib.crc32 over the header with its checksum zeroed followed by all entries. Each payload CRC32 covers its complete stream. Checksums detect accidental corruption and provide no authentication.

container.inspect checks version, image bounds, tile count, exact grid coverage, row-major order, codec fields, contiguous offsets, lengths, checksums and exact end of file. container.decode also reads each tile through its declared codec and checks shape and mode before assembly. Only decode tests codec readability. Unknown versions are rejected.

The implementation holds the container in memory. Limits are 16 million pixels, 65,500 pixels per dimension or tile side, 65,536 tiles and 256 MiB per container. Peak memory at the limits has not been profiled. The CLI creates outputs exclusively. An interrupted write may leave a partial file.

## Phase 4 verification path

verify.verify reads original pixels with the Phase 1 loader. It decodes .egtc files through the validated Phase 3 decoder and gets the native grid from the index. JPEG and PNG use the image loader. It rejects mode or dimension mismatches. The Phase 2 detector runs separately on each array using identical settings. The verification CLI writes one new strict JSON document after computation. Input files remain read-only.

structural.compare_masks accepts two Mask values. It reuses fingerprint for whole-image and component measurements. matching.match labels foreground using the same 8-connectivity and row-major component IDs. It counts distinct overlapping label pairs using 64-bit codes. Eligible pairs form a sparse bipartite graph. Each reference has its own dummy column so an unmatched assignment is always feasible. With n references the dummy cost is 2n+1 and real costs are 2 minus IoU. Minimum-cost full row assignment therefore maximizes the number of eligible matches first and summed IoU second.

The report contains comparisons.preservation and, if labels are supplied, annotation_vs_original and annotation_vs_reconstruction. Each comparison includes global measurements, matching IDs and scores, component regions, and disjoint tile measurements. Tile indices are zero-based in row-major order. Coordinates x and y start at the top left. Component IDs start at one independently for each mask. Regions use half-open row/column boxes spanning the full pair or unpaired component. Complete components supply topology metrics. Mask and skeleton overlap localize changes on the tile grid without cutting components before thinning. Only the tile counts are additive across space. Component boxes can overlap.

Processing is in memory. Fragmented masks can generate many component records and large JSON files. Registration, semantic identity and annotation quality are not validated. No feedback policy or tile replacement is performed.

## Phase 5 feedback path

refine.run loads one image and invokes refinement.refine. Controls holds the search settings, policy.Limits defines preservation constraints and segmentation.Settings controls the shared detector. The source is segmented once. Phase 2 importance selects the higher initial JPEG quality for every tile with a positive weight. All later decisions use the actual full-frame reconstruction.

1. Build EGTC, decode the entire candidate, segment independently and run structural.compare_masks. policy.violations evaluates global and local checks. Iteration zero is the initial candidate.
2. Stop on constraints_met, otherwise stop at iteration_limit if the revision budget is consumed. A budget of zero performs verification only.
3. policy.targets considers tiles with mask or skeleton disagreement. Global or matching failures implicate all such tiles. Local failures restrict consideration to failing tiles or tiles intersecting a failing component box. Direct updates require changed decoded samples and an available upgrade.
4. For a blocked or pixel-exact affected tile, find altered samples in eligible neighboring tiles within twice the detector radius of a mask discrepancy. The square neighborhood covers the two stages of morphological closing. It can cross more than one tile at small tile sizes. No eligible changes yields no_eligible_tiles. This is a conservative local heuristic. Hysteresis can propagate farther than the closing neighborhood.
5. Raise selected JPEG qualities by the step up to the ceiling. When fallback is enabled, selected tiles already at the ceiling or selected for the last allowed revision switch to PNG. A one-revision budget can therefore bypass JPEG stepping. PNG tiles are terminal. With fallback disabled, only JPEG increments are allowed.
6. container.replace_tiles reads changed samples from the immutable original, retains other encoded payloads, and rebuilds offsets and CRCs through the shared EGTC assembler. Repeat verification. The strictly increasing per-tile plan and hard revision bound prevent cycles. No revision is accepted without decoding it.

The report stores controls, limits, detector settings, initial and final row-major quality arrays (null means PNG), global metrics, violations and tile transitions for each iteration, plus the last full verification, PSNR, SSIM and EGTC accounting. Changes describe the transition into a row. Region indices refer to that iteration's matching order. The final verification includes tile coordinates and component boxes. The two output files are created exclusively. Interrupted writes may leave a partial output directory.

## Phase 6 experiment path

benchmark.run accepts explicit source paths with optional aligned labels or generates the fixtures in a new destination. fixtures.py builds deterministic inputs and separate construction masks. trials.measure invokes the baseline or adaptive encoder for one candidate at a time, verifies the saved file length and SHA-256 digest, then invokes verify.verify on the actual file. Both preservation profiles are evaluated independently through policy.violations. Controller and verifier disagreement aborts the run. No label is supplied to an encoder.

protocol.selections groups candidates by image and method before applying byte or preservation constraints. Ordering and tie breaks are independent of measured runtimes. All candidate streams and per-candidate details stay on disk. The runner retains summary rows in memory. CSV and strict JSON are generated from the same rows. figures.chart writes standalone SVGs with a common scale, numeric values and explicit gaps. The summary JSON is written last. File writes are exclusive and a failed run can leave a partial directory. Use a new directory to rerun. No service, database or frontend is involved.

## Phase 7 backend

api.create_app initializes the catalog during FastAPI lifespan. The default launcher uses Uvicorn on 127.0.0.1 port 8765 with proxy headers disabled. Phase 8 optionally mounts the built laboratory. External docs assets remain disabled. contracts.py defines a discriminated job union and reuses engine settings. jobs.py adapts the CLI-independent functions, writes per-run outputs and generates lossless reconstruction previews. File access uses generated identifiers and catalog-registered artifact names. The service accepts at most eight outstanding jobs in one executor thread. HTTP routes remain available during engine work.

storage.Catalog uses short connection-per-operation SQLite transactions with foreign keys enabled and WAL journaling. Schema v1 stores uploads in images, serialized request and summary fields in runs, deduplicated image associations in inputs, and relative names plus byte lengths in artifacts. The request JSON retains input order and verification's parent run identifier. Queue insertion and input links commit together. Completion and artifact publication commit together. File creation precedes publication and is outside the database transaction. A failed operation can leave private partial files. No original file is overwritten.

An exclusive transaction on a separate service-lock.sqlite3 protects the service lifetime without locking readers of the main database. Only its owner recovers interrupted jobs. Completed results survive restarts. Work is not automatically replayed. This is a single-process, local catalog with no distributed execution, user accounts or retention manager. See API.md for the wire contract.


## Phase 8 browser laboratory

The Vite production build includes React, TypeScript-checked components, Tailwind CSS, local Lucide icons and a separately loaded Plotly basic bundle. FastAPI mounts only frontend/dist after the versioned API routes when index.html exists at startup. The development proxy preserves the host. No database, uploaded file directory or project tree is mounted.

The API client sends multipart uploads and typed job bodies, waits for terminal status and surfaces failures. A workspace run submits analysis, compression and independent verification in sequence. Viewer presents registered PNG artifacts with synchronized transforms. Canvas recolors detector outputs for display only. Controls and model.ts translate controls to each method's request schema. Results reads backend metrics and adaptive transitions, while Plot.tsx manages Plotly rendering and cleanup. Benchmark reads Phase 6 selections and preserves absent measurements. History lists catalog pages and requests artifact URLs by run ID. The browser stores a small tuple of last run IDs. SQLite remains authoritative.

The synthetic PNG is bundled for an empty library. frontend/sample.py recreates it when the output path is unused. It has no measured results embedded. UI tests use Node's test runner, TypeScript stripping and Vite server rendering. Python integration tests cover optional static hosting independently of whether a build is installed.

## Directional adaptive path

The opt-in refine_balanced function in evidenceguard/refinement.py uses evidenceguard/median_repair.py to estimate signed residual rank changes per tile. Its source scale guides proposals only. Independent verification recomputes normalization from decoded pixels. The EGTC format and legacy refine entry point are unchanged. See [adaptive refinement](ADAPTIVE_REFINEMENT.md).

## Verified adaptive compression pass

The opt-in evidenceguard.efficiency.refine_efficient function applies bounded JPEG replacements after the directional controller. The original revision trace and the separate compaction trace are described in [EFFICIENCY.md](EFFICIENCY.md). EGTC v1 and the default application flow are unchanged.

## Laboratory integration

[Integration checks](INTEGRATION.md) cover the per-request directional detector, efficient adaptive controller, ROI analysis, independent verification, batch exports and history. New React runs select directional settings. Untagged API requests remain classic, with verification inheriting saved settings by default. No database migration or algorithm retuning. Passed 237 Python tests, 12 frontend tests and a Chrome end-to-end run.
