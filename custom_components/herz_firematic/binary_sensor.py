"""Binary sensors of the Herz firematic integration."""

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MODULE_BUFFER_TANK
from .coordinator import HerzConfigEntry
from .entity import HerzEntity, HerzEntityDescription, add_entities

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HerzBinarySensorDescription(HerzEntityDescription, BinarySensorEntityDescription):
    """Describe a binary sensor and the bit it shows."""

    bit: int


def _bit(
    key: str,
    address: int,
    bit: int,
    device_class: BinarySensorDeviceClass | None = None,
) -> HerzBinarySensorDescription:
    return HerzBinarySensorDescription(
        key=key,
        translation_key=key,
        address=address,
        bit=bit,
        device_class=device_class,
    )


# Compared with the boiler display
BINARY_SENSORS: tuple[HerzBinarySensorDescription, ...] = (
    _bit("room_discharge", 40034, 5, BinarySensorDeviceClass.RUNNING),
    _bit("return_pump", 40036, 2, BinarySensorDeviceClass.RUNNING),
    _bit("lambda_probe_heating", 40038, 2),
    _bit("burn_back_flap_open", 40040, 2),
    _bit("burn_back_flap_closed", 40040, 3),
)

# Compared with the boiler display. Addresses are relative to the slot of the module.
MODULE_BINARY_SENSORS: dict[str, tuple[HerzBinarySensorDescription, ...]] = {
    MODULE_BUFFER_TANK: (
        _bit("charging_pump", 12, 2, BinarySensorDeviceClass.RUNNING),
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HerzConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    add_entities(
        hass,
        entry,
        async_add_entities,
        HerzBinarySensor,
        descriptions=BINARY_SENSORS,
        module_descriptions=MODULE_BINARY_SENSORS,
    )


class HerzBinarySensor(HerzEntity, BinarySensorEntity):
    """An input or output of the boiler or one of its modules."""

    entity_description: HerzBinarySensorDescription

    @property
    def is_on(self) -> bool | None:
        """Return whether the bit is set."""
        if (raw := self.raw_value) is None:
            return None
        return bool(raw >> self.entity_description.bit & 1)
