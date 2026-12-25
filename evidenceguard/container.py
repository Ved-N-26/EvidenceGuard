"""EvidenceGuard tiled container v1. All integers are little endian."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from struct import Struct
from zlib import crc32

import numpy as np

from evidenceguard.images import Pixels, validate
from evidenceguard.tiles import Box, decode_tile, encode_tile, grid

MAGIC = b"EGTC"
VERSION = 1
HEADER = Struct("<4sBBHHHII")
ENTRY = Struct("<HHHHBBIII")
JPEG, PNG = 1, 2
MAX_BYTES = 256 * 1024 * 1024


@dataclass(frozen=True)
class Accounting:
    header_bytes: int
    index_bytes: int
    jpeg_bytes: int
    png_bytes: int
    total_bytes: int
    jpeg_tiles: int
    png_tiles: int


@dataclass(frozen=True)
class Entry:
    box: Box
    quality: int | None
    offset: int
    size: int


@dataclass(frozen=True)
class Directory:
    width: int
    height: int
    channels: int
    side: int
    entries: tuple[Entry, ...]
    accounting: Accounting


def encode(pixels: Pixels, side: int, qualities: Sequence[int | None]) -> bytes:
    """One row-major quality per tile. None selects PNG."""
    validate(pixels)
    height, width = pixels.shape[:2]
    boxes = list(grid(width, height, side))
    if len(qualities) != len(boxes):
        raise ValueError("Expected one quality per tile")
    channels = 1 if pixels.ndim == 2 else 3
    payloads = (encode_tile(pixels[box.slices], q)
                for box, q in zip(boxes, qualities, strict=True))
    return _assemble(width, height, channels, side, boxes, qualities, payloads)


def replace_tiles(data: bytes, source: Pixels, updates: dict[int, int | None]) -> bytes:
    """Upgrade selected tiles from the same original, retaining all other streams."""
    validate(source)
    d = inspect(data)
    if source.shape[:2] != (d.height, d.width) or source.ndim != (2 if d.channels == 1 else 3):
        raise ValueError("Original dimensions or mode mismatch")
    plan = [e.quality for e in d.entries]
    for index, q in updates.items():
        if type(index) is not int or not 0 <= index < len(plan):
            raise ValueError("Invalid tile index")
        old = plan[index]
        if old is None or (q is not None and (type(q) is not int or not old < q <= 100)):
            raise ValueError("Only strictly higher JPEG qualities or PNG upgrades are allowed")
        plan[index] = q
    payloads = (encode_tile(source[e.box.slices], plan[i]) if i in updates
                else data[e.offset:e.offset + e.size] for i, e in enumerate(d.entries))
    return _assemble(d.width, d.height, d.channels, d.side,
                     [e.box for e in d.entries], plan, payloads)


def _assemble(width: int, height: int, channels: int, side: int, boxes: Sequence[Box],
              qualities: Sequence[int | None], payloads: Iterable[bytes]) -> bytes:
    start = HEADER.size + len(boxes) * ENTRY.size
    data = bytearray(start)
    for i, (box, quality, payload) in enumerate(zip(boxes, qualities, payloads, strict=True)):
        if len(data) + len(payload) > MAX_BYTES:
            raise ValueError("Container exceeds 256 MiB")
        ENTRY.pack_into(data, HEADER.size + i * ENTRY.size,
                        box.x, box.y, box.width, box.height,
                        PNG if quality is None else JPEG, quality or 0,
                        len(data), len(payload), crc32(payload))
        data.extend(payload)
    HEADER.pack_into(data, 0, MAGIC, VERSION, channels, width, height, side, len(boxes), 0)
    checksum = crc32(memoryview(data)[:start])
    HEADER.pack_into(data, 0, MAGIC, VERSION, channels, width, height, side, len(boxes), checksum)
    return bytes(data)


def inspect(data: bytes) -> Directory:
    """Validate the complete directory and payload checksums before decompression."""
    if not HEADER.size <= len(data) <= MAX_BYTES:
        raise ValueError("Invalid container size")
    magic, version, channels, width, height, side, count, checksum = HEADER.unpack_from(data)
    if magic != MAGIC or version != VERSION or channels not in (1, 3):
        raise ValueError("Unsupported EGTC header")
    boxes = list(grid(width, height, side))
    cursor = HEADER.size + count * ENTRY.size
    if count != len(boxes) or cursor > len(data):
        raise ValueError("Invalid directory size")
    view = memoryview(data)
    prefix = HEADER.pack(magic, version, channels, width, height, side, count, 0)
    if crc32(view[HEADER.size:cursor], crc32(prefix)) != checksum:
        raise ValueError("Directory checksum mismatch")
    entries = []
    jpeg_bytes = png_bytes = jpeg_tiles = 0
    for i, box in enumerate(boxes):
        fields = ENTRY.unpack_from(data, HEADER.size + i * ENTRY.size)
        x, y, w, h, codec, q, offset, size, digest = fields
        if Box(x, y, w, h) != box:
            raise ValueError("Invalid tile geometry or order")
        if offset != cursor or size == 0 or offset + size > len(data):
            raise ValueError("Invalid tile bounds")
        if codec == JPEG and 1 <= q <= 100:
            jpeg_bytes += size
            jpeg_tiles += 1
        elif codec == PNG and q == 0:
            png_bytes += size
        else:
            raise ValueError("Invalid codec or quality")
        cursor += size
        if crc32(view[offset:cursor]) != digest:
            raise ValueError("Tile checksum mismatch")
        entries.append(Entry(box, q or None, offset, size))
    if cursor != len(data):
        raise ValueError("Unexpected trailing data")
    accounting = Accounting(HEADER.size, count * ENTRY.size, jpeg_bytes, png_bytes,
                            len(data), jpeg_tiles, count - jpeg_tiles)
    return Directory(width, height, channels, side, tuple(entries), accounting)


def decode(data: bytes) -> Pixels:
    directory = inspect(data)
    shape = (directory.height, directory.width)
    if directory.channels == 3:
        shape += (3,)
    pixels = np.empty(shape, dtype=np.uint8)
    for entry in directory.entries:
        payload = data[entry.offset:entry.offset + entry.size]
        pixels[entry.box.slices] = decode_tile(
            payload, entry.box, directory.channels, entry.quality is None)
    return pixels
