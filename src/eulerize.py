"""
Eulerization module
"""

from math import hypot

import networkx as nx


def euclidean(u, v, pos: dict) -> float:
    """
    Compute the euclidian distance between two nodes using geographical data.
    """

    x1, y1 = pos[u]
    x2, y2 = pos[v]
    return hypot(x2 - x1, y2 - y1)


def eulerize(graph: nx.MultiDiGraph) -> (nx.MultiDiGraph, list[(int, int)]):
    """
    Return a copy of a MultiDiGraph with additional duplicate edges
    added so that in-degree == out-degree at every node.

    Assumes the graph is strongly connected.
    """

    graph_copy = graph.copy()

    deficit_out = []
    deficit_in = []

    for v in graph_copy.nodes:
        diff = graph_copy.out_degree(v) - graph_copy.in_degree(v)

        if diff > 0:
            deficit_in.extend([v] * diff)
        elif diff < 0:
            deficit_out.extend([v] * -diff)

    if len(deficit_in) != len(deficit_out):
        raise RuntimeError("Degree imbalance accounting failed")

    pos = {n: (data["x"], data["y"]) for n, data in graph.nodes(data=True)}
    for src, dst in zip(deficit_out, deficit_in):

        original_path = [src, dst]
        length = euclidean(src, dst, pos)

        try:
            path = nx.shortest_path(
                graph_copy,
                source=src,
                target=dst,
                weight="length",
                method="dijkstra",
            )

            original_path = path

            length = 0.0
            for u, v in zip(path[:-1], path[1:]):
                data = graph_copy.get_edge_data(u, v)
                edge_data = list(data.values())[0]
                length += edge_data.get("length", euclidean(u, v, pos))

        except nx.NetworkXNoPath:
            pass

        graph_copy.add_edge(
            src,
            dst,
            virtual=True,
            original_path=original_path,
            length=length,
        )

    return graph_copy
