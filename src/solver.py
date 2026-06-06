"""
Solver utilities for the snow removal problem.
"""

import math
import networkx as nx

from utils.logger import get_logger

logger = get_logger(__name__)

SPEED = 10.0  # km/h

FIXED_COST = 500.0
KM_COST = 1.1

HOUR_COST_1 = 1.1
HOUR_COST_2 = 1.3

edge = tuple[int, int, int]
cycle = list[edge]


def eulerian_cycle(graph: nx.MultiDiGraph) -> cycle:
    """
    Compute an Eulerian cycle.
    """
    return list(nx.eulerian_circuit(graph, keys=True))


def edge_length(graph: nx.MultiDiGraph, edge_: edge) -> float:
    """
    Length of an edge in meters.
    """
    u, v, k = edge_
    return float(graph[u][v][k].get("length", 0.0))


def edge_priority(graph: nx.MultiDiGraph, edge_: edge) -> float:
    """
    Priority of an edge.
    """
    u, v, k = edge_
    return float(graph[u][v][k].get("priority", 0.0))


def cycle_len(graph: nx.MultiDiGraph, cycle_: cycle) -> float:
    """
    Total length of a cycle in meters.
    """
    return sum(edge_length(graph, e) for e in cycle_)


def cycle_time(graph: nx.MultiDiGraph, cycle_: cycle) -> float:
    """
    Traversal time in hours.
    """
    length_km = cycle_len(graph, cycle_) / 1000.0
    return length_km / SPEED


def cycle_cost(graph: nx.MultiDiGraph, cycle_: cycle) -> float:
    """
    Cost of a route.
    """
    distance_km = cycle_len(graph, cycle_) / 1000.0
    hours = cycle_time(graph, cycle_)

    regular_hours = min(hours, 8)
    overtime_hours = max(hours - 8, 0)

    return (
        FIXED_COST
        + KM_COST * distance_km
        + HOUR_COST_1 * regular_hours
        + HOUR_COST_2 * overtime_hours
    )


def cycle_weight(graph: nx.MultiDiGraph, cycle_: cycle) -> float:
    """
    Weighted priority score.

    Earlier serviced streets contribute less than
    streets serviced later.
    """
    weight = 0.0

    for i, edge_ in enumerate(cycle_, start=1):
        weight += i * edge_priority(graph, edge_)

    return weight


def split_cycles(graph: nx.MultiDiGraph,cycle_: cycle,n: int) -> list[cycle]:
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