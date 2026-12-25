# Final integrated validation on real crack images

**The browser-to-export workflow passed for all four methods on six real images.** This is a functional regression check on previously measured examples. It does not establish that all annotated cracks are detected.

## Results

Headless Chrome exercised the built React lab, a real loopback FastAPI server and isolated SQLite catalogs. The browser uploaded six JPEGs and six matching annotations in each session. Original and uploaded bytes matched. No application code, database schema, detector settings, preservation thresholds or codec policies were changed. The normal user catalog was not used.

The workspace used quality 45, ROI 65 where applicable, 64-pixel tiles, an 8-pixel margin, directional settings 1.15 / 3 / 48 and the efficient adaptive policy. The table gives complete stored bytes, including EGTC overhead. The last two columns compare adaptive detector output with the original detection and with the annotation respectively.

| Dataset | Image | Full JPEG | Uniform | Static ROI | Adaptive | Inferred IoU | Annotation IoU |
|---|---|---:|---:|---:|---:|---:|---:|
| CrackForest | 001 | 16,482 | 41,775 | 45,138 | 33,454 | 0.9991 | 0.6242 |
| CrackForest | 008 | 14,327 | 39,637 | 45,921 | 37,486 | 1.0000 | 0.3198 |
| CrackForest | 061 | 17,583 | 42,905 | 46,419 | 36,021 | 1.0000 | 0.3464 |
| DeepCrack | 11129 | 31,368 | 65,764 | 70,887 | 183,878 | 0.9997 | 0.4974 |
| DeepCrack | 11271-5 | 43,977 | 78,425 | 79,628 | 67,420 | 0.9975 | 0.0000 |
| DeepCrack | IMG_5778-1 | 37,076 | 71,480 | 73,179 | 154,053 | 0.9967 | 0.2641 |

At that single starting quality, adaptive passed the standard inferred structural criteria on 6/6 cases. The other three methods each passed 0/6. Their encoding and reporting workflows succeeded. We applied the same structural limits offline to their exported verification reports.

## Batch exports

The batch used starting qualities 5, 45, 55, 75, 85 and 100. Each image and quality produced one JPEG, one uniform EGTC, two static ROI variants and two adaptive variants. All 72 adaptive trials met the limits under which they were generated. Repeated encodings count as separate configurations.

| Method | Standard passes | Relaxed passes | Mean standard bytes on qualifying cases |
|---|---:|---:|---:|
| Full JPEG | 4/6 | 5/6 | 86,423 |
| Uniform tiled JPEG | 4/6 | 5/6 | 114,084 |
| Static ROI | 6/6 | 6/6 | 131,931 |
| Efficient adaptive | 6/6 | 6/6 | 84,799 |

Each threshold search chooses the smallest qualifying stream per image. The JPEG means cover fewer images and are not directly comparable with the other means. Among the three CrackForest cases, full JPEG was smallest under the standard profile in each case. Among the three DeepCrack cases adaptive beat static on 11129 and 11271-5 and static beat adaptive on IMG_5778-1.

Standard passes among the similarity-ranked budget selections appear below. The denominator is the number with a fitting stream, from six attempted cases per method. A dash means no fit.

| Cap | Full JPEG | Uniform | Static ROI | Adaptive |
|---|---:|---:|---:|---:|
| 32 KiB | 3/6 | 0/3 | - | - |
| 64 KiB | 3/6 | 3/6 | 0/6 | 3/4 |
| 128 KiB | 3/6 | 3/6 | 3/6 | 4/6 |
| 256 KiB | 4/6 | 3/6 | 6/6 | 6/6 |
| 512 KiB | 4/6 | 4/6 | 6/6 | 6/6 |

## Critical limitation

The annotated crack on DeepCrack 11271-5 had zero overlap with the original inferred mask. The adaptive workspace reconstruction preserved detector output at IoU 0.9975 but still had zero overlap with the annotation. Across all 216 batch trials, none passed either full structural profile when the manual mask replaced the original detection as reference. Mean adaptive workspace annotation IoU was 0.4301 on the three CrackForest examples and 0.2539 on the three DeepCrack examples. Keeping the original detections stable cannot correct a missed crack.

## Audit trail

- The first workspace automation attempt timed out on an exact form-label selector. The selector was corrected in the test harness. The complete rerun passed. The browser checked directional configuration, verification annotation IDs, overlay and importance views for each adaptive case, download links and restoring the final run after reload. No uncaught page or HTTP API errors were recorded on the successful runs.
- All 24 workspace runs exported the compressed file, reconstruction PNG, report and verification JSON, inferred mask PNG, importance PNG and NPY, and features JSON. The audit recomputed masks, weights, fingerprints, stored byte accounting, fidelity and structural comparisons from the downloaded artifacts. The downloaded reconstructions matched decoded pixels. All 24 streams matched their corresponding quality-45 batch outputs byte for byte.
- The browser downloaded batch results JSON, candidate and selection CSVs, and budget and threshold SVGs. It fetched all 216 encoded files and corresponding JSON details via the artifact API. The audit decoded all 216, recomputed comparisons, checked all CSV fields against JSON, parsed the SVGs, checked all six image labels and regenerated all 168 selections. All 216 stream hashes also matched the prior efficiency trials. The workspace and batch together represent 240 file checks, not 240 unique encodings.
- Regression tests passed 237 Python tests in 23.64 seconds and 12 frontend tests in 4.93 seconds. No research dataset was rerun in full. The cases were deliberately selected from existing cohorts, including a known failure.
- The ZIP contains tabular and JSON measurements, SVGs, workspace reports and validation scripts. Machine-specific paths in packaged JSON are shortened. Raw original exports remain in the ignored outputs/final-lab directory. Dataset photos, masks, spatial overlays and reconstructions are omitted from the package.

## Reproduce on Windows

Use the built app and installed browser prerequisites in [INTEGRATION.md](INTEGRATION.md). The [CrackForest](ADAPTIVE_REFINEMENT.md) and [DeepCrack](DEEPCRACK_VALIDATION.md) input folders and manifests must already exist under outputs/cfd-balanced and outputs/deepcrack. The test checks JPEG and mask hashes before and after each session. CrackForest uses foreground classes 2 and 4 from the MATLAB annotation. DeepCrack uses the supplied grayscale 0/255 test masks. See the linked reports for source attributions and research-use restrictions.

Use a fresh output folder. Each browser session starts and stops its own local server. The app's automatic synthetic example is excluded from the measurements.

~~~powershell
.\.venv\Scripts\python.exe -m validation.final_lab outputs/repeat-lab --mode workspace
.\.venv\Scripts\python.exe -m validation.final_lab outputs/repeat-lab --mode batch
.\.venv\Scripts\python.exe -m validation.final_audit outputs/repeat-lab
.\.venv\Scripts\python.exe -m pytest -q
Set-Location frontend
npm.cmd test
~~~
