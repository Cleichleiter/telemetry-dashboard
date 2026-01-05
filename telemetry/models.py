from __future__ import annotations

from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


class StorageConfig(BaseModel):
    type: str = "sqlite"
    sqlite_path: str = "data/telemetry.db"


class CollectionConfig(BaseModel):
    hostname: str = "auto"
    tags: Dict[str, str] = Field(default_factory=dict)
    collectors: List[str] = Field(default_factory=lambda: ["cpu", "memory", "disk", "network"])


class AppConfig(BaseModel):
    name: str = "telemetry-dashboard"


class Config(BaseModel):
    app: AppConfig = AppConfig()
    storage: StorageConfig = StorageConfig()
    collection: CollectionConfig = CollectionConfig()


class MetricSample(BaseModel):
    ts_utc: str
    host: str
    metric: str
    value: float
    tags: Dict[str, str] = Field(default_factory=dict)


class AlertRule(BaseModel):
    id: str
    metric: str
    op: str
    value: float
    for_seconds: int = 0
    severity: str = "medium"
    where: Dict[str, str] = Field(default_factory=dict)


class AlertsConfig(BaseModel):
    rules: List[AlertRule] = Field(default_factory=list)


class AlertEvent(BaseModel):
    ts_utc: str
    host: str
    rule_id: str
    metric: str
    op: str
    threshold: float
    observed_value: float
    severity: str
    state: str  # "firing" or "resolved"
    tags: Dict[str, str] = Field(default_factory=dict)
