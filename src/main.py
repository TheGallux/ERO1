"""
Main file.
Launch for each `DISTRICTS` form a `CITY` the solver.
"""

import sys
from os import environ
from pathlib import Path

from dotenv import load_dotenv
import osmnx as ox

from enrich_graph import enrich_graph
from utils.logger import get_logger
from utils.plotter import plot_priority
from utils.pretty_print import pretty_print

load_dotenv()
logger = get_logger(__name__)


# Environment variables

city = environ.get("CITY", None)
if city is None:
    logger.error("Environment variable `CITY` is not set!")
    sys.exit(1)

districts = environ.get("DISTRICTS", None)
if districts is None:
    logger.error("Environment variable `DISTRICTS` is not set!")
    sys.exit(1)

districts = districts.split('|')
if len(districts) == 0:
    logger.error("Environment variable `DISTRICTS` is empty or not separated "
                 "by `|`!")
    sys.exit(1)

display = environ.get("DISPLAY_OR_SAVE", "DISPLAY") == "DISPLAY"


for district in districts:
    logger.info("Displaying district `%s`:", district)

    G = ox.graph_from_place(f"{district},{city}", network_type="drive")
    G = ox.project_graph(G)

    stats = pretty_print(ox.stats.basic_stats(G)).split('\n')
    for line in stats:
        logger.debug(line)

    enrich_graph(G, district)
    if display:
        plot_priority(G)
    else:
        plot_path = Path(__file__).resolve().parent.parent / "output" \
            / f"graph_drive_{district}.png"
        plot_path.parent.mkdir(parents=True, exist_ok=True)
        plot_priority(G, plot_path)
        logger.info("Please find the output file in the output directory")

logger.info("Program finished.")
