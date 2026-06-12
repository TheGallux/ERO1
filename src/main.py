"""
Main file.
Launch for each `DISTRICTS` form a `CITY` the solver.
"""

from statistics import stdev, mean, quantiles
import sys
from os import environ
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv
import osmnx as ox
import networkx as nx

from argument_parser import argument_parser
from depot import anchor_subcycles_to_depot
from enrich_graph import enrich_graph
from eulerize import eulerize
from utils.logger import get_logger
from utils.plotter import plot_priority, display_cycles
from utils.pretty_print import pretty_print
from utils.cycles import cycle_len, cycle_time, cycle_weight, cycle_cost, \
    expand_cycle
from utils.districts import parse_districts, depot_node_from_coords
from solver import split_cycles, starting_points

load_dotenv()
logger = get_logger(__name__)


# Load environment variables

city = environ.get("CITY", None)
if city is None:
    logger.error("Environment variable `CITY` is not set!")
    sys.exit(78)

districts = environ.get("DISTRICTS", None)
if districts is None:
    logger.error("Environment variable `DISTRICTS` is not set!")
    sys.exit(78)

districts = parse_districts(districts)
if len(districts) == 0:
    logger.error("Environment variable `DISTRICTS` is empty or not separated "
                 "by `|`!")
    sys.exit(78)

display = environ.get("DISPLAY_OR_SAVE", "DISPLAY") == "DISPLAY"


def main():
    """
    Entry point of the application.

    Executes the full processing pipeline for each district defined in the
    environment configuration:

        1. Load and project a road network graph from OpenStreetMap.
        2. Eulerize the graph for route feasibility.
        3. Enrich the graph with POI-based priority weights.
        4. Compute an Eulerian cycle.
        5. Decompose the cycle into sub-routes.
        6. Optimize starting points for each sub-route.
        7. Export or visualize final results.

    The function relies on global configuration:
        - CITY
        - DISTRICTS
        - DISPLAY_OR_SAVE
    """

    arguments = argument_parser(len(sys.argv), sys.argv)
    to_display = pretty_print(arguments).split('\n')
    for line in to_display:
        logger.debug(line)

    logger.info("Starting solver on %d districts.", len(districts))
    for district, depot_lat, depot_lon in districts:
        logger.info("Displaying district `%s`:", district)

        # 1. Get graph
        graph = ox.graph_from_place(f"{district},{city}", network_type="drive")
        graph = ox.project_graph(graph)  # Graph now uses CRS coordinates

        # ?. Print stats (optional)
        stats = ox.stats.basic_stats(graph)
        to_display = pretty_print(stats).split('\n')
        for line in to_display:
            logger.debug(line)

        # 2. Enrich graph with priorities
        enrich_graph(graph, district,
                     stats["edge_length_avg"] * (stats["n"] / 200))
        render_step_n_graph(graph, district, 2)

        # 3. Eulerize the graph.
        graph_euler = eulerize(graph)
        render_step_n_graph(graph_euler, district, 3)

        # 4. Find an eulerian cycle
        eulerian_cycle = list(nx.eulerian_circuit(graph_euler, keys=True))

        # 5. Break down the cycle into smaller cycle
        sub_cycles = split_cycles(
            graph_euler,
            eulerian_cycle,
            stats["intersection_count"],
            # arguments,
        )

        logger.debug("Standard deviation of %d sub-cycles: %s",
                     len(sub_cycles),
                     stdev([cycle_len(graph_euler, s) for s in sub_cycles]))

        # 6–7. Starting point: depot anchoring or heuristic rotation.
        if depot_lat is not None and depot_lon is not None:
            depot_node = depot_node_from_coords(graph, depot_lat, depot_lon)
            logger.info(
                "Depot for `%s`: node %d (%.6f, %.6f)",
                district,
                depot_node,
                depot_lat,
                depot_lon,
            )
            logger.info(
                "Anchoring %d sub-cycles to depot node %d",
                len(sub_cycles),
                depot_node,
            )
            sub_cycles = anchor_subcycles_to_depot(
                graph_euler,
                sub_cycles,
                depot_node,
            )
        else:
            logger.info(
                "No depot coordinates for `%s`; using heuristic starting points",
                district,
            )
            starts = starting_points(
                graph_euler,
                eulerian_cycle,
                arguments,
                sub_cycles,
            )
            for index, (start_idx, _) in enumerate(starts):
                cycle = sub_cycles[index]
                sub_cycles[index] = cycle[start_idx:] + cycle[:start_idx]
            logger.debug("Heuristic starting points: %s", starts)

        # ?. Prints statistics. (optional)
        for category, function in zip(["length", "time", "priority", "cost"],
                                      [cycle_len, cycle_time, cycle_weight,
                                       cycle_cost]):
            logger.info("Statitics on %s of each sub-cycle.", category)
            data = [function(graph_euler, cycle) for cycle in sub_cycles]
            logger.info("Mean: %s", mean(data))
            logger.info("Standard deviation: %s", stdev(data))
            logger.info("1st quantile, median, 3rd quantile: %s",
                        quantiles(data, n=4))
            logger.info("Min, Max: %s, %s", min(data), max(data))
            logger.info("")

        # 8. Turn virtual edges back into real node paths.
        for i, sub_cycle in enumerate(sub_cycles):
            sub_cycles[i] = expand_cycle(graph_euler, sub_cycle)

        # 9. Show the user / output in a file results.
        display_cycles(graph, sub_cycles, district)


def render_step_n_graph(graph, district: str, level: int) -> None:
    """
    Renders the enriched graph for step N of the pipeline.

    Depending on configuration, the graph is either:
        - displayed interactively, or
        - saved to disk as an image file.

    Output location (if saved):
        output/<district>/step2.png
    """

    if display:
        plot_priority(graph)

    else:
        plot_path = Path(__file__).resolve().parent.parent / "output" \
            / district / f"step{level}.png"
        plot_path.parent.mkdir(parents=True, exist_ok=True)
        plot_priority(graph, plot_path)

    logger.info("Finished rendering step `%d` `%s`", level, district)


if __name__ == "__main__":
    start_time = perf_counter()
    logger.info("Program starting.")

    main()

    end_time = perf_counter()
    time_elapsed = end_time - start_time

    input("Press Enter to quit...")

    logger.info("Program finished in %d min %d sec.", time_elapsed // 60,
                time_elapsed % 60)
