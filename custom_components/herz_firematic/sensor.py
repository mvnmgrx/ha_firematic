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
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .const import BOILER_TEMPERATURE, MODULE_BUFFER_TANK, MODULE_HEATING_CIRCUIT
from .coordinator import HerzConfigEntry
from .entity import HerzEntity, HerzEntityDescription, add_entities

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
class HerzSensorDescription(HerzEntityDescription, SensorEntityDescription):
    """Describe a sensor and how to scale its value."""

    scale: int = 10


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


def _service(key: str, address: int) -> HerzSensorDescription:
    """Describe a countdown in full hours."""
    return HerzSensorDescription(
        key=key,
        translation_key=key,
        address=address,
        scale=1,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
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
    # Compared with the boiler display
    _temperature("stoker_temperature", 40016),
    _percentage("induced_draft_fan", 40018),
    _percentage("secondary_air_damper", 40020),
    _percentage("induced_draft_fan_speed", 40022),
    _percentage("induced_draft_fan_target_speed", 40024),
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
    _service("service_1_remaining", 40076),
    _service("service_2_remaining", 40078),
)

# Compared with the boiler display. Addresses are relative to the slot of the module.
MODULE_SENSORS: dict[str, tuple[HerzSensorDescription, ...]] = {
    MODULE_BUFFER_TANK: (
        _temperature("top_temperature", 2),
        _temperature("bottom_temperature", 4),
        _temperature("outdoor_temperature", 6),
        _temperature("middle_temperature", 8),
        _temperature("demand_temperature", 14),
        _temperature("bottom_target_temperature", 16),
        _temperature("switchover_temperature", 18),
        _temperature("top_target_temperature", 20),
    ),
    MODULE_HEATING_CIRCUIT: (
        _temperature("flow_temperature", 2),
        _temperature("return_temperature", 4),
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HerzConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    add_entities(
        hass,
        entry,
        async_add_entities,
        HerzSensor,
        descriptions=SENSORS,
        module_descriptions=MODULE_SENSORS,
    )


class HerzSensor(HerzEntity, SensorEntity):
    """A reading of the boiler or one of its modules."""

    entity_description: HerzSensorDescription

    @property
    def native_value(self) -> StateType:
        """Return the scaled value."""
        if (raw := self.raw_value) is None:
            return None
        if self.entity_description.device_class is SensorDeviceClass.ENUM:
            return BOILER_STATES[raw] if 0 <= raw < len(BOILER_STATES) else None
        return raw / self.entity_description.scale
