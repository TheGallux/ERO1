"""
File for various calculations on edges, cycles et graphes.
"""

from math import log
from os import environ
import sys

from dotenv import load_dotenv
import networkx as nx

from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)


try:
    SPEED = int(environ["SP_SPEED"])
    assert SPEED > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SPEED` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SPEED` must be an integer!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SPEED` must be stricty positive!")

    sys.exit(78)

try:
    SP_COST_DAILY = float(environ["SP_COST_DAILY"])
    assert SP_COST_DAILY > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SP_COST_DAILY` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SP_COST_DAILY` must be number!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SP_COST_DAILY` must be stricty "
                     "positive!")

    sys.exit(78)

try:
    SP_COST_PER_KM = float(environ["SP_COST_PER_KM"])
    assert SP_COST_PER_KM > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SP_COST_PER_KM` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SP_COST_PER_KM` must be a number!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SP_COST_PER_KM` must be stricty"
                     "positive!")

    sys.exit(78)

try:
    SP_HOUR_THRESHOLD = int(environ["SP_HOUR_THRESHOLD"])
    assert SP_HOUR_THRESHOLD > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SP_HOUR_THRESHOLD` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SP_HOUR_THRESHOLD` must be an "
                     "integer!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SP_HOUR_THRESHOLD` must be stricty"
                     "positive!")

    sys.exit(78)

try:
    SP_COST_HOUR = float(environ["SP_COST_HOUR"])
    assert SP_COST_HOUR > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SP_COST_HOUR` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SP_COST_HOUR` must be a number!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SP_COST_HOUR` must be stricty "
                     "positive!")

    sys.exit(78)

try:
    SP_COST_OVERHOUR = float(environ["SP_COST_OVERHOUR"])
    assert SP_COST_OVERHOUR > 0
except (KeyError, ValueError, AssertionError) as exc:
    if isinstance(exc, KeyError):
        logger.error("Environment variable `SP_COST_OVERHOUR` is not set!")
    elif isinstance(exc, ValueError):
        logger.error("Environment variable `SP_COST_OVERHOUR` must be a "
                     "number!")
    elif isinstance(exc, AssertionError):
        logger.error("Environment variable `SP_COST_OVERHOUR` must be stricty "
                     "positive!")

    sys.exit(78)

Edge = tuple[int, int, int]
Cycle = list[Edge]


def edge_length(graph: nx.MultiDiGraph, edge_: Edge) -> float:
    """
    Length of an edge in meters.
    """
    u, v, k = edge_
    return float(graph[u][v][k].get("length", 0.0))


def edge_priority(graph: nx.MultiDiGraph, edge_: Edge) -> float:
    """
    Priority of an edge.
    """
    u, v, k = edge_
    return float(graph[u][v][k].get("priority", 0.0))


def cycle_len(graph: nx.MultiDiGraph, cycle_: Cycle) -> float:
    """
    Total length of a cycle in meters.
    """
    return sum(edge_length(graph, e) for e in cycle_)


def cycle_time(graph: nx.MultiDiGraph, cycle_: Cycle) -> float:
    """
    Traversal time in hours.
    """
    length_km = cycle_len(graph, cycle_) / 1000.0
    return length_km / SPEED


def cycle_cost(graph: nx.MultiDiGraph, cycle_: Cycle) -> float:
    """
    Cost of a route.
    """
    distance_km = cycle_len(graph, cycle_) / 1000.0
    hours = cycle_time(graph, cycle_)

    regular_hours = min(hours, SP_HOUR_THRESHOLD)
    overtime_hours = max(hours - SP_HOUR_THRESHOLD, 0)

    return (
        SP_COST_DAILY
        + SP_COST_PER_KM * distance_km
        + SP_COST_HOUR * regular_hours
        + SP_COST_OVERHOUR * overtime_hours
    )


def cycle_weight(graph: nx.MultiDiGraph, cycle_: Cycle) -> float:
    """
    Weighted priority score.

    Earlier serviced streets contribute less than
    streets serviced later.
    """
    weight = 0.0

    for i, edge_ in enumerate(cycle_, start=1):
        weight += log(i + 1) * edge_priority(graph, edge_)

    return weight


def sigmoide(x, k):
    """
    TODO: change name
    """
    return max(0, min(1, x / k))


def heuristic(graph: nx.MultiDiGraph, cycle_: Cycle,
              weights: dict[float], max_distance, max_cost) -> float:
    """
    H is the parameter we are minimizing.
    """

    return weights["fD"] * cycle_len(graph, cycle_) / max_distance \
        + weights["fW"] * sigmoide(cycle_weight(graph, cycle_), 700) \
        + weights["fp"] * cycle_cost(graph, cycle_) / max_cost


def expand_cycle(graph, cycle):
    """
    Replace virtual edges by a real path.
    """

    route = []

    for u, v, k in cycle:
        data = graph[u][v][k]

        if data.get("virtual", False):
            path = data["original_path"]

            if not route:
                route.extend(path)
            else:
                route.extend(path[1:])
        else:
            if not route:
                route.append(u)
            route.append(v)

    return route
