import asyncio
from contextlib import asynccontextmanager
from io import BytesIO

import httpx
from PIL import Image

from evidenceguard.api import PREFIX, create_app


@asynccontextmanager
async def client(root):
    app = create_app(root)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://127.0.0.1" + PREFIX + "/") as api:
            yield api, app


async def wait(api, submitted):
    assert submitted.status_code == 202, submitted.text
    async with asyncio.timeout(30):
        while True:
            r = await api.get("runs/" + submitted.json()["id"])
            assert r.status_code == 200
            if r.json()["status"] in ("completed", "failed"):
                return r.json()
            await asyncio.sleep(.01)


def test_api_restart(tmp_path, crack):
    buf = BytesIO()
    Image.fromarray(crack).save(buf, format="PNG")

    async def scenario():
        async with client(tmp_path) as (api, _):
            assert (await api.get("health")).json()["schema_version"] == 1
            assert (await api.get("openapi.json")).status_code == 200
            res = await api.post("images", files={"file": ("source.png", buf.getvalue())})
            assert res.status_code == 201
            key = res.json()["id"]
            assert (await api.get("images/" + key + "/file")).content == buf.getvalue()
            assert (await api.get("images/" + key)).json() == res.json()
            assert (await api.get("images")).json() == [res.json()]
            job = await wait(api, await api.post("runs", json={"image_id": key, "kind": "adaptive"}))
            assert job["status"] == "completed"
            base = "runs/" + job["id"] + "/artifacts/"
            data = (await api.get(base + "result.egtc")).content
            assert len(data) == job["summary"]["encoded_bytes"]
            assert data.startswith(b"EGTC")
            assert (await api.get(base + "report.json")).json()["constraints_met"] == job["summary"]["constraints_met"]
        async with client(tmp_path) as (api, _):
            assert (await api.get(base + "result.egtc")).content == data
            assert (await api.get("runs")).json()[0]["id"] == job["id"]
            ver = await wait(api, await api.post("runs", json=dict(
                kind="verify", image_id=key, reconstruction_id=job["id"])))
            assert ver["status"] == "completed"
            batch = await wait(api, await api.post("runs", json=dict(
                kind="benchmark", image_ids=[key], caps=[3000], qualities=[45])))
            link = "runs/" + batch["id"] + "/artifacts/"
            assert len((await api.get(link + "results.json")).json()["candidates"]) == 6
            assert (await api.get(link + "image-001/jpeg-full-q045.jpg")).content.startswith(b"\xff\xd8")
            assert (await api.get(link + "unknown")).status_code == 404
            assert (await api.get(link + "%2e%2e%2fcatalog.sqlite3")).status_code == 404
    asyncio.run(scenario())


def test_validation(tmp_path):
    async def scenario():
        async with client(tmp_path) as (api, app):
            assert (await api.post("images", files={"file": ("bad.png", b"bad")})).status_code == 422
            assert not list(app.state.db.images.iterdir())
            assert (await api.get("runs?limit=101")).status_code == 422
            assert (await api.get("images/xyz")).status_code == 422
            assert (await api.post("runs", json={"kind": "jpeg", "image_id": "a"*32})).status_code == 404
            assert (await api.post("runs", json={"kind": "invalid"})).status_code == 422
            assert (await api.post("runs", content=b"a"*65537)).status_code == 413
            assert (await api.post("runs", headers={"origin": "https://other"}, json={})).status_code == 403
            assert (await api.get("health", headers={"host": "other"})).status_code == 400
    asyncio.run(scenario())


def test_bounded_queue_and_conflicts(tmp_path, monkeypatch):
    import threading
    from evidenceguard import api as backend
    from evidenceguard.jobs import process

    release = threading.Event()

    def blocked(*args):
        assert release.wait(20)
        process(*args)

    monkeypatch.setattr(backend, "process", blocked)

    async def scenario():
        async with client(tmp_path) as (api, _):
            buf = BytesIO()
            Image.new("L", (8, 8), 128).save(buf, format="PNG")
            res = await api.post("images", files={"file": ("image.png", buf.getvalue())})
            key = res.json()["id"]
            body = dict(kind="jpeg", image_id=key)
            try:
                pending = [await api.post("runs", json=body) for _ in range(8)]
                assert all(item.status_code == 202 for item in pending)
                assert (await api.post("runs", json=body)).status_code == 429
                check = dict(kind="verify", image_id=key, reconstruction_id=pending[0].json()["id"])
                assert (await api.post("runs", json=check)).status_code == 409
                assert len((await api.get("runs")).json()) == 8
            finally:
                release.set()
            assert (await wait(api, pending[-1]))["status"] == "completed"
            assert (await wait(api, await api.post("runs", json=body)))["status"] == "completed"
    asyncio.run(scenario())


def test_optional_frontend_mount(tmp_path, monkeypatch):
    from evidenceguard import api as backend

    assets = tmp_path / "frontend" / "dist"
    assets.mkdir(parents=True)
    (assets / "index.html").write_text("<title>Local lab</title>")
    monkeypatch.setattr(backend, "__file__", str(tmp_path / "service" / "api.py"))

    async def scenario():
        async with client(tmp_path / "catalog") as (api, _):
            page = await api.get("http://127.0.0.1/")
            assert page.status_code == 200 and "Local lab" in page.text
            assert (await api.get("health")).json()["status"] == "ok"
            assert (await api.get("http://127.0.0.1/catalog/catalog.sqlite3")).status_code == 404
            assert (await api.get("no-such-route")).status_code == 404

    asyncio.run(scenario())


def test_directional_workflow(tmp_path):
    import numpy as np
    from evidenceguard.directional import RidgeSettings, segment_ridges
    from evidenceguard.efficiency import refine_efficient

    pixels = np.random.default_rng(83).integers(140,180,(96,128), dtype=np.uint8)
    pixels[:, 30:33] = 65
    settings = dict(detector="directional", min_span=52, low=1.2, high=3.1)
    config = RidgeSettings(1.2,3.1,52)
    expected, _ = refine_efficient(pixels, settings=config)

    async def scenario():
        async with client(tmp_path) as (api, _):
            async def send(array):
                buf = BytesIO()
                Image.fromarray(array).save(buf, "PNG")
                response = await api.post("images", files={"file": ("source.png",buf.getvalue())})
                return response.json()["id"]

            async def run(**values):
                record = await wait(api, await api.post("runs",json=values))
                assert record["status"] == "completed", record
                assert record["request"]["settings"] == settings
                return record, "runs/"+record["id"]+"/artifacts/"

            key = await send(pixels)
            mask = await send(np.uint8(pixels < 100)*255)
            for bad in (dict(settings, min_span=0), dict(settings, high=1),
                        dict(settings, radius=3), dict(detector="unknown")):
                response = await api.post("runs",json=dict(kind="analysis", image_id=key,settings=bad))
                assert response.status_code == 422
            _, folder = await run(kind="analysis",image_id=key,settings=settings)
            inferred = Image.open(BytesIO((await api.get(folder+"mask.png")).content))
            np.testing.assert_array_equal(np.asarray(inferred)>0,segment_ridges(pixels,config).pixels)
            row, folder = await run(kind="adaptive",image_id=key, settings=settings)
            data = (await api.get(folder+"result.egtc")).content
            assert data == expected
            report = (await api.get(folder+"report.json")).json()
            assert report["controls"]["policy"] == "verified_compaction_v1"
            assert report["controls"]["compaction"]["input_bytes"] >= len(data)
            assert report["accounting"]["total_bytes"] == row["summary"]["encoded_bytes"] == len(data)
            _, folder = await run(kind="verify",image_id=key,reconstruction_id=row["id"],annotation_id=mask)
            checks = (await api.get(folder+"verification.json")).json()["comparisons"]
            assert checks["preservation"] == report["verification"]
            assert "annotation_vs_reconstruction" in checks
            _, folder = await run(kind="benchmark", image_ids=[key], annotation_ids=[mask],
                                  qualities=[45],caps=[32000],settings=settings)
            result = (await api.get(folder+"results.json")).json()
            assert result["metadata"]["segmentation"] == settings
            assert {r["method"] for r in result["candidates"]} == {"jpeg","static","uniform","adaptive"}
            adaptive = [r for r in result["candidates"] if r["method"]=="adaptive"]
            assert all(r["policy"]=="verified_compaction_v1" and r["input_bytes"]>=r["total_bytes"]
                       for r in adaptive)
            assert (await api.get(folder+"image-001/adaptive-standard-q045.egtc")).content == expected
    asyncio.run(scenario())
