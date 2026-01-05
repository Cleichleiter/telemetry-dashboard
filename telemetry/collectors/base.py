from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List

from telemetry.models import MetricSample


class Collector(ABC):
    @abstractmethod
    def collect(self, ts_utc: str, host: str, base_tags: Dict[str, str]) -> List[MetricSample]:
        raise NotImplementedError
