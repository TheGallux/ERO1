"""
Enrich a graph, setting their weight to a tuple (distance, priority)
"""

from math import exp
import os
import osmnx as ox
import networkx as nx

from utils.logger import get_logger

logger = get_logger(__name__)


def enrich_graph(graph, district, length):
    """
    Enrich a graph to add the priority of edges, according to how close they
    are to a point of interest
    """
    city = os.environ["CITY"]

    # retrieve Points Of Interest
    logger.info("Fetching POIs for district=%s city=%s", district, city)
    tags = {
        "amenity": [
            "school",
            "doctors",
            "dentist",
        ],
        "railway": [
            "subway_entrance"
        ],
    }
    pois = ox.features_from_place(f"{district}, {city}", tags=tags)
    logger.info("Retrieved %d POIs", len(pois))

    # project to graph CRS
    pois = pois.to_crs(graph.graph["crs"])
    # geometry operations
    logger.debug("Computing representative point for POIs")
    pois["geometry"] = pois["geometry"].centroid

    # extract coordinates
    xs = pois.geometry.x.to_numpy()
    ys = pois.geometry.y.to_numpy()
    logger.debug("POI coordinate arrays size: %d", len(xs))

    logger.info("Computing multi source Dijkstra distance field")
    poi_dist = nx.multi_source_dijkstra_path_length(
        graph,
        sources=set(ox.nearest_nodes(graph, X=xs, Y=ys).tolist()),
        weight="length"
    )
    logger.debug("Distance field computed for %d nodes", len(poi_dist))

    logger.info("Enriching %d edges with priority weights",
                graph.number_of_edges())
    for u, v, _, data in graph.edges(keys=True, data=True):
        # Retrieves a precomputed priority score. If not found, returns a very
        #    large number as a fallback (1e^9)
        closest = min(poi_dist.get(u, 1_000_000_000),
                      poi_dist.get(v, 1_000_000_000))

        # Smoothes the priority to a number between 0 and 1.
        priority_penalty = exp(-closest / length)

        data["priority"] = priority_penalty

    priorities = [d["priority"] for _, _, _, d in
                  graph.edges(keys=True, data=True)]

    logger.info(
        "Graph enrichment complete, priority[min=%.4f max=%.4f avg=%.4f]",
        min(priorities),
        max(priorities),
        sum(priorities) / len(priorities)
    )
