"""Independent 8-bit tiles. A quality of None selects lossless PNG."""

from dataclasses import dataclass
from io import BytesIO
from typing import Iterator

import numpy as np
from PIL import Image

from evidenceguard.baselines.jpeg import encode_jpeg
from evidenceguard.images import Pixels, check_size, validate

MAX_TILES = 65536


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    width: int
    height: int

    @property
    def slices(self) -> tuple[slice, slice]:
        return slice(self.y, self.y + self.height), slice(self.x, self.x + self.width)


def grid(width: int, height: int, side: int) -> Iterator[Box]:
    check_size(height, width)
    if type(side) is not int or not 1 <= side <= 65500:
        raise ValueError("Tile side must be an integer from 1 to 65500")
    if len(range(0, width, side)) * len(range(0, height, side)) > MAX_TILES:
        raise ValueError("More than 65536 tiles. Increase the tile side")
    for y in range(0, height, side):
        for x in range(0, width, side):
            yield Box(x, y, min(side, width - x), min(side, height - y))


def encode_tile(pixels: Pixels, quality: int | None) -> bytes:
    if quality is not None:
        return encode_jpeg(pixels, quality)
    validate(pixels)
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, format="PNG", compress_level=6)
    return stream.getvalue()


def decode_tile(data: bytes, box: Box, channels: int, lossless: bool) -> Pixels:
    check_size(box.height, box.width)
    if channels not in (1, 3):
        raise ValueError("Invalid channel count")
    codec = "PNG" if lossless else "JPEG"
    if lossless:
        if data[24:25] != b"\x08" or not data.endswith(b"IEND\xaeB\x60\x82"):
            raise ValueError("Expected complete 8-bit PNG")
    elif not data.endswith(b"\xff\xd9"):
        raise ValueError("Incomplete JPEG")
    try:
        with Image.open(BytesIO(data), formats=[codec]) as im:
            if (im.size != (box.width, box.height)
                    or im.mode != ("L" if channels == 1 else "RGB")
                    or "transparency" in im.info or getattr(im, "is_animated", False)):
                raise ValueError("Tile does not match its declared geometry or mode")
            return np.array(im)
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid tile payload") from exc
