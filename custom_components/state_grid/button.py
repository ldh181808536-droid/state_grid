"""Manual refresh button for State Grid."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data_client = hass.data.get(DOMAIN)
    coordinator = getattr(data_client, "coordinator", None)
    if coordinator is None:
        return
    async_add_entities([StateGridRefreshButton(coordinator, entry)])


class StateGridRefreshButton(ButtonEntity):
    """Force an immediate State Grid refresh."""

    _attr_has_entity_name = True
    _attr_name = "立即刷新"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_manual_refresh"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "state_grid")},
            name="国家电网",
            manufacturer="国家电网",
            model="网上国网",
        )

    async def async_press(self) -> None:
        await self.coordinator.async_manual_refresh()
