"""
Solver utilities for the snow removal problem.
"""

import networkx as nx

from utils.logger import get_logger
from utils.cycles import Cycle, cycle_len, edge_length

logger = get_logger(__name__)


def split_cycles(graph: nx.MultiDiGraph, cycle_: Cycle, n: int) -> list[Cycle]:
    """
    Split an Eulerian tour into n routes
    of approximately equal distance.
    """

    if n <= 0:
        raise ValueError("n must be positive")

    if not cycle_:
        return []

    total_length = cycle_len(graph, cycle_)
    target_length = total_length / n

    routes = []
    current_route = []
    current_length = 0.0

    for edge_ in cycle_:
        current_route.append(edge_)
        current_length += edge_length(graph, edge_)

        if (
            current_length >= target_length
            and len(routes) < n - 1
        ):
            routes.append(current_route)
            current_route = []
            current_length = 0.0

    if current_route:
        routes.append(current_route)

    logger.info(
        "Split Eulerian tour into %d routes",
        len(routes)
    )

    return routes
