"""Observation-bound evidence identity contract.

The identity must be shared by inventory, plan and evidence.

A matching stream_index alone does not prove that evidence
belongs to the current observation.
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.domain.streaming.per_track_measurement_planner import (
    PerTrackMeasurementPlan,
    PerTrackMeasurementPlanningResult,
)
from app.domain.streaming.per_track_operational_evidence import (
    PerTrackOperationalEvidence,
    PerTrackOperationalEvidenceBatch,
)
from app.domain.streaming.observation_bound_media_evidence import (
    ObservationBoundMediaEvidence,
)


T0 = datetime(2026, 11, 4, 14, 0, tzinfo=timezone.utc)


def make_binding(
    *,
    inventory_id="obs-001",
    plan_id="obs-001",
    evidence_id="obs-001",
    service_id="enlace",
    evidence_time=T0,
):
    inventory = ObservedMediaInventory(
        service_id=service_id,
        path_name=service_id,
        observation_complete=True,
        tracks=(
            ObservedMediaTrack(
                stream_index=0,
                component_type="video",
                codec="h264",
            ),
        ),
    )

    plan = PerTrackMeasurementPlanningResult(
        service_id=service_id,
        path_name=service_id,
        tracks=(
            PerTrackMeasurementPlan(
                stream_index=0,
                component_type="video",
                codec="h264",
                measurements=("video_availability",),
            ),
        ),
    )

    batch = PerTrackOperationalEvidenceBatch(
        service_id=service_id,
        path_name=service_id,
        evidence=(
            PerTrackOperationalEvidence(
                stream_index=0,
                dimension="video_availability",
                status=HealthStatus.HEALTHY,
                observed_at=evidence_time,
            ),
        ),
    )

    return ObservationBoundMediaEvidence(
        inventory_observation_id=inventory_id,
        plan_observation_id=plan_id,
        evidence_observation_id=evidence_id,
        inventory=inventory,
        plan=plan,
        batch=batch,
    )


def validate(binding):
    return binding.validate(
        now=T0,
        max_age_seconds=30,
    )


def test_matching_observation_identity_accepts_valid_evidence():
    result = validate(make_binding())

    assert len(result.measurements) == 1
    assert result.measurements[0].status is HealthStatus.HEALTHY


def test_previous_observation_evidence_is_rejected():
    binding = make_binding(
        inventory_id="obs-002",
        plan_id="obs-002",
        evidence_id="obs-001",
    )

    with pytest.raises(ValueError):
        validate(binding)


def test_plan_from_another_observation_is_rejected():
    binding = make_binding(
        inventory_id="obs-002",
        plan_id="obs-001",
        evidence_id="obs-002",
    )

    with pytest.raises(ValueError):
        validate(binding)


def test_inventory_from_another_observation_is_rejected():
    binding = make_binding(
        inventory_id="obs-001",
        plan_id="obs-002",
        evidence_id="obs-002",
    )

    with pytest.raises(ValueError):
        validate(binding)


def test_blank_observation_identity_is_rejected():
    with pytest.raises(ValueError):
        make_binding(inventory_id=" ")


def test_stale_evidence_remains_unknown():
    binding = make_binding(
        evidence_time=T0 - timedelta(seconds=60),
    )

    result = validate(binding)

    assert result.measurements[0].status is HealthStatus.UNKNOWN


def test_future_evidence_remains_unknown():
    binding = make_binding(
        evidence_time=T0 + timedelta(seconds=1),
    )

    result = validate(binding)

    assert result.measurements[0].status is HealthStatus.UNKNOWN


def test_binding_is_service_specific():
    binding = make_binding(service_id="impact")

    result = validate(binding)

    assert result.service_id == "impact"
    assert result.path_name == "impact"
