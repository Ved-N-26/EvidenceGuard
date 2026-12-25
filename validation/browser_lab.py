"""Serve the built lab with a throwaway SQLite catalog for the browser test."""
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

import numpy as np
from PIL import Image
import uvicorn

from evidenceguard.api import create_app


def main() -> None:
    if not Path("frontend/dist/index.html").exists():
        raise SystemExit("Build frontend/dist before running the browser test")
    with TemporaryDirectory() as temp, socket.socket() as sock:
        folder = Path(temp)
        image = np.random.default_rng(98).integers(120,180,(128,160),dtype=np.uint8)
        image[:, 43:46] = 54
        Image.fromarray(image).save(folder/"input.png")
        Image.fromarray(np.uint8(image < 100)*255).save(folder/"label.png")
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(create_app(folder/"db"), log_level="warning"))
        thread = Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                sleep(.05)
            if not server.started:
                raise RuntimeError("Test server unavailable")
            subprocess.run(["node","frontend/tests/browser.mjs",str(port),temp],check=True,timeout=240)
        finally:
            server.should_exit = True
            thread.join(15)


if __name__ == "__main__":
    main()
