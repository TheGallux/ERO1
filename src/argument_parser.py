"""
Command-line argument parsing module.
    - fD: distance importance factor
    - fW: weight factor
    - fp: price factor

Exit codes:
    - 0: success / help message
    - 1: parsing error
    - 2: validation error
"""

import sys
from math import isclose

from utils.logger import get_logger

logger = get_logger(__name__)


def argument_parser(argc: int, argv: list[str]) -> dict[str, float]:
    """
    Parse command-line arguments and return the configured weights.
    """

    result = {
        "fD": 0.3,
        "fW": 0.5,
        "fp": 0.2,
    }

    order = {
        "-fD": "fD",
        "-fW": "fW",
        "-fp": "fp",
    }

    if argc == 2 and argv[1] == "--help":
        print(
            "USAGE: python src/main.py "
            "-fD <value> -fW <value> -fp <value>"
        )
        sys.exit(0)

    for i in range(1, argc, 2):
        key = order.get(argv[i])

        if key is None:
            logger.error(
                "Wrong argument. Expected either '--help', '-fD', '-fW' or "
                "'-fp' but got '%s'",
                argv[i]
            )
            sys.exit(1)

        if i + 1 >= argc:
            logger.error("Missing value for argument '%s'", argv[i])
            sys.exit(1)

        try:
            result[key] = float(argv[i + 1])
        except ValueError:
            logger.error(
                "Unable to convert '%s' to a float!",
                argv[i + 1]
            )
            sys.exit(1)

    validator(result)

    return result


def validator(weights: dict[str, float]) -> None:
    """
    Validate routing weights.
    """

    for name, value in weights.items():
        if value < 0:
            logger.error("%s is negative!", name)
            sys.exit(2)

        if value > 1:
            logger.error("%s is greater than 1!", name)
            sys.exit(2)

    if not isclose(sum(weights.values()), 1.0, rel_tol=1e-9):
        logger.error(
            "fD + fW + fp must equal 1 "
            "(current sum: %.6f)",
            sum(weights.values())
        )
        sys.exit(2)
