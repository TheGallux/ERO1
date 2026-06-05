# main.py

from os import environ
from dotenv import load_dotenv
import osmnx as ox

load_dotenv()

city = environ.get("CITY", None)
if city is None:
    print("Environment variable `CITY` is not set!")
    exit(1)

districts = environ.get("DISTRICTS", None)
if districts is None:
    print("Environment variable `DISTRICTS` is not set!")
    exit(1)

districts = districts.split('|')
if len(districts) == 0:
    print("Environment variable `DISTRICTS` is empty or not separated by `|`!")
    exit(1)

for district in districts:
    print(f"\nDisplaying district {district}:\n")

    G = ox.graph_from_place(f"{district},{city}", network_type="drive")

    stats = ox.stats.basic_stats(G)
    print('{')
    for i, (k, v) in enumerate(stats.items()):
        print(f"    '{k}': {v}", end='')

        if i == len(stats) - 1:
            print(',', end='')
        print()

    print('}')
plot_path = Path(__file__).resolve().parent.parent / "output" / "graph_drive.png"
plot_path.parent.mkdir(parents=True, exist_ok=True)
print("Please find the output file in the output directory")
    ox.plot_graph(G)
