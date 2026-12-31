"""Entità base PVOutput DomHouse."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .uploader import PVOutputUploader


class PVOutputEntity(Entity):
    """Entità legata all'uploader."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, uploader: PVOutputUploader, key: str) -> None:
        self.uploader = uploader
        entry = uploader.entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="DomHouse.it",
            model="PVOutput Uploader",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=(
                f"https://pvoutput.org/intraday.jsp?sid={uploader.system_id}"
            ),
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.uploader.async_add_listener(self.async_write_ha_state)
        )
