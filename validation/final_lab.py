"""Exercise the existing production bundle on read-only real validation fixtures."""
import argparse
import csv
import json
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

import uvicorn

from evidenceguard.api import create_app
from evidenceguard.trials import digest

CASES = {"cfd-balanced": ("001", "008", "061"), "deepcrack": ("11129", "11271-5", "IMG_5778-1")}


def fixtures() -> list[dict]:
    rows = []
    for name, keys in CASES.items():
        folder = Path("outputs")/name
        with (folder/"originals.csv").open(newline="") as f:
            source = {r["image"]:r for r in csv.DictReader(f)}
        for key in keys:
            paths = [folder/"inputs"/(key+ext) for ext in (".jpg", ".png")]
            hashes = [digest(p) for p in paths]
            if hashes != [source[key]["jpeg_sha256"], source[key]["mask_sha256"]]:
                raise ValueError("Source hash mismatch")
            rows.append(dict(dataset=name,key=key,paths=[p.as_posix() for p in paths],hashes=hashes))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--mode",choices=("workspace","batch","both"),default="both")
    args = parser.parse_args()
    cases = fixtures()
    args.output.mkdir(exist_ok=True)
    (args.output/"cases.json").write_text(json.dumps(cases,indent=2))
    with TemporaryDirectory() as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        app = create_app(Path(temp)/"db")
        server = uvicorn.Server(uvicorn.Config(app,log_level="warning"))
        thread = Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                sleep(.05)
            if not server.started:
                raise RuntimeError("Test server unavailable")
            subprocess.run(["node","frontend/tests/real_lab.mjs",str(sock.getsockname()[1]),
                            str(args.output),args.mode],check=True,timeout=3600)
        finally:
            server.should_exit=True
            thread.join(30)
    if cases != fixtures():
        raise RuntimeError("Source files changed")


if __name__=="__main__":
    main()
