"""Sensori PVOutput DomHouse."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PVOutputConfigEntry
from .const import RESULT_OPTIONS
from .entity import PVOutputEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PVOutputConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    uploader = entry.runtime_data
    async_add_entities(
        [
            PVOutputLastUploadSensor(uploader),
            PVOutputResultSensor(uploader),
            PVOutputFailuresSensor(uploader),
        ]
    )


class PVOutputLastUploadSensor(PVOutputEntity, SensorEntity):
    """Data/ora dell'ultimo invio riuscito."""

    _attr_translation_key = "ultimo_invio"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:cloud-check-outline"

    def __init__(self, uploader) -> None:
        super().__init__(uploader, "ultimo_invio")

    @property
    def native_value(self) -> datetime | None:
        return self.uploader.last_upload


class PVOutputResultSensor(PVOutputEntity, SensorEntity):
    """Esito dell'ultimo tentativo, con dettagli negli attributi."""

    _attr_translation_key = "esito"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = RESULT_OPTIONS
    _attr_icon = "mdi:cloud-upload-outline"

    def __init__(self, uploader) -> None:
        super().__init__(uploader, "esito")

    @property
    def native_value(self) -> str:
        return self.uploader.result

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        u = self.uploader
        return {
            "messaggio": u.message,
            "ultimo_tentativo": u.last_attempt.isoformat() if u.last_attempt else None,
            "valori_inviati": u.sent,
            "valori_saltati": u.skipped,
            "intervallo_minuti": u.interval,
        }


class PVOutputFailuresSensor(PVOutputEntity, SensorEntity):
    """Numero di invii consecutivi non andati a buon fine."""

    _attr_translation_key = "invii_falliti"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:cloud-alert-outline"

    def __init__(self, uploader) -> None:
        super().__init__(uploader, "invii_falliti")

    @property
    def native_value(self) -> int:
        return self.uploader.consecutive_failures

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        u = self.uploader
        return {
            "soglia": u.fail_threshold,
            "primo_fallimento": u.failure_since.isoformat() if u.failure_since else None,
        }
