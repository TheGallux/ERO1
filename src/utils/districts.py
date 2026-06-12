"""
Parse district configuration and resolve depot coordinates on the graph.
"""

import re

import networkx as nx
import osmnx as ox
from shapely.geometry import Point
from osmnx.projection import project_geometry

DistrictConfig = tuple[str, float | None, float | None]

_DISTRICT_PATTERN = re.compile(r"^(.+?):\(([-\d.]+),\s*([-\d.]+)\)$")


def parse_districts(raw: str) -> list[DistrictConfig]:
    """
    Parse DISTRICTS from the environment.

    Supported forms per entry (``|``-separated):
        - ``Outremont:(45.52,-73.61)`` — name with depot ``(latitude, longitude)``
        - ``Outremont`` — name only, no depot anchoring
    """

    entries: list[DistrictConfig] = []
    for part in raw.split("|"):
        part = part.strip()
        if not part:
            continue
        match = _DISTRICT_PATTERN.match(part)
        if match:
            entries.append((
                match.group(1),
                float(match.group(2)),
                float(match.group(3)),
            ))
        else:
            entries.append((part, None, None))
    return entries


def depot_node_from_coords(
    graph: nx.MultiDiGraph,
    latitude: float,
    longitude: float,
) -> int:
    """
    Snap WGS84 ``(latitude, longitude)`` to the nearest graph node.
    """

    projected, _ = project_geometry(
        Point(longitude, latitude),
        crs="EPSG:4326",
        to_crs=graph.graph["crs"],
    )
    return int(ox.nearest_nodes(
        graph,
        X=projected.x,
        Y=projected.y,
    ))
