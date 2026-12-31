"""Binary sensor 'Problema invio' PVOutput DomHouse."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PVOutputConfigEntry
from .entity import PVOutputEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PVOutputConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([PVOutputProblemSensor(entry.runtime_data)])


class PVOutputProblemSensor(PVOutputEntity, BinarySensorEntity):
    """Acceso quando gli invii falliti consecutivi raggiungono la soglia."""

    _attr_translation_key = "problema_invio"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, uploader) -> None:
        super().__init__(uploader, "problema_invio")

    @property
    def is_on(self) -> bool:
        return self.uploader.problem

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        u = self.uploader
        return {
            "invii_falliti": u.consecutive_failures,
            "soglia": u.fail_threshold,
            "primo_fallimento": u.failure_since.isoformat() if u.failure_since else None,
            "ultimo_esito": u.result,
            "messaggio": u.message,
            "ultimo_invio_ok": u.last_upload.isoformat() if u.last_upload else None,
        }
