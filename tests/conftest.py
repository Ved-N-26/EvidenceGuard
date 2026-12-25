import numpy as np
import pytest

from evidenceguard.images import Pixels


@pytest.fixture
def crack() -> Pixels:
    y, x = np.indices((93, 127))
    surface = (180 + (7 * x + 11 * y) % 31).astype(np.uint8)
    surface[x == 40 + y // 3] = 15
    surface[(y >= 45) & (x == 100 - y)] = 35
    return surface
