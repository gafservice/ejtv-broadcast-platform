"""Freshness policy for persisted audiovisual observations.

ENG-013C — Media Observation Freshness

This policy evaluates the age of an observation independently
of Media Health stabilization and transport health.

A fresh observation is recent evidence, not proof that the
underlying stream is currently healthy or available.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Literal


MediaObservationFreshnessStatus = Literal[
    "fresh",
    "stale",
    "future",
]


@dataclass(frozen=True, slots=True)
class MediaObservationFreshness:
    """Result of evaluating an observation timestamp."""

    status: MediaObservationFreshnessStatus
    age_seconds: float
    max_age_seconds: float


@dataclass(frozen=True, slots=True)
class MediaObservationFreshnessPolicy:
    """Evaluate observation age against a configured threshold."""

    max_age_seconds: float

    def __post_init__(self) -> None:
        value = self.max_age_seconds

        if isinstance(value, bool) or not isinstance(
            value,
            (int, float),
        ):
            raise TypeError(
                "max_age_seconds must be numeric"
            )

        if not isfinite(value) or value <= 0:
            raise ValueError(
                "max_age_seconds must be finite and positive"
            )

    def evaluate(
        self,
        *,
        observed_at: datetime,
        now: datetime,
    ) -> MediaObservationFreshness:
        """Classify an observation as fresh, stale or future."""

        for name, value in (
            ("observed_at", observed_at),
            ("now", now),
        ):
            if not isinstance(value, datetime):
                raise TypeError(
                    f"{name} must be a datetime"
                )

            if (
                value.tzinfo is None
                or value.utcoffset() is None
            ):
                raise ValueError(
                    f"{name} must be timezone-aware"
                )

        age_seconds = (
            now - observed_at
        ).total_seconds()

        if age_seconds < 0:
            status: MediaObservationFreshnessStatus = (
                "future"
            )
        elif age_seconds <= self.max_age_seconds:
            status = "fresh"
        else:
            status = "stale"

        return MediaObservationFreshness(
            status=status,
            age_seconds=age_seconds,
            max_age_seconds=float(
                self.max_age_seconds
            ),
        )
