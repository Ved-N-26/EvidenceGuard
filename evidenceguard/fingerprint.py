"""Geometry and topology of an 8-connected foreground on a square grid."""

from dataclasses import dataclass
from math import sqrt

import numpy as np
from scipy import ndimage as ndi
from skimage.measure import regionprops
from skimage.morphology import skeletonize

from evidenceguard.segmentation import Binary, CONNECTIVITY, Mask


@dataclass(frozen=True)
class Component:
    label: int
    bbox_rc: tuple[int, int, int, int]
    centroid_rc: tuple[float, float]
    area: int
    perimeter: int
    extent: float
    eccentricity: float
    euler: int
    length: float
    endpoints: int
    junctions: int


@dataclass(frozen=True)
class Fingerprint:
    source: str
    component_count: int
    area: int
    perimeter: int
    euler: int
    holes: int
    length: float
    endpoints: int
    junctions: int
    components: tuple[Component, ...]


def _graph(skeleton: Binary) -> tuple[float, int, int]:
    """Count each undirected edge once and omit diagonal corner shortcuts."""
    degree = np.zeros(skeleton.shape, dtype=np.uint8)
    horizontal = skeleton[:, :-1] & skeleton[:, 1:]
    vertical = skeleton[:-1] & skeleton[1:]
    degree[:, :-1] += horizontal
    degree[:, 1:] += horizontal
    degree[:-1] += vertical
    degree[1:] += vertical
    axial = np.count_nonzero(horizontal) + np.count_nonzero(vertical)

    a, b = skeleton[:-1, :-1], skeleton[:-1, 1:]
    c, d = skeleton[1:, :-1], skeleton[1:, 1:]
    down = a & d & ~(b | c)
    up = b & c & ~(a | d)
    degree[:-1, :-1] += down
    degree[1:, 1:] += down
    degree[:-1, 1:] += up
    degree[1:, :-1] += up
    diagonal = np.count_nonzero(down) + np.count_nonzero(up)
    _, junctions = ndi.label(degree >= 3, structure=CONNECTIVITY)
    return float(axial + sqrt(2) * diagonal), int(np.count_nonzero(degree == 1)), int(junctions)


def fingerprint(mask: Mask) -> Fingerprint:
    labels, count = ndi.label(mask.pixels, structure=CONNECTIVITY)
    parts: list[Component] = []
    for region in regionprops(labels, cache=False):
        binary = region.image
        area = int(region.area)
        shared = (np.count_nonzero(binary[:, :-1] & binary[:, 1:])
                  + np.count_nonzero(binary[:-1] & binary[1:]))
        length, endpoints, junctions = _graph(skeletonize(binary, method="zhang"))
        parts.append(Component(
            label=int(region.label), bbox_rc=tuple(map(int, region.bbox)),
            centroid_rc=tuple(map(float, region.centroid)), area=area,
            perimeter=4 * area - 2 * int(shared), extent=float(region.extent),
            eccentricity=float(region.eccentricity), euler=int(region.euler_number),
            length=length, endpoints=endpoints, junctions=junctions,
        ))
    euler = sum(p.euler for p in parts)
    return Fingerprint(
        source=mask.source, component_count=count, area=sum(p.area for p in parts),
        perimeter=sum(p.perimeter for p in parts), euler=euler, holes=count - euler,
        length=sum((p.length for p in parts), 0.0),
        endpoints=sum(p.endpoints for p in parts), junctions=sum(p.junctions for p in parts),
        components=tuple(parts),
    )
