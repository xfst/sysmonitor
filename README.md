# SysMonitor / opencode created

Kleines Python-CLI-Tool, das ein Live-Terminal-Dashboard für Systemmetriken anzeigt.

## Features

- CPU- und RAM-Auslastung als farbige Fortschrittsbalken
- Top-5-Prozesse nach RAM-Verbrauch (sortiert)
- Sauberes Beenden mit `Strg+C`

## Voraussetzungen

- Python 3.9+
- Linux/macOS/Windows Terminal

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Start

```bash
python monitor.py
```

Optionales Aktualisierungsintervall (Sekunden):

```bash
python monitor.py --interval 0.5
```

## Beenden

- `Strg+C` beendet das Dashboard sauber.
