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


def eulerize(graph: nx.MultiDiGraph) -> tuple[nx.MultiDiGraph,
                                              list[tuple[int, int]]]:
    """
    Eulerization function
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

    unmatched_in = list(deficit_in)
    added_edges = []
    for src in deficit_out:
        dst = min(unmatched_in, key=lambda t: euclidean(src, t, pos))
        unmatched_in.remove(dst)

        try:
            path = nx.shortest_path(graph_copy, source=src, target=dst,
                                    weight="length", method="dijkstra")
            length = sum(
                list(graph_copy.get_edge_data(u, v).values())[0].get(
                    "length", euclidean(u, v, pos)
                )
                for u, v in zip(path[:-1], path[1:])
            )
        except nx.NetworkXNoPath:
            path = [src, dst]
            length = euclidean(src, dst, pos)

        graph_copy.add_edge(src, dst, virtual=True,
                            original_path=path, length=length)
        added_edges.append((src, dst))

    return graph_copy
