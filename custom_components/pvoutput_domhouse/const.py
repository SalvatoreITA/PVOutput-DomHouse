"""Costanti per PVOutput DomHouse."""

from __future__ import annotations

DOMAIN = "pvoutput_domhouse"

API_ADD_STATUS = "https://pvoutput.org/service/r2/addstatus.jsp"
API_GET_SYSTEM = "https://pvoutput.org/service/r2/getsystem.jsp"

CONF_SYSTEM_ID = "system_id"
CONF_INTERVAL = "interval"
CONF_CUMULATIVE = "cumulative"
CONF_FAIL_THRESHOLD = "fail_threshold"

DEFAULT_INTERVAL = "5"
INTERVALS = ["5", "10", "15"]
DEFAULT_FAIL_THRESHOLD = 3

# Sotto questa elevazione del sole (gradi) la mancanza di dati è normale
SUN_LOW_ELEVATION = 10

# Valori PVOutput -> tipo di grandezza (per conversione unità)
VALUES: dict[str, str] = {
    "v1": "energy",       # Energia prodotta (Wh)
    "v2": "power",        # Potenza prodotta (W)
    "v3": "energy",       # Energia consumata (Wh)
    "v4": "power",        # Potenza consumata (W)
    "v5": "temperature",  # Temperatura (°C)
    "v6": "voltage",      # Tensione (V)
}

# Almeno uno di questi è obbligatorio per PVOutput
MAIN_VALUES = ("v1", "v2", "v3", "v4")

# Sezioni del form di configurazione
SECTIONS: dict[str, list[str]] = {
    "produzione": ["v1", "v2"],
    "consumo": ["v3", "v4"],
    "extra": ["v5", "v6"],
}
SECTION_SETTINGS = "impostazioni"

# Stati del sensore esito
RESULT_WAITING = "in_attesa"
RESULT_OK = "ok"
RESULT_ERROR = "errore"
RESULT_NO_DATA = "nessun_dato"
RESULT_OPTIONS = [RESULT_WAITING, RESULT_OK, RESULT_ERROR, RESULT_NO_DATA]


def conf_entity(key: str) -> str:
    """Chiave opzione per il sensore di un valore."""
    return f"{key}_entity"
