"""Switch PVOutput DomHouse: invio automatico + abilitazione singoli valori."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import PVOutputConfigEntry
from .entity import PVOutputEntity
from .uploader import PVOutputUploader

_ICONS = {
    "v1": "mdi:solar-power-variant",
    "v2": "mdi:solar-power",
    "v3": "mdi:home-lightning-bolt-outline",
    "v4": "mdi:home-lightning-bolt",
    "v5": "mdi:thermometer",
    "v6": "mdi:sine-wave",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PVOutputConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    uploader = entry.runtime_data
    entities: list[SwitchEntity] = [PVOutputAutoSwitch(uploader)]
    entities += [PVOutputValueSwitch(uploader, k) for k in uploader.entities]
    async_add_entities(entities)


class _RestoreSwitch(PVOutputEntity, SwitchEntity, RestoreEntity):
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            self._set(last.state != STATE_OFF)

    def _set(self, value: bool) -> None:
        raise NotImplementedError

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set(False)
        self.async_write_ha_state()


class PVOutputAutoSwitch(_RestoreSwitch):
    """Abilita/disabilita l'invio automatico programmato."""

    _attr_translation_key = "invio_automatico"
    _attr_icon = "mdi:cloud-sync-outline"

    def __init__(self, uploader: PVOutputUploader) -> None:
        super().__init__(uploader, "invio_automatico")

    @property
    def is_on(self) -> bool:
        return self.uploader.auto_enabled

    def _set(self, value: bool) -> None:
        self.uploader.auto_enabled = value


class PVOutputValueSwitch(_RestoreSwitch):
    """Abilita/disabilita l'invio di un singolo valore (V1…V6)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, uploader: PVOutputUploader, key: str) -> None:
        super().__init__(uploader, f"invia_{key}")
        self._key = key
        self._attr_translation_key = f"invia_{key}"
        self._attr_icon = _ICONS[key]

    @property
    def is_on(self) -> bool:
        return self.uploader.value_enabled.get(self._key, True)

    def _set(self, value: bool) -> None:
        self.uploader.value_enabled[self._key] = value
