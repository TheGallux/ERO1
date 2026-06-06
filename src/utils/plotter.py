"""
Plotting utilities for graph visualization.
"""

from collections import defaultdict

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import osmnx as ox

# pylint: disable=too-many-locals
def plot_priority(graph, plot_path=None):
    """
    Plot a graph with edges colored according to their priority.
    """

    priorities = [
        d.get("priority", 0)
        for _, _, _, d in graph.edges(keys=True, data=True)
    ]

    if not priorities:
        raise ValueError("Graph contains no edges with priority data.")

    vmin, vmax = min(priorities), max(priorities)

    norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
    cmap = mpl.colormaps["plasma"]

    edges = list(graph.edges(keys=True, data=True))

    edge_groups = defaultdict(list)
    for idx, (u, v, _, _) in enumerate(edges):
        key = (u, v) if u <= v else (v, u)
        edge_groups[key].append(idx)

    curvature_offsets = [0.0, 0.25, -0.25, 0.5, -0.5]
    curvatures = [0.0] * len(edges)

    for group in edge_groups.values():
        if len(group) > 1:
            for rank, idx in enumerate(group):
                curvatures[idx] = curvature_offsets[rank %
                                                    len(curvature_offsets)]

    fig, ax = ox.plot_graph(
        graph,
        show=False,
        close=False,
        edge_color="none",
        node_size=1,
    )

    pos = {n: (d["x"], d["y"]) for n, d in graph.nodes(data=True)}

    for idx, (u, v, _, data) in enumerate(edges):
        x0, y0 = pos[u]
        x1, y1 = pos[v]

        priority = data.get("priority", 0)
        color = cmap(norm(priority))

        arrow = mpatches.FancyArrowPatch(
            (x0, y0),
            (x1, y1),
            connectionstyle=f"arc3,rad={curvatures[idx]}",
            color=color,
            linewidth=0.5,
            arrowstyle="-",
            zorder=2,
        )
        ax.add_patch(arrow)

    if plot_path:
        fig.savefig(plot_path, dpi=300, bbox_inches="tight")
        plt.close(fig)
    else:
        plt.show()
