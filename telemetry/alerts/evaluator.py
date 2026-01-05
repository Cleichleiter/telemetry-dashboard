from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

from telemetry.models import AlertRule, MetricSample, AlertEvent
from telemetry.alerts.rules import get_op


@dataclass
class _RuleState:
    first_match_ts: Optional[float] = None
    firing: bool = False


class AlertEvaluator:
    def __init__(self, rules: List[AlertRule]) -> None:
        self.rules = rules
        # Keyed by (rule_id, where_key)
        self._state: Dict[Tuple[str, str], _RuleState] = {}

    def evaluate(self, ts_utc: str, host: str, samples: List[MetricSample], ts_epoch: float) -> List[AlertEvent]:
        # Index samples by metric + a deterministic tag signature
        by_metric: Dict[str, List[MetricSample]] = {}
        for s in samples:
            by_metric.setdefault(s.metric, []).append(s)

        events: List[AlertEvent] = []

        for rule in self.rules:
            op_fn = get_op(rule.op)
            candidates = by_metric.get(rule.metric, [])

            for s in candidates:
                if not self._tags_match(rule.where, s.tags):
                    continue

                where_key = self._where_key(rule.where, s.tags)
                key = (rule.id, where_key)
                st = self._state.get(key)
                if st is None:
                    st = _RuleState()
                    self._state[key] = st

                is_match = op_fn(float(s.value), float(rule.value))

                if is_match:
                    if st.first_match_ts is None:
                        st.first_match_ts = ts_epoch

                    # Check duration
                    duration_ok = True
                    if rule.for_seconds and rule.for_seconds > 0:
                        duration_ok = (ts_epoch - st.first_match_ts) >= float(rule.for_seconds)

                    if duration_ok and not st.firing:
                        st.firing = True
                        events.append(
                            AlertEvent(
                                ts_utc=ts_utc,
                                host=host,
                                rule_id=rule.id,
                                metric=rule.metric,
                                op=rule.op,
                                threshold=float(rule.value),
                                observed_value=float(s.value),
                                severity=rule.severity,
                                state="firing",
                                tags=dict(s.tags),
                            )
                        )
                else:
                    st.first_match_ts = None
                    if st.firing:
                        st.firing = False
                        events.append(
                            AlertEvent(
                                ts_utc=ts_utc,
                                host=host,
                                rule_id=rule.id,
                                metric=rule.metric,
                                op=rule.op,
                                threshold=float(rule.value),
                                observed_value=float(s.value),
                                severity=rule.severity,
                                state="resolved",
                                tags=dict(s.tags),
                            )
                        )

        return events

    @staticmethod
    def _tags_match(where: Dict[str, str], tags: Dict[str, str]) -> bool:
        if not where:
            return True
        for k, v in where.items():
            if tags.get(k) != v:
                return False
        return True

    @staticmethod
    def _where_key(where: Dict[str, str], tags: Dict[str, str]) -> str:
        if not where:
            return ""
        parts = []
        for k in sorted(where.keys()):
            parts.append(f"{k}={tags.get(k, '')}")
        return "|".join(parts)
