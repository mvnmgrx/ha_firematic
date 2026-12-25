"""Sensors of the Herz firematic integration."""

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BOILER_TEMPERATURE, DOMAIN
from .coordinator import HerzConfigEntry, HerzCoordinator

PARALLEL_UPDATES = 0

# The position in the list is the value the controller reports.
BOILER_STATES = [
    "after_reset",
    "off",
    "ready",
    "ignition_preparation",
    "pre_ventilation",
    "cold_start",
    "burn_on",
    "start_up",
    "control",
    "burn_out",
    "chimney_sweep",
    "lambda_calibration",
    "suction",
    "burner_cleaning",
    "ignition",
    "restart",
    "reheating",
    "warm_start",
    "waiting",
]


@dataclass(frozen=True, kw_only=True)
class HerzSensorDescription(SensorEntityDescription):
    """Describe a sensor and where to read it."""

    address: int


def _temperature(key: str, address: int) -> HerzSensorDescription:
    return HerzSensorDescription(
        key=key,
        translation_key=key,
        address=address,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    )


def _percentage(key: str, address: int) -> HerzSensorDescription:
    return HerzSensorDescription(
        key=key,
        translation_key=key,
        address=address,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    )


def _hours(key: str, address: int) -> HerzSensorDescription:
    return HerzSensorDescription(
        key=key,
        translation_key=key,
        address=address,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    )


SENSORS: tuple[HerzSensorDescription, ...] = (
    # Documented by Herz
    _temperature("boiler_temperature", BOILER_TEMPERATURE),
    _temperature("demand_temperature", 40002),
    HerzSensorDescription(
        key="boiler_state",
        translation_key="boiler_state",
        address=40004,
        device_class=SensorDeviceClass.ENUM,
        options=BOILER_STATES,
    ),
    _percentage("boiler_output", 40006),
    _temperature("return_temperature", 40008),
    _temperature("return_target_temperature", 40010),
    _temperature("flue_gas_temperature", 40012),
    _temperature("combustion_chamber_temperature", 40014),
    # Derived from measurements, see the README
    _percentage("oxygen", 40026),
    _percentage("oxygen_target", 40028),
    _percentage("carbon_dioxide", 40030),
    _percentage("carbon_dioxide_target", 40032),
    _hours("hours_nominal_load", 40044),
    _hours("hours_modulation", 40046),
    _hours("hours_partial_load", 40048),
    _hours("hours_burn_on_out", 40050),
    _hours("hours_boiler_running", 40052),
    _hours("hours_total", 40054),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HerzConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a sensor for every value the controller knows."""
    coordinator = entry.runtime_data
    async_add_entities(
        HerzSensor(coordinator, description)
        for description in SENSORS
        if description.address in coordinator.data
    )


class HerzSensor(CoordinatorEntity[HerzCoordinator], SensorEntity):
    """A value of the boiler."""

    _attr_has_entity_name = True
    entity_description: HerzSensorDescription

    def __init__(
        self, coordinator: HerzCoordinator, description: HerzSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            manufacturer="Herz",
            model="T-CONTROL",
            name="Herz firematic",
        )

    @property
    def native_value(self) -> StateType:
        """Return the scaled value."""
        raw = self.coordinator.data.get(self.entity_description.address)
        if raw is None:
            return None
        if self.entity_description.device_class is SensorDeviceClass.ENUM:
            return BOILER_STATES[raw] if 0 <= raw < len(BOILER_STATES) else None
        return raw / 10
