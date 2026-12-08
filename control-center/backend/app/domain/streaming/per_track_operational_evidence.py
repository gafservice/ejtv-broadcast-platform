"""Operational measurement evidence for individual media tracks.

This module preserves:
- the identity of each observed stream;
- the measurement dimension;
- the operational measurement result;
- the timestamp of the measurement.

It does not:
- connect to media sources;
- execute measurements;
- infer expected codecs;
- aggregate service health;
- access databases;
- generate alarms.

An empty evidence batch does not certify a healthy service.

Evidence validation against the observed inventory,
measurement plan and freshness policy belongs to a
separate validation layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.streaming.health import HealthStatus


@dataclass(frozen=True)
class PerTrackOperationalEvidence:
    """One measurement result for one individual media track."""

    stream_index: int
    dimension: str
    status: HealthStatus
    observed_at: datetime
    observation_id: str | None = None

    def __post_init__(self) -> None:

        if (
            type(self.stream_index) is not int
            or self.stream_index < 0
        ):
            raise ValueError(
                "stream_index must be a non-negative integer"
            )

        if not isinstance(self.dimension, str):
            raise TypeError(
                "dimension must be a string"
            )

        normalized_dimension = self.dimension.strip()

        if not normalized_dimension:
            raise ValueError(
                "dimension must not be blank"
            )

        object.__setattr__(
            self,
            "dimension",
            normalized_dimension,
        )

        if not isinstance(self.status, HealthStatus):
            raise TypeError(
                "status must be HealthStatus"
            )

        if not isinstance(self.observed_at, datetime):
            raise TypeError(
                "observed_at must be datetime"
            )

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() is None
        ):
            raise ValueError(
                "observed_at must be timezone-aware"
            )


        if self.observation_id is not None:
            if not isinstance(self.observation_id, str):
                raise TypeError(
                    "observation_id must be a string or None"
                )

            normalized_observation_id = (
                self.observation_id.strip()
            )

            if not normalized_observation_id:
                raise ValueError(
                    "observation_id must not be blank"
                )

            object.__setattr__(
                self,
                "observation_id",
                normalized_observation_id,
            )


@dataclass(frozen=True)
class PerTrackOperationalEvidenceBatch:
    """Measurement evidence associated with one media service."""

    service_id: str
    path_name: str | None
    evidence: tuple[PerTrackOperationalEvidence, ...]

    def __post_init__(self) -> None:

        if not isinstance(self.service_id, str):
            raise TypeError(
                "service_id must be a string"
            )

        normalized_service_id = self.service_id.strip()

        if not normalized_service_id:
            raise ValueError(
                "service_id must not be blank"
            )

        object.__setattr__(
            self,
            "service_id",
            normalized_service_id,
        )

        if (
            self.path_name is not None
            and not isinstance(self.path_name, str)
        ):
            raise TypeError(
                "path_name must be a string or None"
            )

        if not isinstance(self.evidence, tuple):
            raise TypeError(
                "evidence must be a tuple"
            )

        seen_measurements: set[tuple[int, str]] = set()

        for item in self.evidence:

            if not isinstance(
                item,
                PerTrackOperationalEvidence,
            ):
                raise TypeError(
                    "evidence must contain "
                    "PerTrackOperationalEvidence"
                )

            measurement_identity = (
                item.stream_index,
                item.dimension,
            )

            if measurement_identity in seen_measurements:
                raise ValueError(
                    "duplicate track measurement: "
                    f"{measurement_identity}"
                )

            seen_measurements.add(
                measurement_identity
            )
