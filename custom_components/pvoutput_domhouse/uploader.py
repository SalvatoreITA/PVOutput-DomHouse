"""Logica di invio dati a PVOutput.org."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
import logging
import math
from typing import TYPE_CHECKING, Any

import aiohttp

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    CONF_API_KEY,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import (
    ElectricPotentialConverter,
    EnergyConverter,
    PowerConverter,
    TemperatureConverter,
)

from .const import (
    API_ADD_STATUS,
    CONF_CUMULATIVE,
    CONF_FAIL_THRESHOLD,
    CONF_INTERVAL,
    CONF_SYSTEM_ID,
    DEFAULT_FAIL_THRESHOLD,
    DEFAULT_INTERVAL,
    MAIN_VALUES,
    RESULT_ERROR,
    RESULT_NO_DATA,
    RESULT_OK,
    RESULT_WAITING,
    SUN_LOW_ELEVATION,
    VALUES,
    conf_entity,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

_TARGET = {
    "energy": (EnergyConverter, UnitOfEnergy.WATT_HOUR, 0),
    "power": (PowerConverter, UnitOfPower.WATT, 0),
    "temperature": (TemperatureConverter, UnitOfTemperature.CELSIUS, 1),
    "voltage": (ElectricPotentialConverter, UnitOfElectricPotential.VOLT, 1),
}


class PVOutputUploader:
    """Raccoglie i valori dei sensori e li invia a PVOutput."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.api_key: str = entry.data[CONF_API_KEY]
        self.system_id: str = entry.data[CONF_SYSTEM_ID]
        opts = entry.options
        self.interval = int(opts.get(CONF_INTERVAL, DEFAULT_INTERVAL))
        self.cumulative: bool = opts.get(CONF_CUMULATIVE, False)
        self.fail_threshold = int(opts.get(CONF_FAIL_THRESHOLD, DEFAULT_FAIL_THRESHOLD))
        # Solo i valori con un sensore configurato
        self.entities: dict[str, str] = {
            k: opts[conf_entity(k)] for k in VALUES if opts.get(conf_entity(k))
        }

        # Stato modificabile da switch
        self.auto_enabled = True
        self.value_enabled: dict[str, bool] = {k: True for k in self.entities}

        # Esito ultimo invio
        self.last_upload: datetime | None = None
        self.last_attempt: datetime | None = None
        self.result: str = RESULT_WAITING
        self.message: str | None = None
        self.sent: dict[str, Any] = {}
        self.skipped: dict[str, str] = {}
        self.consecutive_failures = 0
        self.failure_since: datetime | None = None

        self._session = async_get_clientsession(hass)
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsub: CALLBACK_TYPE | None = None
        self._lock = asyncio.Lock()

    # ---------------------------------------------------------------- listeners
    @callback
    def async_add_listener(self, update: CALLBACK_TYPE) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def _remove() -> None:
            self._listeners.remove(update)

        return _remove

    @callback
    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    # ---------------------------------------------------------------- schedule
    @callback
    def async_start(self) -> None:
        """Invio allineato all'orologio (es. :00 :05 :10 …)."""
        self._unsub = async_track_time_change(
            self.hass,
            self._scheduled,
            minute=list(range(0, 60, self.interval)),
            second=0,
        )

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    async def _scheduled(self, _now: datetime) -> None:
        if self.auto_enabled:
            await self.async_upload()

    # ---------------------------------------------------------------- lettura
    def _read(self, key: str, entity_id: str) -> tuple[float | int | None, str | None]:
        """Ritorna (valore, motivo_scarto)."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return None, "entità non trovata"
        if state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return None, state.state or "vuoto"
        try:
            value = float(state.state)
        except ValueError:
            return None, f"non numerico ({state.state})"
        if not math.isfinite(value):
            return None, "non valido"

        converter, target, decimals = _TARGET[VALUES[key]]
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit and unit != target:
            if unit not in converter.VALID_UNITS:
                return None, f"unità {unit} non supportata"
            value = converter.convert(value, unit, target)

        if decimals == 0:
            return int(round(value)), None
        return round(value, decimals), None

    def build_payload(self) -> tuple[dict[str, Any], dict[str, str]]:
        values: dict[str, Any] = {}
        skipped: dict[str, str] = {}
        for key, entity_id in self.entities.items():
            if not self.value_enabled.get(key, True):
                continue
            value, reason = self._read(key, entity_id)
            if reason is not None:
                skipped[key] = f"{entity_id}: {reason}"
            else:
                values[key] = value
        return values, skipped

    # ---------------------------------------------------------------- invio
    async def async_upload(self) -> None:
        if self._lock.locked():
            return
        async with self._lock:
            await self._do_upload()
            if self.result == RESULT_OK:
                self.consecutive_failures = 0
                self.failure_since = None
            elif self.result == RESULT_NO_DATA and self._sun_low():
                # Inverter spento di notte: non è un invio fallito
                pass
            else:
                if self.consecutive_failures == 0:
                    self.failure_since = self.last_attempt
                self.consecutive_failures += 1
        self._notify()

    def _sun_low(self) -> bool:
        """True se il sole è basso o tramontato (inverter normalmente spento)."""
        sun = self.hass.states.get("sun.sun")
        if sun is None:
            return False
        try:
            return float(sun.attributes["elevation"]) < SUN_LOW_ELEVATION
        except (KeyError, TypeError, ValueError):
            return sun.state == "below_horizon"

    @property
    def problem(self) -> bool:
        """True se gli invii falliti consecutivi raggiungono la soglia."""
        return self.consecutive_failures >= self.fail_threshold

    async def _do_upload(self) -> None:
        now = dt_util.now()
        self.last_attempt = now
        values, skipped = self.build_payload()
        self.sent = values
        self.skipped = skipped

        for key, reason in skipped.items():
            _LOGGER.debug("PVOutput: %s saltato (%s)", key, reason)

        if not any(k in values for k in MAIN_VALUES):
            self.result = RESULT_NO_DATA
            self.message = "Nessun valore valido tra V1, V2, V3, V4: invio saltato"
            return

        data: dict[str, str] = {
            "d": now.strftime("%Y%m%d"),
            "t": now.strftime("%H:%M"),
            **{k: str(v) for k, v in values.items()},
        }
        if self.cumulative and ("v1" in values or "v3" in values):
            data["c1"] = "1"

        headers = {
            "X-Pvoutput-Apikey": self.api_key,
            "X-Pvoutput-SystemId": self.system_id,
        }
        try:
            async with asyncio.timeout(20):
                resp = await self._session.post(API_ADD_STATUS, data=data, headers=headers)
                text = (await resp.text()).strip()
        except (aiohttp.ClientError, TimeoutError) as err:
            self.result = RESULT_ERROR
            self.message = f"Connessione fallita: {err or type(err).__name__}"
            _LOGGER.warning("PVOutput: %s", self.message)
            return

        self.message = text or f"HTTP {resp.status}"
        if resp.status == 200:
            self.result = RESULT_OK
            self.last_upload = now
        else:
            self.result = RESULT_ERROR
            _LOGGER.warning("PVOutput: invio rifiutato (%s) %s", resp.status, text)
