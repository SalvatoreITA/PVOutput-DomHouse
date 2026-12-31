# ☀️ PVOutput DomHouse

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v1.1.1-blue.svg)](https://github.com/SalvatoreITA/PVOutput-DomHouse/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che invia i dati del tuo impianto fotovoltaico a **[PVOutput.org](https://pvoutput.org)**.

Scegli i sensori, l'intervallo e basta. Se un sensore non ha un valore viene saltato e gli altri partono lo stesso.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Entità](#entita) · [Come funziona](#funziona) · [Notifiche](#notifiche) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Decidi tu cosa inviare**: energia e potenza prodotte, energia e potenza consumate, temperatura e tensione.
- **Un sensore senza valore non blocca l'invio**: viene saltato, senza mandare uno `0` al suo posto.
- **Unità convertite da sole**: kWh in Wh, kW in W, °F in °C, mV in V.
- **Contatori totali**: funziona anche con i sensori che non si azzerano ogni giorno.
- **Avviso di problema** dopo un numero di invii falliti che scegli tu.
- **Credenziali controllate subito** durante la configurazione.
- **Tutto da interfaccia**: niente `rest_command` e niente YAML.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2024.12** o successivo.
- Un account su [PVOutput.org](https://pvoutput.org) con il tuo impianto già inserito.
- **Chiave API** e **ID Sistema**, che trovi nelle [impostazioni di PVOutput](https://pvoutput.org/account.jsp). L'accesso API deve essere attivo e la chiave **non** deve essere di sola lettura.
- Almeno un sensore tra energia prodotta, potenza prodotta, energia consumata e potenza consumata.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/PVOutput-DomHouse`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **PVOutput DomHouse**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/pvoutput_domhouse/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **PVOutput DomHouse**. Inserisci API Key e System ID, poi scegli cosa inviare:

| Campo | Descrizione |
| ----- | ----- |
| **V1 · Energia prodotta** | Wh o kWh, giornaliera. |
| **V2 · Potenza prodotta** | W o kW. |
| **V3 · Energia consumata** | Wh o kWh, giornaliera. |
| **V4 · Potenza consumata** | W o kW. |
| **V5 · Temperatura** | Facoltativa. |
| **V6 · Tensione** | Facoltativa. |
| **Intervallo invio** | 5, 10 o 15 minuti. Deve corrispondere a quello impostato su PVOutput. |
| **Sensori energia totali** | Attivalo se V1 e V3 non si azzerano ogni giorno. Vale per tutti e due. |
| **Soglia invii falliti** | Dopo quanti invii falliti di fila si accende *Problema invio* (di base 3). |

Serve almeno un sensore tra V1, V2, V3 e V4. Lascia vuoto quello che non vuoi inviare. Per cambiare qualcosa in un secondo momento usa **Configura**.

<a id="entita"></a>

## 📊 Entità create

Esempio con un impianto che su PVOutput si chiama `Casa`:

| Entità | Cosa fa |
| ----- | ----- |
| `switch.pvoutput_casa_invio_automatico` | Attiva o sospende l'invio programmato. |
| `switch.pvoutput_casa_invia_v1_…` … `_invia_v6_…` | Uno per ogni sensore scelto: include o esclude quel valore. |
| `button.pvoutput_casa_invia_ora` | Invia subito i dati. |
| `sensor.pvoutput_casa_ultimo_invio` | Data e ora dell'ultimo invio riuscito. |
| `sensor.pvoutput_casa_esito_invio` | In attesa, OK, Errore o Nessun dato valido. Negli attributi trovi i valori inviati, quelli saltati con il motivo e la risposta di PVOutput. |
| `sensor.pvoutput_casa_invii_falliti_consecutivi` | Quanti invii di fila sono falliti. |
| `binary_sensor.pvoutput_casa_problema_invio` | Si accende quando si raggiunge la soglia e si spegne al primo invio riuscito. |

<a id="funziona"></a>

## 🔄 Come funziona

1. L'invio parte in orario, ad esempio alle 10:00, 10:05 e 10:10.
2. Vengono letti i sensori: quelli non disponibili o non numerici vengono saltati.
3. Se resta almeno un valore tra V1 e V4 i dati partono, altrimenti l'invio viene saltato.

> ℹ️ Molti inverter di notte si spengono e i loro sensori non sono disponibili. Quando il sole è basso o tramontato (sotto i 10°) la mancanza di dati non conta come invio fallito. Serve l'integrazione **Sole**, di solito già attiva.

<a id="notifiche"></a>

## 🔔 Notifiche

Non serve nessun blueprint: basta un'automazione sul sensore *Problema invio*. In [`examples/automazione_notifica_pvoutput.yaml`](examples/automazione_notifica_pvoutput.yaml) ne trovi una pronta, che ti avvisa quando gli invii falliscono e quando tornano a funzionare.

Sostituisci il nome del sensore e il servizio `notify` con i tuoi.

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi il package **pvoutput_1_0** di DomHouse.it, rimuovi il file da `packages/` e riavvia, altrimenti i dati vengono inviati due volte. Poi installa l'integrazione e scegli gli stessi sensori.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **API Key o System ID non validi**: controlla di averli copiati bene, che l'accesso API sia attivo e che la chiave non sia di sola lettura.
- **Un valore non arriva**: apri *Esito invio* e guarda l'attributo `valori_saltati`, dove trovi il motivo.
- **La produzione del giorno è sbagliata**: se il sensore non si azzera a mezzanotte, attiva *Sensori energia totali*.
- **L'esito è Errore**: la risposta di PVOutput è nell'attributo `messaggio`.
- **Dopo un riavvio il conteggio è a zero**: è normale, gli invii falliti si contano dall'avvio di Home Assistant.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
