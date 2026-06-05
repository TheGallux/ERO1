"""
Functions to plot the graphes.
"""

import matplotlib as mpl
import osmnx as ox


def plot_priority(graph, plot_path=None):
    """
    Plots a graphes, using a heat map based on the `priority` key
    """
    vals = [d.get("priority", 0) for _, _, _, d in
            graph.edges(keys=True, data=True)]

    vmin, vmax = min(vals), max(vals)

    norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
    cmap = mpl.colormaps["plasma"]

    edge_colors = [cmap(norm(v)) for v in vals]

    if plot_path is None:
        ox.plot_graph(
            graph,
            edge_color=edge_colors,
            node_size=0.4,
            edge_linewidth=1.2,
        )
    else:
        ox.plot_graph(
            graph,
            edge_color=edge_colors,
            node_size=0.6,
            edge_linewidth=1.2,
            show=False,
            save=True,
            filepath=plot_path
        )
