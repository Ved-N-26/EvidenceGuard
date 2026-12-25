"""Single-worker local FastAPI service. Launch with python -m evidenceguard.api."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from evidenceguard.contracts import ID, Job, Verify, inputs
from evidenceguard.jobs import MAX_UPLOAD, TooLarge, encoded, process, upload
from evidenceguard.storage import Catalog

PREFIX = "/api/v1"
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


def create_app(root: Path = Path("data/api")) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.db = Catalog(root)
        with app.state.db.ownership():
            app.state.db.recover()
            app.state.slots = BoundedSemaphore(8)
            with ThreadPoolExecutor(max_workers=1, thread_name_prefix="engine") as pool:
                app.state.pool = pool
                yield

    app = FastAPI(title="EvidenceGuard", version="1.0.0", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=PREFIX + "/openapi.json")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    def catalog() -> Catalog:
        return app.state.db

    @app.middleware("http")
    async def local_requests(request: Request, call_next):
        if request.method == "POST":
            origin = request.headers.get("origin")
            if origin and origin != f"{request.url.scheme}://{request.headers.get('host')}":
                return JSONResponse({"detail": "Cross-origin submission refused"}, status_code=403)
            size = request.headers.get("content-length", "")
            if not size.isdecimal() or "transfer-encoding" in request.headers:
                return JSONResponse({"detail": "Content-Length required"}, status_code=411)
            bound = MAX_UPLOAD + 65536 if request.url.path.rstrip("/") == PREFIX + "/images" else 65536
            if len(size) > 10 or int(size) > bound:
                return JSONResponse({"detail": "Request exceeds size limit"}, status_code=413)
        return await call_next(request)

    @app.exception_handler(KeyError)
    async def missing(request: Request, exc: KeyError):
        return JSONResponse({"detail": "Resource not found"}, status_code=404)

    @app.get(PREFIX + "/health")
    def health() -> dict:
        with catalog().connect() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
        return {"status": "ok", "schema_version": version}

    @app.post(PREFIX + "/images", status_code=201)
    def add_image(file: UploadFile) -> dict:
        try:
            return upload(catalog(), file.file, file.filename or "image")
        except TooLarge as exc:
            raise HTTPException(413, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get(PREFIX + "/images")
    def images(limit: Limit = 25, offset: Offset = 0) -> list[dict]:
        return catalog().history(True, limit, offset)

    @app.get(PREFIX + "/images/{image_id}")
    def image(image_id: ID) -> dict:
        return catalog().image(image_id)

    @app.get(PREFIX + "/images/{image_id}/file")
    def original(image_id: ID) -> FileResponse:
        db = catalog()
        db.image(image_id)
        path = db.images / image_id
        if not path.is_file():
            raise KeyError(image_id)
        with path.open("rb") as f:
            png = f.read(8) == b"\x89PNG\r\n\x1a\n"
        return FileResponse(path, media_type="image/png" if png else "image/jpeg")

    @app.post(PREFIX + "/runs", status_code=202)
    def submit(job: Job) -> dict:
        db = catalog()
        ids = inputs(job)
        for key in set(ids):
            db.image(key)
        if isinstance(job, Verify):
            try:
                encoded(db, job.reconstruction_id)
                saved = db.run(job.reconstruction_id)["request"]
                if "settings" not in job.model_fields_set and saved.get("settings"):
                    job = Verify.model_validate({**job.model_dump(), "settings": saved["settings"]})
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
        slots = app.state.slots
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Engine queue full")
        try:
            key = db.create(job.model_dump(), ids)
            future = app.state.pool.submit(process, db, key, job)
        except Exception:
            slots.release()
            raise
        future.add_done_callback(lambda _: slots.release())
        return {"id": key, "status_url": f"{PREFIX}/runs/{key}"}

    @app.get(PREFIX + "/runs")
    def runs(limit: Limit = 25, offset: Offset = 0) -> list[dict]:
        return catalog().history(False, limit, offset)

    @app.get(PREFIX + "/runs/{run_id}")
    def run(run_id: ID) -> dict:
        return catalog().run(run_id)

    @app.get(PREFIX + "/runs/{run_id}/artifacts/{name:path}")
    def file(run_id: ID, name: str) -> FileResponse:
        path = catalog().artifact(run_id, name)
        mime = {".egtc": "application/octet-stream", ".npy": "application/octet-stream",
                ".svg": "image/svg+xml", ".csv": "text/csv", ".json": "application/json"}
        return FileResponse(path, media_type=mime.get(path.suffix), filename=path.name,
                            headers={"X-Content-Type-Options": "nosniff"})

    # Register after all API routes. A backend-only checkout still works.
    dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if (dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=dist, html=True), name="laboratory")
    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(create_app(), host="127.0.0.1", port=8765, workers=1, proxy_headers=False)
