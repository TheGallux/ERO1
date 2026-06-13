"""
Solver utilities for the snow removal problem.
"""

import networkx as nx

from utils.cycles import cycle_len, cycle_cost, heuristic
from utils.logger import get_logger

logger = get_logger(__name__)


def split_cycles(
    graph,
    cycle_,
    intersection_count: int,
    weights: dict[str, float]
) -> list:
    """
    Split an Eulerian tour into sub-cycles.

    Strategy:
    1. Traverse the Eulerian cycle.
    2. Cut when we revisit the start node of the current sub-cycle.
    3. This produces valid cycles (start == end).
    4. Merge adjacent cycles if cheaper.
    """

    sub_cycles = _greedy_split(cycle_)
    logger.info("Initial split produced %d sub-cycles.", len(sub_cycles))

    logger.critical(int(34 * (weights["fW"] + weights["fp"])))
    sub_cycles = _merge_cycles(
        graph,
        sub_cycles,
        intersection_count // int(34 * (weights["fW"] + weights["fp"])))

    return sub_cycles


def _greedy_split(cycle_) -> list:
    """
    Cut the Eulerian cycle into valid sub-cycles.
    """

    sub_cycles = []
    current_cycle = []
    pos = {}

    for edge in cycle_:
        _, v, _ = edge

        current_cycle.append(edge)

        if v in pos:
            start_idx = pos[v]

            sub_cycles.append(current_cycle[start_idx:])

            current_cycle = current_cycle[start_idx + 1:]

            pos = {}
            for e in current_cycle:
                pos[e[1]] = len(pos)

        else:
            pos[v] = len(pos)

    if current_cycle:
        sub_cycles.append(current_cycle)

    return sub_cycles


def _merge_cycles(graph, sub_cycles, intersection_count):
    """
    Merge sub_cycles into intersection_count groups of roughly equal length.
    """

    if len(sub_cycles) <= intersection_count:
        return sub_cycles

    cycles = sub_cycles[:]

    merged = [cycles[i][:] for i in range(intersection_count)]

    for cycle in cycles[intersection_count:]:
        idx = min(
            range(len(merged)),
            key=lambda i: len(merged[i])
        )

        current = merged[idx]

        end_node = current[-1][1]
        start_node = cycle[0][0]

        if not graph.has_node(end_node) or not graph.has_node(start_node):
            raise ValueError(f"Invalid nodes: {end_node}, {start_node}")

        path = nx.shortest_path(
            graph,
            source=end_node,
            target=start_node,
            weight="length"
        )

        merged[idx].extend([(path[i], path[i + 1], 0) for i in
                            range(len(path)-1)])
        merged[idx].extend(cycle)

    return merged


def starting_points(graph, ec, weights, sub_cycles) -> list[(int, list)]:
    """
    Returns a list of the best starting points for each cycle and their index
    """

    ec_distance = cycle_len(graph, ec)
    ec_cost = cycle_cost(graph, ec)

    starts = [
        min(((i, heuristic(
            graph,
            cycle[i:] + cycle[:i],
            weights,
            ec_distance,
            ec_cost,
        )) for i in range(len(cycle))), key=lambda iv: iv[1])
        for cycle in sub_cycles
    ]

    return starts
