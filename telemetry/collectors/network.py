from __future__ import annotations

from typing import Dict, List, Tuple

import psutil

from telemetry.collectors.base import Collector
from telemetry.models import MetricSample


class NetworkCollector(Collector):
    def __init__(self) -> None:
        self._last: Dict[str, Tuple[int, int, int, int, float]] = {}

    def collect(self, ts_utc: str, host: str, base_tags: Dict[str, str]) -> List[MetricSample]:
        out: List[MetricSample] = []

        now = psutil.time.time() if hasattr(psutil, "time") else __import__("time").time()
        pernic = psutil.net_io_counters(pernic=True)

        for nic, counters in pernic.items():
            sent = int(getattr(counters, "bytes_sent", 0))
            recv = int(getattr(counters, "bytes_recv", 0))
            errin = int(getattr(counters, "errin", 0))
            errout = int(getattr(counters, "errout", 0))

            last = self._last.get(nic)
            self._last[nic] = (sent, recv, errin, errout, now)

            tags = dict(base_tags)
            tags["nic"] = nic

            if last is None:
                # First sample: rates are unknown; emit absolute counters as baseline.
                out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.bytes_sent", value=float(sent), tags=tags))
                out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.bytes_recv", value=float(recv), tags=tags))
                out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.errin", value=float(errin), tags=tags))
                out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.errout", value=float(errout), tags=tags))
                continue

            last_sent, last_recv, last_errin, last_errout, last_t = last
            dt = max(1e-6, now - last_t)

            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.bytes_sent_per_s", value=float((sent - last_sent) / dt), tags=tags))
            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.bytes_recv_per_s", value=float((recv - last_recv) / dt), tags=tags))
            out.append(MetricSample(ts_utc=ts_utc, host=host, metric="net.errors_per_s", value=float(((errin - last_errin) + (errout - last_errout)) / dt), tags=tags))

        return out
