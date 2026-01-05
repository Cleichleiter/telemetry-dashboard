from __future__ import annotations

from typing import Dict, List

import psutil

from telemetry.collectors.base import Collector
from telemetry.models import MetricSample


class MemoryCollector(Collector):
    def collect(self, ts_utc: str, host: str, base_tags: Dict[str, str]) -> List[MetricSample]:
        vm = psutil.virtual_memory()
        sm = psutil.swap_memory()

        out: List[MetricSample] = []
        out.append(MetricSample(ts_utc=ts_utc, host=host, metric="mem.used_percent", value=float(vm.percent), tags=dict(base_tags)))
        out.append(MetricSample(ts_utc=ts_utc, host=host, metric="mem.available_bytes", value=float(vm.available), tags=dict(base_tags)))
        out.append(MetricSample(ts_utc=ts_utc, host=host, metric="swap.used_percent", value=float(sm.percent), tags=dict(base_tags)))
        return out
