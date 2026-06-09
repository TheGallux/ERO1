"""
Solver utilities for the snow removal problem.
"""

from utils.logger import get_logger
from utils.cycles import cycle_len, cycle_time, cycle_cost

logger = get_logger(__name__)


def split_cycles(graph, cycle_, n: int) -> list:
    """
    Split an Eulerian tour into sub-cycles.
    
    Strategy:
    1. Traverse the Eulerian cycle.
    2. Cut when we revisit the start node of the current sub-cycle.
    3. This produces valid cycles (start == end).
    4. Merge adjacent cycles if cheaper.
    """

    sub_cycles = _greedy_split(cycle_)
    logger.info("Initial split produced %d sub-cycles.", len(sub_cycles))

    #sub_cycles = _merge_cycles(graph, sub_cycles)

    lengths = [cycle_len(graph, sc) for sc in sub_cycles]
    times = [cycle_time(graph, sc) for sc in sub_cycles]
    
    logger.debug("Sub-cycle lengths (m): %s", lengths)
    logger.debug("Sub-cycle times (h):  %s", times)
    if len(lengths) > 1:
        from statistics import stdev
        logger.debug("Std dev of lengths: %.2f", stdev(lengths))

    return sub_cycles


def _greedy_split(cycle_) -> list:
    """
    Cut the Eulerian cycle into valid sub-cycles.
    
    We traverse and cut ONLY when we return to the start node.
    This guarantees each sub-cycle is a valid cycle (starts and ends at same node).
    """
    sub_cycles = []
    current_cycle = []

    for edge in cycle_:
        u, v, k = edge

        if not current_cycle:
            current_cycle.append(edge)
            continue

        start_node = current_cycle[0][0]

        if v == start_node:
            current_cycle.append(edge)
            sub_cycles.append(current_cycle)
            current_cycle = []
        else:
            current_cycle.append(edge)

    if current_cycle:
        if sub_cycles:
            sub_cycles[-1].extend(current_cycle)
        else:
            sub_cycles.append(current_cycle)

    return sub_cycles

'''
def _merge_cycles(graph, sub_cycles: list) -> list:
    """
    Merge adjacent cycles if the merged cycle is cheaper.
    """
    if len(sub_cycles) <= 1:
        return sub_cycles

    merged = []
    i = 0

    while i < len(sub_cycles):
        if i == len(sub_cycles) - 1:
            merged.append(sub_cycles[i])
            break

        cycle_a = sub_cycles[i]
        cycle_b = sub_cycles[i + 1]

        end_a = cycle_a[-1][1]
        start_b = cycle_b[0][0]
        end_b = cycle_b[-1][1]
        start_a = cycle_a[0][0]

        # Vérifie que les cycles sont adjacents et que le merged boucle
        if end_a == start_b and end_b == start_a:
            cost_a = cycle_cost(graph, cycle_a)
            cost_b = cycle_cost(graph, cycle_b)
            time_a = cycle_time(graph, cycle_a)

            merged_cycle = cycle_a + cycle_b
            cost_merged = cycle_cost(graph, merged_cycle)
            time_merge = cycle_time(graph, merged_cycle)


            if cost_merged < cost_a + cost_b and time_merge < 4:
                logger.debug("Merging cycles %d and %d saves %.2f",
                             i, i + 1, (cost_a + cost_b - cost_merged))
                merged.append(merged_cycle)
                i += 2
                continue

        merged.append(cycle_a)
        i += 1

    # Multiple passes
    if len(merged) < len(sub_cycles):
        return _merge_cycles(graph, merged)

    return merged
'''