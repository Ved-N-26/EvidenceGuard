from io import BytesIO

import numpy as np
from PIL import Image

from evidenceguard.images import Pixels, check_size, validate


def encode_jpeg(pixels: Pixels, quality: int) -> bytes:
    validate(pixels)
    if type(quality) is not int or not 1 <= quality <= 100:
        raise ValueError("Quality must be an integer from 1 to 100")
    stream = BytesIO()
    Image.fromarray(pixels).save(
        stream, format="JPEG", quality=quality, subsampling=0,
        optimize=False, progressive=False,
    )
    return stream.getvalue()


def decode_jpeg(payload: bytes) -> Pixels:
    """Decode a baseline stream in its stored orientation."""
    try:
        with Image.open(BytesIO(payload), formats=["JPEG"]) as image:
            check_size(image.height, image.width)
            if image.mode not in ("L", "RGB"):
                raise ValueError("Unsupported JPEG mode")
            return np.array(image)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid JPEG stream") from exc
