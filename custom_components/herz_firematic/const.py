"""Constants for the Herz firematic integration."""

from datetime import timedelta
import logging

DOMAIN = "herz_firematic"
LOGGER = logging.getLogger(__package__)

CONF_UNIT_ID = "unit_id"
DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
SCAN_INTERVAL = timedelta(seconds=30)

BOILER_TEMPERATURE = 40000

# Every address observed on a firematic 20-60, read only for diagnostics.
# Most of them have no known meaning yet. From 41000 there are 69 module slots of
# 40 registers each, 24 of which are used. Empty slots start with the value 2.
DIAGNOSTIC_ADDRESSES: tuple[int, ...] = (
    *range(40000, 40082, 2),
    *range(40100, 40176, 2),
    *range(40900, 40912, 2),
    *range(40914, 40932, 2),
    *(
        address
        for block in range(41000, 43760, 40)
        for address in range(block, block + 24, 2)
    ),
)
