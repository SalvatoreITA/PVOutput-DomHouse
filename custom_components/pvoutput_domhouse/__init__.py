"""PVOutput DomHouse - invio dati fotovoltaico a PVOutput.org.

Salvatore Lentini · DomHouse.it
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .uploader import PVOutputUploader

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.SWITCH, Platform.BUTTON]

type PVOutputConfigEntry = ConfigEntry[PVOutputUploader]


async def async_setup_entry(hass: HomeAssistant, entry: PVOutputConfigEntry) -> bool:
    uploader = PVOutputUploader(hass, entry)
    entry.runtime_data = uploader

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    uploader.async_start()
    entry.async_on_unload(uploader.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PVOutputConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: PVOutputConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
