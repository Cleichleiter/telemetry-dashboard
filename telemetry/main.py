from __future__ import annotations

import argparse
import os
import socket
import sys
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Tuple

import yaml

from telemetry.models import Config, AlertsConfig, MetricSample
from telemetry.store.sqlite_store import SqliteStore
from telemetry.collectors.cpu import CPUCollector
from telemetry.collectors.memory import MemoryCollector
from telemetry.collectors.disk import DiskCollector
from telemetry.collectors.network import NetworkCollector
from telemetry.alerts.evaluator import AlertEvaluator
from telemetry.reports.exporter import (
    export_samples_to_csv,
    export_samples_to_json,
    export_alerts_to_csv,
    export_alerts_to_json,
)
from telemetry.scheduler import run_loop
from telemetry.ui.streamlit_app import run_ui


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _utc_now_epoch() -> float:
    return time.time()


def _load_config(path: str) -> Config:
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return Config.model_validate(raw)


def _load_alerts(path: str) -> AlertsConfig:
    if not os.path.exists(path):
        return AlertsConfig(rules=[])
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return AlertsConfig.model_validate(raw)


def _resolve_host(cfg_host: str) -> str:
    if cfg_host.strip().lower() == "auto":
        return socket.gethostname()
    return cfg_host.strip()


def _build_collectors(names: List[str]):
    mapping = {
        "cpu": CPUCollector,
        "memory": MemoryCollector,
        "disk": DiskCollector,
        "network": NetworkCollector,
    }

    out = []
    for n in names:
        key = n.strip().lower()
        if key not in mapping:
            raise ValueError(f"Unknown collector: {n}. Supported: {', '.join(sorted(mapping.keys()))}")
        out.append(mapping[key]())
    return out


def _collect_once(cfg: Config, evaluator: AlertEvaluator, store: SqliteStore) -> None:
    host = _resolve_host(cfg.collection.hostname)
    base_tags = dict(cfg.collection.tags)

    ts_utc = _utc_now_iso()
    ts_epoch = _utc_now_epoch()

    collectors = _build_collectors(cfg.collection.collectors)

    samples: List[MetricSample] = []
    for c in collectors:
        samples.extend(c.collect(ts_utc=ts_utc, host=host, base_tags=base_tags))

    store.write_samples(samples)

    events = evaluator.evaluate(ts_utc=ts_utc, host=host, samples=samples, ts_epoch=ts_epoch)
    if events:
        store.write_alerts(events)


def _parse_range_to_since(range_str: str) -> str:
    # Supported: Nh, Nd, Nm (hours, days, minutes)  e.g. 24h, 7d, 90m
    s = range_str.strip().lower()
    if len(s) < 2:
        raise ValueError("Invalid range. Examples: 24h, 7d, 90m")

    unit = s[-1]
    value = int(s[:-1])

    now = datetime.now(timezone.utc)
    if unit == "m":
        since = now - timedelta(minutes=value)
    elif unit == "h":
        since = now - timedelta(hours=value)
    elif unit == "d":
        since = now - timedelta(days=value)
    else:
        raise ValueError("Invalid range unit. Use m, h, or d (e.g., 24h).")

    return since.isoformat(timespec="seconds").replace("+00:00", "Z")


def cmd_collect(args: argparse.Namespace) -> None:
    cfg = _load_config(args.config)
    alerts = _load_alerts(args.alerts)
    store = SqliteStore(cfg.storage.sqlite_path)
    evaluator = AlertEvaluator(alerts.rules)

    _collect_once(cfg, evaluator, store)
    print("Collected one sample batch.")


def cmd_run(args: argparse.Namespace) -> None:
    cfg = _load_config(args.config)
    alerts = _load_alerts(args.alerts)
    store = SqliteStore(cfg.storage.sqlite_path)
    evaluator = AlertEvaluator(alerts.rules)

    def tick():
        _collect_once(cfg, evaluator, store)

    print(f"Running headless collection every {args.interval} seconds. DB: {cfg.storage.sqlite_path}")
    run_loop(interval_seconds=float(args.interval), tick=tick)


def cmd_report(args: argparse.Namespace) -> None:
    cfg = _load_config(args.config)
    store = SqliteStore(cfg.storage.sqlite_path)

    host = _resolve_host(cfg.collection.hostname)
    since_ts = _parse_range_to_since(args.range)

    samples = store.read_samples_range(host=host, since_ts_utc=since_ts)
    alerts = store.read_alerts_range(host=host, since_ts_utc=since_ts)

    os.makedirs(args.out, exist_ok=True)

    export_samples_to_csv(samples, os.path.join(args.out, "samples.csv"))
    export_samples_to_json(samples, os.path.join(args.out, "samples.json"))
    export_alerts_to_csv(alerts, os.path.join(args.out, "alerts.csv"))
    export_alerts_to_json(alerts, os.path.join(args.out, "alerts.json"))

    print(f"Report exported to: {args.out}")
    print(f"Samples: {len(samples)}  Alerts: {len(alerts)}  Since: {since_ts}  Host: {host}")


def cmd_ui(args: argparse.Namespace) -> None:
    cfg = _load_config(args.config)
    host = _resolve_host(cfg.collection.hostname)
    run_ui(db_path=cfg.storage.sqlite_path, host=host)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="telemetry", description="System Telemetry & Health Dashboard")
    p.add_argument("--config", default="config/config.yaml", help="Path to config YAML")
    p.add_argument("--alerts", default="config/alerts.yaml", help="Path to alerts YAML")

    sub = p.add_subparsers(dest="cmd", required=True)

    p_collect = sub.add_parser("collect", help="Collect one batch of metrics")
    p_collect.set_defaults(func=cmd_collect)

    p_run = sub.add_parser("run", help="Run headless collection loop")
    p_run.add_argument("--interval", type=float, default=5.0, help="Seconds between collections")
    p_run.set_defaults(func=cmd_run)

    p_report = sub.add_parser("report", help="Export report for a time range")
    p_report.add_argument("--range", default="24h", help="Time range: e.g. 24h, 7d, 90m")
    p_report.add_argument("--out", default="reports", help="Output directory")
    p_report.set_defaults(func=cmd_report)

    p_ui = sub.add_parser("ui", help="Launch UI (Streamlit) via python -m telemetry ui")
    p_ui.set_defaults(func=cmd_ui)

    return p


def main(argv: List[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
