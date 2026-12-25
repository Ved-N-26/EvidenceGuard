# EvidenceGuard local API v1

Start the server from the repository root with the README instructions. The base URL is http://127.0.0.1:8765/api/v1. GET /openapi.json returns the generated schema. Remote documentation assets are disabled for offline operation.

## Endpoints relative to the base URL

| Method | Path | Result |
| --- | --- | --- |
| GET | /health | Read SQLite schema version and service status |
| POST | /images | Multipart field file, returns 201 and metadata with id |
| GET | /images | Newest uploads first |
| GET | /images/{id} | Upload metadata including SHA-256 and dimensions |
| GET | /images/{id}/file | Original unchanged bytes |
| POST | /runs | JSON job, returns 202 with id and status_url |
| GET | /runs | Newest runs first |
| GET | /runs/{id} | Status, submitted settings with defaults, timestamps, summary, error and artifacts |
| GET | /runs/{id}/artifacts/{name} | Exact registered file, including nested benchmark outputs |

List endpoints accept limit from 1 to 100 (default 25) and offset >= 0. All IDs are 32 lowercase hexadecimal characters. The returned status_url starts with /api/v1 and is relative to the host. The input filename is display metadata. Only catalog IDs can be supplied as file references.

## Run requests

Replace IMG and MASK with uploaded image IDs and RUN with a completed compression run ID. Send one JSON object per POST. Omit optional annotation fields for inferred-only evaluation.

```json
{"kind":"analysis","image_id":"IMG","margin":8,"settings":{"radius":5,"low":32,"high":40,"min_area":5}}
{"kind":"jpeg","image_id":"IMG","quality":75}
{"kind":"uniform","image_id":"IMG","tile_size":64,"quality":75}
{"kind":"static","image_id":"IMG","tile_size":64,"quality":45,"roi_quality":null,"margin":8}
{"kind":"adaptive","image_id":"IMG","controls":{"quality":45,"roi_quality":65,"max_iterations":6,"fallback":true},"limits":{"min_mask_iou":0.98}}
{"kind":"verify","image_id":"IMG","reconstruction_id":"RUN","annotation_id":"MASK","min_iou":0.1}
{"kind":"benchmark","image_ids":["IMG"],"annotation_ids":["MASK"],"qualities":[45,75,95],"caps":[6000,16000],"tile_size":64}
```

- Analysis optionally accepts annotation_id. It returns mask.png, importance.png, importance.npy and features.json. Static and adaptive always infer the ROI. A null uniform quality or static roi_quality selects lossless PNG for the applicable tiles.
- Compression returns result.jpg or result.egtc, reconstruction.png and report.json. The PNG is decoded from the saved bytes. For adaptive runs inspect summary.constraints_met independently of completion. Adaptive options correspond to the Phase 5 controls and limits with underscore field names.
- Verify compares the specified original with a completed compression result and writes verification.json. Native EGTC grid size takes precedence. An optional aligned grayscale 0/255 annotation enables separate annotation measurements.
- Benchmark accepts 1 to 32 images, an optional equal-length list of labels, up to 100 quality values and up to 32 byte caps. Omitting the quality and cap lists uses Phase 6 defaults. The summary counts trials and comparisons. Download candidates.csv, selections.csv, results.json, budget.svg, threshold.svg and individual streams through the artifacts endpoint. Full sweeps retain every candidate and can use considerable disk space.

## Execution and failure modes

Poll until completed or failed. A completed run means the operation returned successfully. An adaptive run with unmet constraints is completed with constraints_met false. Failed jobs expose an error and no published artifacts. Use a new POST to retry. Invalid IDs or parameters return 422, absent resources 404, an incompatible or unfinished reconstruction 409, and a full queue 429. Engine-dependent validation such as label alignment can fail after submission.

Use Content-Length for POST requests. Chunked submissions return 411. Upload JPEG or PNG up to 64 MiB with at most 64 KiB extra multipart framing. The Phase 1 pixel, channel and dimension limits also apply. JSON requests are limited to 64 KiB. Oversized requests return 413. The service rejects cross-origin browser submissions. There is no authentication, encryption or multi-user isolation. Use a trusted local machine and keep the loopback binding. The API does not accept arbitrary file paths or external EGTC uploads.

## Storage and lifecycle

The default root data/api holds catalog.sqlite3, a separate SQLite service lock, images and runs. Start only one instance per root. Up to eight active plus queued jobs combined are accepted with one CPU worker. Graceful shutdown waits for accepted jobs. Restart marks interrupted queued/running jobs failed. The service does not automatically retry, purge or delete files. Failed jobs may leave unpublished partial files. Stop the service before copying the entire directory for backup. Reports may include local paths. Treat downloaded metadata and images as private.


## Phase 8 hosting

Build frontend/dist before startup to serve the application at http://127.0.0.1:8765/. The endpoints under /api/v1 retain their routes and request formats. Without that build the API remains available independently. Rebuild after editing frontend sources. A server started with no build must restart to mount it.

## Directional detector and efficient adaptive compression

Set settings.detector to directional. All detector settings are stored in the job request. The selector is optional for compatibility. Omitting settings starts a classic run except for verification, which inherits the compression run's saved settings when present. To explicitly request classic verification for a directional run, pass the untagged classic settings object. Do not mix directional and classic fields.

~~~json
{"kind":"adaptive","image_id":"IMG","settings":{"detector":"directional","low":1.15,"high":3.0,"min_span":48},"controls":{"quality":45,"roi_quality":65,"tile_size":64}}
~~~

~~~json
{"kind":"benchmark","image_ids":["IMG"],"settings":{"detector":"directional"},"qualities":[45,75],"caps":[65536,131072]}
~~~

Use the same settings object for analysis, verification and static ROI. Directional thresholds must be finite with 0 < low <= high. Minimum span must be a positive integer. JPEG and uniform jobs store settings for subsequent analysis and verification without changing those encoders. Analysis with an explicit annotation still measures the supplied mask. Verification with an annotation adds separate comparisons and does not substitute it for the inferred selection reference.

Directional adaptive jobs call refine_efficient. The report identifies verified_compaction_v1 in controls.policy. The controller history records refinement before final compression. controls.compaction contains input_bytes, input_png, entropy_saved, protected limits and attempted replacement groups. Up to ten group probes are separate from max_iterations. JSON accounting, final_qualities, verification, PSNR, SSIM, the reconstructed PNG and encoded_bytes refer to the final stored EGTC. For benchmarks inspect metadata.segmentation, metadata.adaptive_policy and the adaptive candidate fields in the CSV or JSON. Classic and directional settings are selected per job.
