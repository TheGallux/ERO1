"""
Main file.
Launch for each `DISTRICTS` form a `CITY` the solver.
"""


import sys
from os import environ
from pathlib import Path

from dotenv import load_dotenv
import osmnx as ox

from utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)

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

    stats = ox.stats.basic_stats(G)
    print('{')
    for i, (k, v) in enumerate(stats.items()):
        print(f"    '{k}': {v}", end='')

        if i == len(stats) - 1:
            print(',', end='')
        print()

    print('}')

    if display:
        ox.plot_graph(G)
    else:
        plot_path = Path(__file__).resolve().parent.parent / "output" \
            / f"graph_drive_{district}.png"
        plot_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Please find the output file in the output directory")
