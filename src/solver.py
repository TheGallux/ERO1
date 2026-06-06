import math
import networkx as nx
from utils.logger import get_logger
logger = get_logger(__name__)


SPEED = 10.0
FIXED_COST = 500.0
COST1 = 1.1 # per km
COST2 = 1.3 # after 8h

edge = tuple[int, int, int] # (u, v, key)
cycle = list[edge] # list of edges

def eulerian_cycle(graph: nx.MultiDiGraph) -> list[edge]:
    """
    Compute an Eulerian cycle in the given graph.
    """

    # pylint: disable=fixme
    return list(nx.eulerian_circuit(graph, keys=True))

def split_cycles(graph : nx.MultiDiGraph, cycle_ : cycle, n: int) -> list[cycle]:
    """
    Split a cycle into n sub-cycles of approximately equal length.
    This algo is wrong and should minimize the route weight
    """
    # pylint: disable=fixme
    if(n < 1 ):
        logger.error("Number of sub-cycles must be at least 1. Returning the original cycle.")
        raise ValueError("split_cycles failed")
    if( not cycle_):
        logger.warning("Input cycle is empty")
        return []
    
    total_length = sum(float(e[2].get("length", 0)) for e in cycle_) # sums lengths in cycle
    target_l = total_length / n
    cycles = []
    current_cycle = []
    current_distance = 0.0
    for(edge) in cycle_:
        current_cycle.append(edge)
        current_distance += float(graph[edge].get("length", 0.0))
        if(current_distance >= target_l and len(cycles) < n - 1):
            cycles.append(current_cycle)
            current_cycle = []
            current_distance = 0.0
    if current_cycle:
        cycles.append(current_cycle)
    n_ = sum(1 for c in cycles if c)
    if(n_ != len(cycles)):
        logger.warning("Some sub-cycles are empty")
    logger.info("The graph has been split into %d cycles. []", n_ ),
    return cycles

def cycle_len(cycle_ : cycle) -> float:
    """
    Compute the total length of a cycle D(c).
    """
    # pylint: disable=fixme
    return sum(float(e[2].get("length", 0)) for e in cycle_)

def cycle_time(cycle_ : cycle) -> float:
    """
    Compute the total time to traverse a cycle
    """
    # pylint: disable=fixme
    length_km = cycle_len(cycle_) / 1000.0
    time_hours = length_km / SPEED
    if time_hours <= 8:
        return FIXED_COST + COST1 * length_km
    else:
        return FIXED_COST + COST1 * 8 + COST2 * (length_km - 8 * SPEED)
    

def route_cost(cycle_: cycle) -> float:
    """
    P(c) = 500 + 1.1·D(c) + hourly_cost(⌈h⌉).
    """
    d = cycle_len(cycle_) / 1000.0
    h = math.ceil(cycle_time(cycle_) / 3600.0)
    regular = min(h, 8)
    overtime = max(h - 8, 0)
    return FIXED_COST + COST1 * d + COST1 * regular + COST2 * overtime

def route_weight(cycle_: cycle) -> float:
    """
    Compute the weight of a cycle
    """
    # pylint: disable=fixme
    W = 0.0
    k = 0
    for edge in cycle_:
        priority = edge[2].get("priority", 0.0)
        k +=1
        W += k*priority; # make sure its the rigth order in the cycle otherwise its wrong
    return W

