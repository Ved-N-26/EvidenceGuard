# Integrated laboratory verification

## Windows setup and test

Use the Python environment from README.md and Node 24. Install frontend dependencies only for development and browser testing. The built frontend runs directly from FastAPI. The browser test uses Playwright Core with an installed Chrome. Set the EG_BROWSER environment variable to msedge to select installed Edge instead.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
Set-Location frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe -m validation.browser_lab
~~~

The test starts an isolated FastAPI server on a loopback port, uses a temporary SQLite catalog and synthetic images, launches a headless browser, then shuts down the test server. It does not need the normal service to be running. For interactive use, run the following from the project root and open [the lab](http://127.0.0.1:8765/).

~~~powershell
.\.venv\Scripts\python.exe -m evidenceguard.api
~~~

## Recorded checks

- Python suite passed 237 tests in 22.07 seconds on the final run. The directional HTTP test checks invalid settings, upload, inferred segmentation, on-disk byte accounting, direct engine parity, implicit verification settings, annotation comparisons and a four-method batch.
- React and TypeScript test suite passed 12 tests. Type checking and the Vite production build succeeded.
- Headless Chrome passed the real browser flow with the built frontend and an isolated catalog. The test uploads a synthetic 160 by 128 image and annotation, sets minimum span to 37, opens segmentation and importance layers, downloads the EGTC and JSON files and compares the adaptive report against the independent verification. The measured stream went from 5,221 to 3,955 bytes during final compression. This is a functional fixture, not an efficiency benchmark.
- The browser test also reloads the page, checks saved settings, exercises classic compression, opens a prior directional run from history, and executes a one-quality, four-method benchmark. It checks six candidates, both efficient adaptive variants and the CSV download.
- The normal service served the built page and the directional OpenAPI schema on port 8765. Its health endpoint returned ok and schema version 1.

This integration does not retune the detector, change preservation criteria, rerun the research datasets, or migrate the database. The existing standalone CLI defaults remain unchanged. Browser coverage is desktop Chrome. Other browsers and mobile devices were not tested.
