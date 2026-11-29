"""Shared geometry helpers: WGS84 <-> meter-accurate buffering.

Buffering in raw WGS84 degrees would distort distances (a degree of
longitude shrinks toward the poles), so perimeters are reprojected to a
CONUS-scale equal-area CRS before buffering, then back to WGS84 for storage
and querying. EPSG:5070 (NAD83 / Conus Albers) is standard for US-wide work
and is accurate enough for these buffer bands - they're literature-grounded
approximations already, not survey-precision figures.
"""

import math

from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform
from pyproj import Transformer

_WGS84 = "EPSG:4326"
_CONUS_ALBERS = "EPSG:5070"

_to_albers = Transformer.from_crs(_WGS84, _CONUS_ALBERS, always_xy=True).transform
_to_wgs84 = Transformer.from_crs(_CONUS_ALBERS, _WGS84, always_xy=True).transform


def buffer_meters(perimeter_geojson: dict, meters: int) -> BaseGeometry:
    """Return a buffered polygon (in WGS84) around a GeoJSON geometry."""
    geom_wgs84 = shape(perimeter_geojson)
    geom_albers = transform(_to_albers, geom_wgs84)
    buffered_albers = geom_albers.buffer(meters)
    return transform(_to_wgs84, buffered_albers)


def to_albers(geometry: BaseGeometry) -> BaseGeometry:
    """Project a WGS84 geometry to CONUS Albers - needed for accurate area
    calculations (e.g. areal-weighted population intersection), since area
    in raw WGS84 degrees is meaningless."""
    return transform(_to_albers, geometry)


# Display-only simplification for overview maps (fire list / dashboard /
# Map page). Full-resolution NIFC perimeters made GET /api/fires ~55 MB for
# ~375 fires - the backend's main memory cost on Railway, and an ~8s page
# load. Tolerance scales with each fire's size (0.5% of the square root of
# its area, capped at ~50m), so small fires keep their shape: measured on the
# live data 2026-11-29 it cut the payload ~57.7 MB -> ~3.3 MB with no fire's
# area changing by more than 0.5%. Never used for exposure, SAR or Fire
# Detail - those always read the full `perimeter`.
DISPLAY_TOLERANCE_FRACTION = 0.005
DISPLAY_TOLERANCE_MAX_DEG = 0.0005
DISPLAY_COORD_DECIMALS = 5  # ~1m - finer is invisible on a web map


def _round_coords(coords):
    if coords and isinstance(coords[0], (list, tuple)):
        return [_round_coords(c) for c in coords]
    return [round(coords[0], DISPLAY_COORD_DECIMALS), round(coords[1], DISPLAY_COORD_DECIMALS)]


def simplify_for_display(perimeter_geojson: dict) -> dict:
    """Lightweight copy of a GeoJSON perimeter for overview maps. Falls back
    to the original geometry if simplification fails or empties it."""
    try:
        geom = shape(perimeter_geojson)
        tolerance = min(DISPLAY_TOLERANCE_MAX_DEG, math.sqrt(geom.area) * DISPLAY_TOLERANCE_FRACTION)
        simplified = geom.simplify(tolerance, preserve_topology=True)
        if simplified.is_empty:
            return perimeter_geojson
        out = mapping(simplified)
        return {"type": out["type"], "coordinates": _round_coords(out["coordinates"])}
    except Exception:
        return perimeter_geojson
