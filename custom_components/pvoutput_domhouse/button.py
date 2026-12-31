"""Pulsante 'Invia ora'."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PVOutputConfigEntry
from .entity import PVOutputEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PVOutputConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([PVOutputSendNowButton(entry.runtime_data)])


class PVOutputSendNowButton(PVOutputEntity, ButtonEntity):
    """Invia subito i dati, anche con invio automatico spento."""

    _attr_translation_key = "invia_ora"
    _attr_icon = "mdi:cloud-upload"

    def __init__(self, uploader) -> None:
        super().__init__(uploader, "invia_ora")

    async def async_press(self) -> None:
        await self.uploader.async_upload()
