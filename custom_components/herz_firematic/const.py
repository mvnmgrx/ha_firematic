"""Constants for the Herz firematic integration."""

import logging

DOMAIN = "herz_firematic"
LOGGER = logging.getLogger(__package__)

CONF_UNIT_ID = "unit_id"
DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
# Seconds between two polls
DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 1
MAX_SCAN_INTERVAL = 300

BOILER_TEMPERATURE = 40000

# Modules such as buffer tanks occupy slots of the same size. The slot is the number
# shown on the boiler display. The first value of an empty slot is 2.
MODULE_BASE = 41000
MODULE_SIZE = 40
MODULE_COUNT = 69
MODULE_EMPTY = 2

# The registers do not tell the type of a module, so the user adds each module as a
# subentry of one of these types.
CONF_SLOT = "slot"
MODULE_BUFFER_TANK = "buffer_tank"
MODULE_HEATING_CIRCUIT = "heating_circuit"

# Every address observed on a firematic 20-60, read only for diagnostics.
# Most of them have no known meaning yet. 24 registers of each module slot are used.
DIAGNOSTIC_ADDRESSES: tuple[int, ...] = (
    *range(40000, 40082, 2),
    *range(40100, 40176, 2),
    *range(40900, 40912, 2),
    *range(40914, 40932, 2),
    *(
        address
        for block in range(
            MODULE_BASE, MODULE_BASE + MODULE_COUNT * MODULE_SIZE, MODULE_SIZE
        )
        for address in range(block, block + 24, 2)
    ),
)
