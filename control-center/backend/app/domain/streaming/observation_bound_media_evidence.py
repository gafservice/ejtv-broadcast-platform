"""Bind media inventory, planning and evidence to one observation.

This module:
- verifies observation identity consistency;
- verifies service and path consistency;
- delegates measurement validation to the existing validator.

It does not:
- generate observation identifiers;
- execute media measurements;
- establish publisher continuity;
- connect to streaming sources;
- access databases;
- generate alarms;
- activate production functionality.

Matching identifiers prove contract consistency only.
They do not independently prove producer provenance.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)

from app.domain.streaming.per_track_measurement_planner import (
    PerTrackMeasurementPlanningResult,
)

from app.domain.streaming.per_track_operational_evidence import (
    PerTrackOperationalEvidenceBatch,
)

from app.domain.streaming.per_track_evidence_validator import (
    PerTrackEvidenceValidationResult,
    PerTrackEvidenceValidator,
)


@dataclass(frozen=True)
class ObservationBoundMediaEvidence:
    """Evidence associated with one explicitly identified observation."""

    inventory_observation_id: str
    plan_observation_id: str
    evidence_observation_id: str

    inventory: ObservedMediaInventory
    plan: PerTrackMeasurementPlanningResult
    batch: PerTrackOperationalEvidenceBatch

    def __post_init__(self) -> None:

        for field_name in (
            "inventory_observation_id",
            "plan_observation_id",
            "evidence_observation_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(
                    f"{field_name} must be a string"
                )

            normalized = value.strip()

            if not normalized:
                raise ValueError(
                    f"{field_name} must not be blank"
                )

            object.__setattr__(
                self,
                field_name,
                normalized,
            )

        if not isinstance(
            self.inventory,
            ObservedMediaInventory,
        ):
            raise TypeError(
                "inventory must be ObservedMediaInventory"
            )

        if not isinstance(
            self.plan,
            PerTrackMeasurementPlanningResult,
        ):
            raise TypeError(
                "plan must be PerTrackMeasurementPlanningResult"
            )

        if not isinstance(
            self.batch,
            PerTrackOperationalEvidenceBatch,
        ):
            raise TypeError(
                "batch must be PerTrackOperationalEvidenceBatch"
            )

    def validate(
        self,
        *,
        now: datetime,
        max_age_seconds: float,
    ) -> PerTrackEvidenceValidationResult:
        """Validate identity before evaluating measurement freshness."""

        if not (
            self.inventory_observation_id
            == self.plan_observation_id
            == self.evidence_observation_id
        ):
            raise ValueError(
                "inventory, plan and evidence "
                "observation identities do not match"
            )

        if not (
            self.inventory.service_id
            == self.plan.service_id
            == self.batch.service_id
        ):
            raise ValueError(
                "inventory, plan and evidence "
                "service identities do not match"
            )

        if not (
            self.inventory.path_name
            == self.plan.path_name
            == self.batch.path_name
        ):
            raise ValueError(
                "inventory, plan and evidence "
                "path identities do not match"
            )

        # The plan must describe tracks from this observation.
        # This is consistency validation, not codec compliance.
        observed_tracks = {
            track.stream_index: track
            for track in self.inventory.tracks
        }

        for planned_track in self.plan.tracks:
            observed_track = observed_tracks.get(
                planned_track.stream_index
            )

            if observed_track is None:
                raise ValueError(
                    "planned track is absent from observed inventory: "
                    f"{planned_track.stream_index}"
                )

            observed_type = (
                observed_track.component_type.strip().lower()
            )
            planned_type = (
                planned_track.component_type.strip().lower()
            )

            if observed_type != planned_type:
                raise ValueError(
                    "planned component type differs from observation: "
                    f"{planned_track.stream_index}"
                )

            observed_codec = (
                observed_track.codec.strip().lower()
                if observed_track.codec is not None
                else None
            )
            planned_codec = (
                planned_track.codec.strip().lower()
                if planned_track.codec is not None
                else None
            )

            if observed_codec != planned_codec:
                raise ValueError(
                    "planned codec differs from observation: "
                    f"{planned_track.stream_index}"
                )

        # Validate individual measurement observation identity.
        #
        # Missing identity cannot certify a measurement.
        # Mismatched identity is rejected explicitly.
        #
        # This validates declared identity consistency only.
        # Independent producer provenance remains out of scope.

        # STRUCTURAL_PREVALIDATION_RED005
        #
        # Validate the complete original batch before removing
        # measurements without individual observation identity.
        #
        # This preserves rejection of unexpected tracks and
        # measurements. The result is not used to certify health.

        PerTrackEvidenceValidator().validate(
            plan=self.plan,
            batch=self.batch,
            now=now,
            max_age_seconds=max_age_seconds,
        )

        strict_evidence = []

        for item in self.batch.evidence:
            if item.observation_id is None:
                continue

            if (
                item.observation_id
                != self.inventory_observation_id
            ):
                raise ValueError(
                    "individual evidence observation identity "
                    "does not match inventory observation"
                )

            strict_evidence.append(item)

        strict_batch = replace(
            self.batch,
            evidence=tuple(strict_evidence),
        )

        return PerTrackEvidenceValidator().validate(
            plan=self.plan,
            batch=strict_batch,
            now=now,
            max_age_seconds=max_age_seconds,
        )
