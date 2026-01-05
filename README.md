# Telemetry Dashboard

A modular Python-based system telemetry collector with alert thresholds, exportable reports, and an optional UI dashboard.

## Features
- Collects CPU, memory, disk, and network metrics using pluggable collectors
- Stores metrics in SQLite for historical trending
- Evaluates alert rules from YAML (threshold + optional duration)
- Exports reports to JSON/CSV
- Runs headless (CLI) or with a local UI (Streamlit)

## Quickstart (Windows)
1. Create and activate a venv:
   - py -m venv venv
   - .\venv\Scripts\Activate.ps1

2. Install dependencies:
   - python -m pip install -U pip
   - python -m pip install -e .

3. Run one collection:
   - python -m telemetry collect --config config\config.yaml

4. Run continuously (headless):
   - python -m telemetry run --config config\config.yaml --interval 5

5. Generate a report:
   - python -m telemetry report --config config\config.yaml --range 24h --out reports

6. Launch UI:
   - python -m telemetry ui --config config\config.yaml

## Configuration
- config/config.yaml: storage settings, collection settings
- config/alerts.yaml: alert rules (thresholds + optional duration)

## Notes
- SQLite DB path defaults to: data/telemetry.db
- This repo is structured to be easy to extend with additional collectors and exporters.
