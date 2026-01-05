from __future__ import annotations

import json
import os
from typing import Dict, List, Tuple

import pandas as pd


def export_samples_to_csv(rows: List[Tuple[str, str, float, str]], out_path: str) -> None:
    # rows: ts_utc, metric, value, tags_json
    df = pd.DataFrame(rows, columns=["ts_utc", "metric", "value", "tags_json"])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)


def export_samples_to_json(rows: List[Tuple[str, str, float, str]], out_path: str) -> None:
    payload = [
        {"ts_utc": r[0], "metric": r[1], "value": float(r[2]), "tags_json": r[3]}
        for r in rows
    ]
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def export_alerts_to_csv(rows: List[Tuple[str, str, str, str, float, float, str, str, str]], out_path: str) -> None:
    # ts_utc, rule_id, metric, op, threshold, observed_value, severity, state, tags_json
    df = pd.DataFrame(
        rows,
        columns=["ts_utc", "rule_id", "metric", "op", "threshold", "observed_value", "severity", "state", "tags_json"],
    )
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)


def export_alerts_to_json(rows: List[Tuple[str, str, str, str, float, float, str, str, str]], out_path: str) -> None:
    payload = [
        {
            "ts_utc": r[0],
            "rule_id": r[1],
            "metric": r[2],
            "op": r[3],
            "threshold": float(r[4]),
            "observed_value": float(r[5]),
            "severity": r[6],
            "state": r[7],
            "tags_json": r[8],
        }
        for r in rows
    ]
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
