"""
Anchor snow-removal sub-cycles to a depot node.
"""

import networkx as nx

from utils.cycles import Cycle, Edge
from utils.logger import get_logger

logger = get_logger(__name__)


def nodes_in_cycle(cycle: Cycle) -> set[int]:
    """Return all nodes incident to edges in ``cycle``."""

    nodes: set[int] = set()
    for u, v, _ in cycle:
        nodes.add(u)
        nodes.add(v)
    return nodes


def shortest_path_edges(
    graph: nx.MultiDiGraph,
    source: int,
    target: int,
) -> Cycle:
    """
    Shortest node path as a list of graph edges ``(u, v, k)``.
    """

    if source == target:
        return []

    path = nx.shortest_path(
        graph,
        source=source,
        target=target,
        weight="length",
    )
    edges: Cycle = []
    for u, v in zip(path[:-1], path[1:]):
        parallel = graph[u][v]
        key = min(
            parallel,
            key=lambda k: float(parallel[k].get("length", 0.0)),
        )
        edges.append((u, v, key))
    return edges


def nearest_cycle_node(
    graph: nx.MultiDiGraph,
    cycle: Cycle,
    depot: int,
) -> int:
    """
    Node of ``cycle`` closest to ``depot`` along the road network.
    """

    candidates = nodes_in_cycle(cycle)
    distances = nx.single_source_dijkstra_path_length(
        graph,
        depot,
        weight="length",
    )
    reachable = [node for node in candidates if node in distances]
    if not reachable:
        raise ValueError(
            f"No path from depot node {depot} to sub-cycle nodes"
        )
    return min(reachable, key=lambda node: distances[node])


def rotate_cycle(cycle: Cycle, start: int) -> Cycle:
    """
    Rotate a cyclic edge list so the first edge leaves ``start``.
    """

    for index, (u, _, _) in enumerate(cycle):
        if u == start:
            return cycle[index:] + cycle[:index]
    raise ValueError(
        f"Node {start} has no outgoing edge in sub-cycle"
    )


def _close_at_node(
    graph: nx.MultiDiGraph,
    cycle: Cycle,
    node: int,
) -> Cycle:
    """Append a shortest path from the last node to ``node`` when needed."""

    if not cycle or cycle[-1][1] == node:
        return cycle
    return cycle + shortest_path_edges(graph, cycle[-1][1], node)


def anchor_subcycle_to_depot(
    graph: nx.MultiDiGraph,
    cycle: Cycle,
    depot: int,
) -> Cycle:
    """
    Build a depot-anchored route for one sub-cycle.

    If ``depot`` belongs to the sub-cycle, rotate so the tour starts there.
    Otherwise prepend ``depot -> nearest`` and append ``nearest -> depot``,
    with the sub-cycle rotated to start at that nearest node.
    """

    if not cycle:
        return cycle

    cycle_nodes = nodes_in_cycle(cycle)

    if depot in cycle_nodes:
        anchored = rotate_cycle(cycle, depot)
        return _close_at_node(graph, anchored, depot)

    nearest = nearest_cycle_node(graph, cycle, depot)

    outbound = shortest_path_edges(graph, depot, nearest)
    anchored = rotate_cycle(cycle, nearest)
    anchored = _close_at_node(graph, anchored, nearest)
    inbound = shortest_path_edges(graph, nearest, depot)
    return outbound + anchored + inbound


def anchor_subcycles_to_depot(
    graph: nx.MultiDiGraph,
    sub_cycles: list[Cycle],
    depot: int,
) -> list[Cycle]:
    """Anchor every sub-cycle to the same depot node."""

    anchored: list[Cycle] = []
    for nb, cycle in enumerate(sub_cycles, start=1):
        if not cycle:
            anchored.append(cycle)
            continue

        previous_len = len(cycle)
        cycle_nodes = nodes_in_cycle(cycle)
        if depot in cycle_nodes:
            logger.info(
                "%d cycle contains starting point - Rotating...",
                nb,
            )
        anchored_cycle = anchor_subcycle_to_depot(graph, cycle, depot)
        if depot not in cycle_nodes:
            logger.info(
                "%d cycle - Added %d edges to link with the starting point",
                nb,
                len(anchored_cycle) - previous_len,
            )
        anchored.append(anchored_cycle)
    return anchored
