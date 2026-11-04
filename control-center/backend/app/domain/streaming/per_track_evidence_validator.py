"""Validate per-track operational evidence against a measurement plan.

Responsibilities:
- preserve service and track identity;
- reject unplanned measurement evidence;
- reject evidence belonging to another service or path;
- enforce evidence freshness;
- return UNKNOWN for missing, stale or future evidence.

This module does not:
- execute media measurements;
- connect to streaming services;
- access databases;
- modify operational configuration;
- generate alarms;
- certify complete audiovisual health.

The validator assumes that its measurement plan corresponds
to the intended inventory generation. It does not independently
prove continuity of stream_index across topology changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.per_track_measurement_planner import (
    PerTrackMeasurementPlanningResult,
)

from app.domain.streaming.per_track_operational_evidence import (
    PerTrackOperationalEvidenceBatch,
)


@dataclass(frozen=True)
class ValidatedPerTrackMeasurement:
    """Validated operational result for one planned measurement."""

    stream_index: int
    dimension: str
    status: HealthStatus


@dataclass(frozen=True)
class PerTrackEvidenceValidationResult:
    """Results for all measurements in one service plan."""

    service_id: str
    path_name: str | None
    measurements: tuple[ValidatedPerTrackMeasurement, ...]


class PerTrackEvidenceValidator:
    """Validate measurement identity and temporal freshness."""

    def validate(
        self,
        *,
        plan: PerTrackMeasurementPlanningResult,
        batch: PerTrackOperationalEvidenceBatch,
        now: datetime,
        max_age_seconds: float,
    ) -> PerTrackEvidenceValidationResult:

        if not isinstance(
            plan,
            PerTrackMeasurementPlanningResult,
        ):
            raise TypeError(
                "plan must be PerTrackMeasurementPlanningResult"
            )

        if not isinstance(
            batch,
            PerTrackOperationalEvidenceBatch,
        ):
            raise TypeError(
                "batch must be PerTrackOperationalEvidenceBatch"
            )

        if not isinstance(now, datetime):
            raise TypeError(
                "now must be datetime"
            )

        if (
            now.tzinfo is None
            or now.utcoffset() is None
        ):
            raise ValueError(
                "now must be timezone-aware"
            )

        if (
            isinstance(max_age_seconds, bool)
            or not isinstance(
                max_age_seconds,
                (int, float),
            )
        ):
            raise TypeError(
                "max_age_seconds must be numeric"
            )

        if (
            not isfinite(max_age_seconds)
            or max_age_seconds <= 0
        ):
            raise ValueError(
                "max_age_seconds must be finite and positive"
            )

        if batch.service_id != plan.service_id:
            raise ValueError(
                "evidence service_id does not match plan"
            )

        if batch.path_name != plan.path_name:
            raise ValueError(
                "evidence path_name does not match plan"
            )

        planned_measurements: set[
            tuple[int, str]
        ] = set()

        for track in plan.tracks:
            for dimension in track.measurements:
                identity = (
                    track.stream_index,
                    dimension,
                )

                if identity in planned_measurements:
                    raise ValueError(
                        "duplicate planned measurement"
                    )

                planned_measurements.add(identity)

        received = {}

        for item in batch.evidence:
            identity = (
                item.stream_index,
                item.dimension,
            )

            if identity not in planned_measurements:
                raise ValueError(
                    "evidence does not match a planned "
                    f"measurement: {identity}"
                )

            if identity in received:
                raise ValueError(
                    "duplicate evidence measurement"
                )

            received[identity] = item

        validated: list[
            ValidatedPerTrackMeasurement
        ] = []

        for track in plan.tracks:
            for dimension in track.measurements:
                identity = (
                    track.stream_index,
                    dimension,
                )

                item = received.get(identity)

                if item is None:
                    status = HealthStatus.UNKNOWN

                else:
                    age_seconds = (
                        now - item.observed_at
                    ).total_seconds()

                    if (
                        age_seconds < 0
                        or age_seconds > max_age_seconds
                    ):
                        status = HealthStatus.UNKNOWN
                    else:
                        status = item.status

                validated.append(
                    ValidatedPerTrackMeasurement(
                        stream_index=track.stream_index,
                        dimension=dimension,
                        status=status,
                    )
                )

        return PerTrackEvidenceValidationResult(
            service_id=plan.service_id,
            path_name=plan.path_name,
            measurements=tuple(validated),
        )
