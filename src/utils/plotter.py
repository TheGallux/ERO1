"""
Plotting utilities for graph visualization.
"""

from collections import defaultdict
from functools import partial

from pathlib import Path
import webbrowser

import folium
from branca.element import Element, MacroElement
from jinja2 import Template

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import osmnx as ox

from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread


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


_server_instance = None
_server_thread = None


def _serve_html(directory):
    global _server_instance, _server_thread

    if _server_instance is not None:
        return _server_instance, _server_thread

    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))

    _server_instance = ThreadingHTTPServer(
        ("localhost", 8000),
        handler,
    )

    _server_thread = Thread(
        target=_server_instance.serve_forever,
        daemon=True,
    )
    _server_thread.start()

    return _server_instance, _server_thread


def _add_map_controls(map_: folium.Map) -> None:
    """Add Select All and Debug toggles alongside the Folium layer control."""

    map_.get_root().html.add_child(Element("""
    <style>
        .leaflet-top.leaflet-right .leaflet-control-layers {
            margin-top: 72px;
        }
    </style>
    <div id="custom-map-controls" style="
        position: fixed; top: 12px; right: 52px; z-index: 10000;
        background: white; padding: 10px 12px; border-radius: 6px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.25); font: 13px/1.5 sans-serif;
    ">
        <label style="display:block;cursor:pointer;margin-bottom:6px;">
            <input type="checkbox" id="select-all-cycles"> Select All
        </label>
        <label style="display:block;cursor:pointer;">
            <input type="checkbox" id="debug-mode"> Debug
        </label>
    </div>
    """))

    macro = MacroElement()
    macro._template = Template("""
    {% macro script(this, kwargs) %}
    function overlayCheckboxes() {
        var panel = document.querySelector('.leaflet-control-layers-overlays');
        if (!panel) {
            return [];
        }
        return Array.from(panel.querySelectorAll('input[type=checkbox]'));
    }

    function setStepNumbersVisible(visible) {
        document.querySelectorAll('.step-number-marker').forEach(function(el) {
            el.style.display = visible ? '' : 'none';
        });
    }

    function syncSelectAllCheckbox() {
        var selectAll = document.getElementById('select-all-cycles');
        if (!selectAll) {
            return;
        }
        var boxes = overlayCheckboxes();
        if (boxes.length === 0) {
            return;
        }
        var checkedCount = boxes.filter(function(cb) { return cb.checked; }).length;
        selectAll.checked = checkedCount === boxes.length;
        selectAll.indeterminate = checkedCount > 0 && checkedCount < boxes.length;
    }

    document.getElementById('select-all-cycles').addEventListener('change', function() {
        var checked = this.checked;
        this.indeterminate = false;
        overlayCheckboxes().forEach(function(cb) {
            if (cb.checked !== checked) {
                cb.click();
            }
        });
    });

    document.getElementById('debug-mode').addEventListener('change', function() {
        setStepNumbersVisible(this.checked);
    });

    setStepNumbersVisible(false);

    var observer = new MutationObserver(syncSelectAllCheckbox);
    var layersPanel = document.querySelector('.leaflet-control-layers');
    if (layersPanel) {
        observer.observe(layersPanel, { childList: true, subtree: true, attributes: true });
    }

    overlayCheckboxes().forEach(function(cb) {
        cb.addEventListener('change', syncSelectAllCheckbox);
    });
    syncSelectAllCheckbox();
    {% endmacro %}
    """)
    map_.get_root().add_child(macro)


def display_cycles(graph, cycles, district):
    nodes, edges = ox.graph_to_gdfs(graph)
    if nodes.crs is not None and nodes.crs.to_string() != "EPSG:4326":
        nodes = nodes.to_crs(epsg=4326)
        edges = edges.to_crs(epsg=4326)
    center_lat = nodes.geometry.y.mean()
    center_lon = nodes.geometry.x.mean()
    m = folium.Map(location=[center_lat, center_lon], zoom_start=13, tiles="OpenStreetMap")

    edge_coords = {}
    for (u, v, k), row in edges.iterrows():
        geom = row.geometry
        if geom is not None:
            edge_coords[(u, v, k)] = [(pt[1], pt[0]) for pt in geom.coords]

    # Background edges — directly on m, not in LayerControl
    for coords in edge_coords.values():
        folium.PolyLine(coords, weight=1, color="gray", opacity=0.4).add_to(m)

    # Nodes — directly on m, not in LayerControl
    for node_id, row in nodes.iterrows():
        folium.CircleMarker(
            location=[row.geometry.y, row.geometry.x],
            radius=4, color="black", fill=True,
            fill_color="white", fill_opacity=0.8,
            tooltip=f"Node {node_id}",
        ).add_to(m)

    colors = [
        "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
        "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990",
        "#dcbeff", "#9a6324", "#fffac8", "#800000", "#aaffc3",
    ]

    for i, cycle in enumerate(cycles):
        closed_cycle = cycle + [cycle[0]]
        color = colors[i % len(colors)]

        node_steps = defaultdict(list)
        for step, (u, v) in enumerate(zip(closed_cycle[:-1], closed_cycle[1:])):
            node_steps[u].append(step + 1)

        cycle_layer = folium.FeatureGroup(name=f"Cycle {i + 1}", show=False)

        for step, (u, v) in enumerate(zip(closed_cycle[:-1], closed_cycle[1:])):
            coords = None
            for k in range(5):
                if (u, v, k) in edge_coords:
                    coords = edge_coords[(u, v, k)]
                    break
                if (v, u, k) in edge_coords:
                    coords = edge_coords[(v, u, k)]
                    break
            if coords is None:
                continue

            prior_visits = sum(
                1 for s, (pu, pv) in enumerate(zip(closed_cycle[:-1], closed_cycle[1:]))
                if s < step and (pu, pv) == (u, v)
            )
            edge_color = color if prior_visits == 0 else "#0000ff"

            folium.PolyLine(
                coords, weight=10 - prior_visits * 3, color=edge_color, opacity=1.0,
                tooltip=f"Cycle {i+1} — Step {step + 1}: ({u}→{v}) visit #{prior_visits + 1}",
            ).add_to(cycle_layer)

            all_steps = ",".join(str(s) for s in node_steps[u])
            bg_color = "#555555" if len(node_steps[u]) > 1 else color
            folium.Marker(
                location=coords[0],
                tooltip=f"Cycle {i+1} — Node {u} — steps: {all_steps}",
                icon=folium.DivIcon(
                    html=(
                        f'<div class="step-number-marker" style="font-size:11px;'
                        f'color:white;background:{bg_color};border-radius:6px;'
                        f'padding:4px 8px;white-space:nowrap;font-weight:bold;'
                        f'box-shadow:0 1px 3px rgba(0,0,0,0.4)">{all_steps}</div>'
                    ),
                    icon_size=(max(len(all_steps) * 8, 24), 24),
                    icon_anchor=(max(len(all_steps) * 4, 12), 12),
                )
            ).add_to(cycle_layer)

        cycle_layer.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    _add_map_controls(m)

    output = Path(__file__).resolve().parent.parent / "output"
    output.mkdir(parents=True, exist_ok=True)

    file_path = output / district / "map.html"
    file_path.parent.mkdir(parents=True, exist_ok=True)

    m.save(str(file_path))

    _serve_html(output)

    webbrowser.open(
        f"http://localhost:8000/{district}/map.html"
    )
