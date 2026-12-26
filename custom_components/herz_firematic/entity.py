"""Common parts of the entities of the Herz firematic integration."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_SLOT, DOMAIN, MODULE_BASE, MODULE_SIZE
from .coordinator import HerzConfigEntry, HerzCoordinator


@dataclass(frozen=True, kw_only=True)
class HerzEntityDescription(EntityDescription):
    """Describe an entity and where to read its value."""

    address: int


class HerzEntity(CoordinatorEntity[HerzCoordinator]):
    """A value of the boiler or one of its modules."""

    _attr_has_entity_name = True
    entity_description: HerzEntityDescription

    def __init__(
        self,
        coordinator: HerzCoordinator,
        description: HerzEntityDescription,
        unique_id_prefix: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{unique_id_prefix}_{description.key}"
        self._attr_device_info = device_info

    @property
    def raw_value(self) -> int | None:
        """Return the value as the controller reports it."""
        return self.coordinator.data.get(self.entity_description.address)


def add_entities[DescriptionT: HerzEntityDescription](
    hass: HomeAssistant,
    entry: HerzConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    entity_class: type[HerzEntity],
    *,
    descriptions: Iterable[DescriptionT],
    module_descriptions: Mapping[str, Iterable[DescriptionT]],
) -> None:
    """Add an entity for every value the controller knows."""
    coordinator = entry.runtime_data
    boiler = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="Herz",
        model="T-CONTROL",
        name="Herz firematic",
    )
    async_add_entities(
        entity_class(
            coordinator,
            description,
            entry.entry_id,
            DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}),
        )
        for description in descriptions
        if description.address in coordinator.data
    )
    for subentry in entry.subentries.values():
        start = MODULE_BASE + subentry.data[CONF_SLOT] * MODULE_SIZE
        device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            manufacturer="Herz",
            model="T-CONTROL module",
            model_id=f"i{subentry.data[CONF_SLOT]:03}",
            name=subentry.title,
            via_device_id=boiler.id,
        )
        async_add_entities(
            (
                entity_class(
                    coordinator,
                    replace(description, address=start + description.address),
                    subentry.subentry_id,
                    device_info,
                )
                for description in module_descriptions.get(subentry.subentry_type, ())
                if start + description.address in coordinator.data
            ),
            config_subentry_id=subentry.subentry_id,
        )
