# EvidenceGuard

**A closed-loop, topology-aware image compression lab for fine cracks and surface defects.** EvidenceGuard detects likely cracks, compresses an image, decodes the stored file and checks whether the detected lines still connect. The adaptive method can retry individual tiles and reports unmet constraints.

[Windows package and checksum](https://github.com/Ved-N-26/EvidenceGuard/releases/tag/v1.0.0) · [Illustrated guide (PDF)](https://github.com/Ved-N-26/EvidenceGuard/releases/download/v1.0.0/EvidenceGuard-Illustrated-Guide.pdf) · [Validation results](FINAL_VALIDATION.md) · [Architecture](ARCHITECTURE.md)

## Quick start

For Windows 11, install standard CPython 3.14 x64. Download **EvidenceGuard-3D-Lab-Windows-x64.zip** under Releases, extract it, run **INSTALL.cmd** once and then **START.cmd**. Open [the local site](http://127.0.0.1:8765/) and choose **Launch lab**. The package includes the built frontend, offline Python dependencies and measured research results.

For a source checkout, use PowerShell with Python 3.14 and Node.js 24 installed.

```powershell
git clone https://github.com/Ved-N-26/EvidenceGuard.git
cd EvidenceGuard
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m evidenceguard.api
```

The lab runs locally on the CPU. It starts with a synthetic sample. A passing preservation check means the detector stayed consistent. It can still miss a real crack. Supply an aligned annotation to assess detection separately. The public source excludes private catalogs, user images, third-party datasets and generated experiment directories.

## Laboratory interface

Choose **Workspace** for a single image, **Benchmarks** for matched comparisons or **History** to reopen a local run. The orange line in Compare is draggable. Use Expand view and Zoom in to inspect details. Segmentation uses mint for inferred cracks. Importance runs from yellow to red. These viewer controls do not alter the exported images.

In Benchmarks, choose the input images and optional masks, set the quality grid and byte caps, then select **Benchmark four methods**. Switch between byte budgets and preservation thresholds above the chart. On small screens, scroll wide measurement tables horizontally. In History, choose **Details** beside a run to open it or download individual artifacts.

## Interactive homepage

Open [the homepage](http://127.0.0.1:8765/) with the local server running. Drag the sample to rotate it, or focus it and use the arrow keys. Stack or separate layers and press Home to reset. Select Launch lab to start the existing workflow or bookmark [the laboratory](http://127.0.0.1:8765/#lab). The lab logo returns home. Download reports before leaving the lab since navigation resets unsaved form selections.

The three planes illustrate a synthetic fracture, its mask and example priority tiles. These are local, precomputed materials and illustrative geometry. Opening the homepage runs no analysis. The CPU-compatible canvas uses orthographic projection and stops drawing when the view settles. Reduced motion skips transitions. The optional source generator is frontend/specimen.py. The validation summary uses [the efficiency study](EFFICIENCY.md) and compares adaptive encoder versions under unchanged thresholds.


The local React laboratory uses FastAPI and SQLite. All compression, segmentation and verification run on the CPU. The individual command-line tools below also work independently.

## Integrated laboratory

New workspace and batch runs default to **Directional ridges**. With Adaptive refinement this selects the efficient controller. Advanced settings expose weak and strong response thresholds (1.15 and 3.0) and minimum span (48 pixels). Static ROI uses the chosen detector. JPEG and uniform encoders remain independent of the detector. Choose **Classic black top-hat** to reproduce the original workflow. History restores saved settings, including older untagged runs. Batch benchmarks use the chosen detector's defaults independently of the workspace.

After an adaptive run, inspect the final byte count, PNG tile counts, entropy savings and accepted or rejected replacement groups. The iteration chart covers refinement before this final pass. Feature metrics and exported EGTC refer to the final reconstruction. A passing badge describes inferred structure preservation. Use an aligned, binary 0/255 annotation for a separate assessment. See [the API contract](API.md) and [integration checks](INTEGRATION.md).


## Real-road validation

[CrackForest protocol, measurements and reproduction](VALIDATION.md) covers the original-image screen and the 12-case, four-method compression sweep. The expanded quality grid favored full JPEG. Standard inferred preservation did not establish accurate crack detection. Validation writes to outputs and does not change the application, detector or codecs.

## Open the integrated lab

Once the Python environment is installed, start the service from the project root and open [EvidenceGuard](http://127.0.0.1:8765/) in a browser. If the service is already running, just open the link.

```powershell
.\.venv\Scripts\python.exe -m evidenceguard.api
```

Use Ctrl+C in a foreground server terminal to stop it. Only one service can own the catalog. For a source checkout without frontend/dist, install the Python dependencies below, then build before starting the server. Node.js 24.18.0 and npm 11.16.0 were used here. npm ci requires registry access or a populated cache. The built application works offline.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend test
.\.venv\Scripts\python.exe -m pytest -q
```

For development, run the Python service and use npm.cmd --prefix frontend run dev in a second terminal. Open the local URL printed by Vite. Its /api proxy keeps the same browser origin. Do not open index.html directly.

### Using the workspace

1. On first use with an empty catalog, the lab imports a synthetic concrete fixture and submits real analysis, adaptive and verification jobs. The runs persist locally. Upload or drop opaque RGB or grayscale JPEG/PNG files to use your own data. The filename menu switches inputs. The browser remembers the most recent run IDs in local storage.
2. Choose a method and adjust quality or tile size. Advanced settings include detector parameters and adaptive preservation tolerances. Upload an aligned binary mask as a separate image, reselect the source and choose the mask as the verification annotation. Click Run compression. Analysis alone is also available in Advanced settings.
3. Drag the comparison divider or use its arrow keys. Zoom above 100% to pan. Use Segmentation and Importance to inspect the source analysis. Green highlights foreground. Importance increases from yellow to red. The displayed view is a preview. Download the NPY file for full precision.
4. Read the last completed run's results and distinguish constraints met from an unmet stop. Changing controls does not modify saved results. Inspect feature metrics, switch between inferred and annotated comparisons when available, or view adaptive iteration curves and failure details. Exports include the original reports, streams and reconstruction.
5. Benchmarks accepts multiple images, optional matched labels and comma-separated quality and budget grids. The image selector uses the backend's image-001, image-002 order. Use the tabs to compare budget and threshold results. A No fit row means the tested candidates supplied no eligible result. Full grids may take time and retain every candidate.
6. History displays the SQLite catalog. Details shows stored settings and download links. Opening an old compression regenerates analysis and verification as new jobs. Opening a verification reuses its measurements and regenerates the source overlay. Use History after an interrupted browser session to inspect completed server jobs.

No cloud services, external fonts or CDN scripts are needed. The loopback service is intended for a trusted local user. Browser reloads do not cancel submitted work. See [API.md](API.md) for storage and upload limits.

## Windows 11 PowerShell

Run from the repository root. Python 3.14.6 x64 was used here. For a fresh checkout, install Python 3.14 and run

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
```

Package installation needs PyPI access or a local wheel cache. Run offline thereafter.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

## Try the baseline

This workspace includes the generated demo under outputs. For a fresh checkout, create the fixture once with the commands below. Both files must have unused names.

```powershell
$python = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force outputs | Out-Null
& $python -c "from PIL import Image, ImageDraw; im=Image.new('L',(256,192),190); d=ImageDraw.Draw(im); d.line([(40,0),(98,103),(119,191)],fill=20); d.line([(98,103),(166,129)],fill=50); im.save(open('outputs/demo.png','xb'),format='PNG')"
& $python -m evidenceguard outputs\demo.png outputs\demo-q75.jpg -q 75
```

To run on the existing demo with another quality, use

```powershell
.\.venv\Scripts\python.exe -m evidenceguard outputs\demo.png outputs\demo-q90.jpg --quality 90
```

Replace the two paths with your input and a new .jpg or .jpeg file. The destination directory must exist. Quality ranges from 1 to 100 and defaults to 75. The command prints one JSON object. Existing files are protected by exclusive creation.

Use single-frame opaque 8-bit grayscale or RGB PNG/JPEG up to 16 million pixels with neither side over 65,500 pixels. EXIF orientation is applied. Metadata is omitted. Use lossless sources to avoid confounding prior JPEG damage.

See [RESEARCH.md](RESEARCH.md) for measurement definitions and measured results, [PRD.md](PRD.md) for scope, [ARCHITECTURE.md](ARCHITECTURE.md) for interfaces and [PLANS.md](PLANS.md) for progress.
 
## Phase 2 - inspect a crack

Run from the project root with the demo above or substitute a local image. Choose a new output directory for each run. Its parent must exist.

```powershell
.\.venv\Scripts\python.exe -m evidenceguard.analyze outputs\demo.png outputs\inspection --radius 5 --low 32 --high 40 --min-area 5 --margin 8
Get-Content outputs\inspection\features.json
```

The command writes a binary mask.png, a grayscale importance.png preview, float32 weights in importance.npy and global plus per-component measurements in features.json. Use the NPY weights for computation. The preview rounds to 8 bits.

For a supplied annotation, append `--annotation labels.png`. Use an aligned 8-bit grayscale PNG with 255 for foreground and 0 for background. This bypasses segmentation and records annotation provenance. The caller must verify registration and label quality. See RESEARCH.md for the measurement conventions and tuning limitations.

## Phase 3 - independent tile compression

EGTC v1 is a custom binary container with the .egtc extension. It requires its own decoder. Use a new filename under an existing directory for each output. These PowerShell examples use the demo from Phase 1 and create a fresh Phase 2 importance map.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m evidenceguard.analyze outputs\demo.png outputs\roi-example
& $py -m evidenceguard.egtc encode outputs\demo.png outputs\uniform.egtc --tile-size 64 --quality 75
& $py -m evidenceguard.egtc encode outputs\demo.png outputs\mixed.egtc --quality 75 --importance outputs\roi-example\importance.npy --roi-quality png
& $py -m evidenceguard.egtc encode outputs\demo.png outputs\lossless.egtc --quality png
& $py -m evidenceguard.egtc inspect outputs\mixed.egtc
& $py -m evidenceguard.egtc decode outputs\mixed.egtc outputs\reconstruction.png
```

Both quality arguments accept JPEG 1 through 100 or png for lossless. Default tile side is 64 and default JPEG quality is 75. Providing both ROI arguments selects the ROI quality for each tile touching a positive weight. Use the aligned float NPY file, not the rounded preview. Check that the map belongs to the source image. Shape validation cannot detect a different image of the same dimensions.

Inspect checks the directory and checksums. Decode also verifies tile dimensions and modes and writes the reconstruction as PNG. This avoids another lossy step. A PNG reconstruction cannot restore details already lost to JPEG. The decoder needs only the EGTC file. See ARCHITECTURE.md for the binary layout and RESEARCH.md for size measurements.

## Phase 4 - verify one reconstruction

Compare a source image with an EGTC file, JPEG or decoded PNG. Use an unused JSON filename under an existing directory. The first example uses the mixed file generated by the Phase 3 instructions.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m evidenceguard.verify outputs\demo.png outputs\mixed.egtc outputs\check.json
$report = Get-Content -Raw outputs\check.json | ConvertFrom-Json
$report.comparisons.preservation.global
$report.comparisons.preservation.matching
$report.comparisons.preservation.tiles | Where-Object { $_.mask.iou -lt 1 }
```

Use --min-iou 0.1 to set the inclusive component matching cutoff. This is an association parameter, not a preservation tolerance. For JPEG or PNG, --tile-size sets the reporting grid (default 64). EGTC always uses its stored grid. The Phase 2 options --radius, --low, --high and --min-area apply equally to both images.

Pass --annotation labels.png for a separate comparison of each segmentation to an aligned grayscale 0/255 annotation. The preservation comparison always uses inferred masks. All inputs must already be registered. The command reports measurements without changing the reconstruction or deciding acceptance. See RESEARCH.md for definitions, limitations and measured examples.

## Phase 5 - closed-loop refinement

Use the Phase 1 demo or another supported image and a fresh output directory under an existing parent. No separate importance file is required.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m evidenceguard.refine outputs\demo.png outputs\refined
$code = $LASTEXITCODE
$r = Get-Content -Raw outputs\refined\report.json | ConvertFrom-Json
$r.history | Select-Object iteration,total_bytes,changes,violations
$r.unmet
& $py -m evidenceguard.egtc decode outputs\refined\result.egtc outputs\refined\decoded.png
& $py -m evidenceguard.verify outputs\demo.png outputs\refined\result.egtc outputs\refined\check.json
```

Exit 0 means the inferred structural checks passed. Exit 3 means the run completed with unmet constraints. Both save the last verified result.egtc and report.json. Invalid arguments or file errors return 2. Keep the JSON with the EGTC to preserve decision history. The decoder only needs the EGTC. Existing directories are refused.

| Options | Defaults | Meaning |
| --- | --- | --- |
| --tile-size, --margin | 64, 8 | Tile side and ROI expansion in pixels |
| --quality, --roi-quality | 45, 65 | Initial JPEG quality outside and inside the expanded ROI |
| --step, --ceiling | 10, 95 | JPEG increment and maximum quality |
| --max-iterations | 6 | Revision budget from 0 to 100, excluding initial verification |
| --no-fallback | PNG enabled by default | Disable local lossless recovery |
| --min-mask-iou, --min-skeleton-dice | 0.98, 0.98 | Minimum global and individual tile overlap |
| --max-length-error | 1 | Absolute skeleton length error in pixels |
| --max-junction-error, --max-endpoint-error | 0, 0 | Maximum absolute count differences |
| --max-topology-error | 0 | Maximum absolute Euler, hole and component count errors |
| --min-iou | 0.1 | Matching threshold only |

Set quality <= roi-quality <= ceiling. Equal initial qualities give a uniform start. Phase 2 detector options also apply. Use --help for the complete list. For an independent check of a custom run, pass the same detector settings and matching threshold to evidenceguard.verify. Use its --annotation option for separate annotation assessment.

To exercise fallback and a bounded failure on the demo, run the following. The second command deliberately returns 3.

```powershell
& $py -m evidenceguard.refine outputs\demo.png outputs\recover --quality 5 --roi-quality 5 --ceiling 15
& $py -m evidenceguard.refine outputs\demo.png outputs\limited --quality 5 --roi-quality 5 --max-iterations 1 --no-fallback
```

The default tolerances are engineering choices for synthetic checks. A successful result describes consistency with the original detector output. It cannot establish physical defect preservation or optimal file size.

## Phase 6 - benchmark all four methods

Run the complete synthetic experiment offline from the repository root. The destination must be new and its parent must exist.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m evidenceguard.benchmark outputs\repeat --synthetic
Import-Csv outputs\repeat\selections.csv | Where-Object { $_.mode -eq "threshold" -and $_.profile -eq "standard" } | Format-Table image,method,total_bytes,feasible
& $py -m pytest -q
```

For local images, replace these sample paths. Omit --labels when annotations are unavailable. Supply one registered 0/255 grayscale annotation per image in matching order. Labels are used for separate evaluation only.

```powershell
& $py -m evidenceguard.benchmark outputs\custom --images "a.png" "b.png" --labels "a-mask.png" "b-mask.png" --tile-size 64 --caps 8000 16000 32000 --qualities 5 25 45 65 85 95 100
```

| File | Contents |
| --- | --- |
| candidates.csv | Every measured stream, actual bytes, codec breakdown, structural errors, timing, pass flags and any annotation metrics |
| selections.csv | One row per image, method and cap or profile, including infeasible rows and cap slack |
| results.json | Both tables, run settings, versions, code and input hashes |
| budget.svg | Structural scores and actual file sizes under each cap |
| threshold.svg | Smallest qualifying files under each profile |
| Image subdirectories | Actual JPEG or EGTC streams with matching JSON verification, failed checks and adaptive histories |
| inputs (synthetic only) | Generated images and construction masks |

Join the tables on image and candidate. CSV blank measurements correspond to JSON null. A PSNR string of Infinity means pixel equality. The budget chart uses the minimum of mask IoU, skeleton Dice and component F1. A high score can still fail a topology constraint. No fit is specific to the tested search grid. See RESEARCH.md for selection rules, limitations and measured results. All candidate files are retained, so large batches require additional disk space.

## Phase 7 - local FastAPI and SQLite service

The existing project environment has the dependencies. For a fresh environment, install requirements.txt using the setup above. Run from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m evidenceguard.api
```

In a second PowerShell window at the same location, upload a demo and submit a run.

```powershell
$api = "http://127.0.0.1:8765/api/v1"
Invoke-RestMethod "$api/health"
$image = curl.exe --fail --silent --show-error -F "file=@outputs/demo.png" "$api/images" | ConvertFrom-Json
$body = @{kind="adaptive"; image_id=$image.id} | ConvertTo-Json
$job = Invoke-RestMethod "$api/runs" -Method Post -ContentType "application/json" -Body $body
do {
    Start-Sleep -Milliseconds 300
    $run = Invoke-RestMethod "$api/runs/$($job.id)"
} while ($run.status -in @("queued","running"))
if ($run.status -eq "failed") { throw $run.error }
$run.summary
$run.artifacts
Invoke-RestMethod "$api/runs/$($job.id)/artifacts/report.json" | Select-Object constraints_met,stop_reason,iterations,unmet
```

Stop the server with Ctrl+C. The service binds to IPv4 loopback only. The default data directory is data/api. It persists between launches. No account, cloud API or frontend is required. See [API.md](API.md) for request bodies, artifact downloads and operating limits. Run the full test suite with .\.venv\Scripts\python.exe -m pytest -q.

## Directional segmentation

See [CrackForest segmentation comparison](SEGMENTATION.md) for the opt-in detector, validation commands and measured limitations.

## Directional compression revalidation

[CrackForest compression revalidation](COMPRESSION_REVALIDATION.md) covers 864 trials. Adaptive standard coverage fell from 12/12 to 6/12 on the original cases and reached 9/12 on the separate held-out sample. Full JPEG was smallest on all 24. The final suite passed 222 tests.

## Adaptive refinement with global normalization

[Controller and paired benchmark](ADAPTIVE_REFINEMENT.md) documents refine_balanced, the opt-in directional path. Standard coverage increased from 15/24 to 24/24 on the repeated CrackForest samples. The 15 jointly qualifying images used 48.37% fewer bytes on average. Full JPEG remained smaller on all 24. All 228 tests passed.

## Independent DeepCrack validation

[Independent dataset results](DEEPCRACK_VALIDATION.md) cover 237 original test images, 24 compression cases, 864 audited trials and 231 passing tests. Adaptive met the standard inferred profile on 24/24. The only adaptive standard file smaller than its source was a case with zero overlap against annotated cracks.

## Adaptive compression efficiency

[Efficiency experiment and commands](EFFICIENCY.md) cover the opt-in evidenceguard.efficiency.refine_efficient function. Standard adaptive means fell by 27.51% on CrackForest and 18.15% on DeepCrack with all 48 cases still qualifying. DeepCrack winners used 343 PNG tiles versus 513 previously. The suite passed 236 tests.
