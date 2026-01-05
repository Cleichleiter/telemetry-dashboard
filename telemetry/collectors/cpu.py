from __future__ import annotations

from typing import Dict, List

import psutil

from telemetry.collectors.base import Collector
from telemetry.models import MetricSample


class CPUCollector(Collector):
    def collect(self, ts_utc: str, host: str, base_tags: Dict[str, str]) -> List[MetricSample]:
        # interval=None uses last computed value; first call may be 0.0 on some systems.
        cpu_percent = float(psutil.cpu_percent(interval=None))
        return [
            MetricSample(ts_utc=ts_utc, host=host, metric="cpu.percent", value=cpu_percent, tags=dict(base_tags))
        ]
