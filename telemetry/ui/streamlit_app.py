from __future__ import annotations

import json
from typing import Dict, Any

import pandas as pd
import streamlit as st

from telemetry.store.sqlite_store import SqliteStore


def run_ui(db_path: str, host: str) -> None:
    st.set_page_config(page_title="Telemetry Dashboard", layout="wide")
    st.title("System Telemetry & Health Dashboard")

    store = SqliteStore(db_path)

    st.sidebar.header("Settings")
    host_in = st.sidebar.text_input("Host", value=host)
    limit = st.sidebar.slider("Latest samples", min_value=50, max_value=2000, value=400, step=50)

    latest = store.read_latest_samples(host_in, limit=limit)

    if not latest:
        st.info("No data found yet. Run headless collection first: python -m telemetry run --interval 5")
        return

    df = pd.DataFrame(latest, columns=["ts_utc", "metric", "value", "tags_json"])
    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    df = df.sort_values("ts_utc")

    st.subheader("Latest snapshot (most recent values per metric/tag)")
    # Reduce to most recent per (metric, tags_json)
    snapshot = df.sort_values("ts_utc").groupby(["metric", "tags_json"], as_index=False).tail(1)
    st.dataframe(snapshot[["ts_utc", "metric", "value", "tags_json"]], use_container_width=True)

    st.subheader("Metric trends")
    metrics = sorted(df["metric"].unique().tolist())
    sel_metric = st.selectbox("Metric", options=metrics, index=metrics.index("cpu.percent") if "cpu.percent" in metrics else 0)

    mdf = df[df["metric"] == sel_metric].copy()
    st.line_chart(mdf.set_index("ts_utc")["value"])

    st.subheader("Alerts (last 24h)")
    # This UI reads alert history by time filtering outside DB for simplicity.
    # Future enhancement: query by time directly with a "since" parameter.
    from datetime import datetime, timezone, timedelta

    since = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds").replace("+00:00", "Z")
    alerts = store.read_alerts_range(host_in, since_ts_utc=since)
    if alerts:
        adf = pd.DataFrame(
            alerts,
            columns=["ts_utc", "rule_id", "metric", "op", "threshold", "observed_value", "severity", "state", "tags_json"],
        )
        adf["ts_utc"] = pd.to_datetime(adf["ts_utc"], utc=True)
        st.dataframe(adf.sort_values("ts_utc", ascending=False), use_container_width=True)
    else:
        st.write("No alerts in the last 24 hours.")


if __name__ == "__main__":
    # For direct execution (not required for python -m telemetry ui)
    run_ui(db_path="data/telemetry.db", host="localhost")
