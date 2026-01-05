from __future__ import annotations

from typing import Dict, List

import psutil

from telemetry.collectors.base import Collector
from telemetry.models import MetricSample


class DiskCollector(Collector):
    def collect(self, ts_utc: str, host: str, base_tags: Dict[str, str]) -> List[MetricSample]:
        out: List[MetricSample] = []
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except Exception:
                continue

            tags = dict(base_tags)
            tags["mount"] = part.mountpoint

            used_percent = float(usage.percent)
            free_percent = float(max(0.0, 100.0 - used_percent))
            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="disk.used_percent", value=used_percent, tags=tags))
            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="disk.free_percent", value=free_percent, tags=tags))
            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="disk.free_bytes", value=float(usage.free), tags=tags))

        return out
