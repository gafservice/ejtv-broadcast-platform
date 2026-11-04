"""Resolve freshness-aware dynamic media availability evidence.

This module evaluates observation freshness only.

It does not:
- inspect streams;
- compare expected codecs;
- certify audiovisual quality;
- write databases;
- generate alarms;
- modify Signal Health.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from app.domain.streaming.health import HealthStatus


@dataclass(frozen=True)
class DynamicMediaEvidenceResult:
    """Availability evidence with an explicit scope."""

    status: HealthStatus
    evidence_scope: str = "TRACK_AVAILABILITY"

    def __post_init__(self) -> None:
        if not isinstance(self.status, HealthStatus):
            raise TypeError("status must be HealthStatus")

        if self.evidence_scope != "TRACK_AVAILABILITY":
            raise ValueError("unsupported evidence scope")


class DynamicMediaEvidenceResolver:
    """Resolve availability without static-profile comparisons."""

    def __init__(
        self,
        *,
        max_age_seconds: float,
    ) -> None:
        if isinstance(max_age_seconds, bool):
            raise TypeError(
                "max_age_seconds must be a positive number"
            )

        if not isinstance(max_age_seconds, (int, float)):
            raise TypeError(
                "max_age_seconds must be a positive number"
            )

        if (
            not isfinite(max_age_seconds)
            or max_age_seconds <= 0
        ):
            raise ValueError(
                "max_age_seconds must be finite and positive"
            )

        self._max_age_seconds = float(max_age_seconds)

    def resolve(
        self,
        *,
        state: object | None,
        now: datetime,
    ) -> DynamicMediaEvidenceResult:
        """Return current availability or UNKNOWN when invalid."""

        if not isinstance(now, datetime):
            raise TypeError("now must be datetime")

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError(
                "now must be timezone-aware"
            )

        unknown = DynamicMediaEvidenceResult(
            status=HealthStatus.UNKNOWN,
        )

        if state is None:
            return unknown

        observed_at = getattr(
            state,
            "observed_at",
            None,
        )

        if not isinstance(observed_at, datetime):
            return unknown

        if (
            observed_at.tzinfo is None
            or observed_at.utcoffset() is None
        ):
            return unknown

        age_seconds = (
            now - observed_at
        ).total_seconds()

        if age_seconds < 0:
            return unknown

        if age_seconds > self._max_age_seconds:
            return unknown

        availability_health = getattr(
            state,
            "availability_health",
            None,
        )

        status = getattr(
            availability_health,
            "status",
            None,
        )

        if not isinstance(status, HealthStatus):
            return unknown

        return DynamicMediaEvidenceResult(
            status=status,
        )
