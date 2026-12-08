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
    from dataclasses import replace

    binding = make_binding()

    identified = replace(
        binding.batch.evidence[0],
        observation_id=binding.inventory_observation_id,
    )

    batch = replace(
        binding.batch,
        evidence=(identified,),
    )

    binding = replace(binding, batch=batch)

    result = validate(binding)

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


def test_plan_with_unobserved_track_is_rejected():
    binding = make_binding()

    extra_track = PerTrackMeasurementPlan(
        stream_index=99,
        component_type="audio",
        codec="aac",
        measurements=("silence_detection",),
    )

    plan = PerTrackMeasurementPlanningResult(
        service_id=binding.plan.service_id,
        path_name=binding.plan.path_name,
        tracks=binding.plan.tracks + (extra_track,),
    )

    from dataclasses import replace

    invalid = replace(binding, plan=plan)

    with pytest.raises(ValueError):
        validate(invalid)


def test_plan_with_wrong_observed_component_type_is_rejected():
    binding = make_binding()

    wrong_track = PerTrackMeasurementPlan(
        stream_index=0,
        component_type="audio",
        codec="h264",
        measurements=("video_availability",),
    )

    plan = PerTrackMeasurementPlanningResult(
        service_id=binding.plan.service_id,
        path_name=binding.plan.path_name,
        tracks=(wrong_track,),
    )

    from dataclasses import replace

    invalid = replace(binding, plan=plan)

    with pytest.raises(ValueError):
        validate(invalid)


def test_plan_with_wrong_observed_codec_is_rejected():
    binding = make_binding()

    wrong_track = PerTrackMeasurementPlan(
        stream_index=0,
        component_type="video",
        codec="hevc",
        measurements=("video_availability",),
    )

    plan = PerTrackMeasurementPlanningResult(
        service_id=binding.plan.service_id,
        path_name=binding.plan.path_name,
        tracks=(wrong_track,),
    )

    from dataclasses import replace

    invalid = replace(binding, plan=plan)

    with pytest.raises(ValueError):
        validate(invalid)



# RED-004: individual measurement observation identity.
#
# Matching identifiers at the binding level are insufficient.
# Each measurement must identify its own observation.
#
# These tests intentionally fail until the production contract
# validates individual measurement identity.


def test_red004_individual_evidence_identity_mismatch():
    from dataclasses import replace

    binding = make_binding()

    item = binding.batch.evidence[0]

    mismatched = replace(
        item,
        observation_id="obs-previous",
    )

    batch = replace(
        binding.batch,
        evidence=(mismatched,),
    )

    invalid = replace(binding, batch=batch)

    with pytest.raises(ValueError):
        validate(invalid)


def test_red004_missing_individual_identity_cannot_certify_healthy():
    binding = make_binding()

    result = validate(binding)

    assert result.measurements[0].status is HealthStatus.UNKNOWN


def test_red004_matching_individual_identity_preserves_healthy():
    from dataclasses import replace

    binding = make_binding()

    item = binding.batch.evidence[0]

    identified = replace(
        item,
        observation_id=binding.inventory_observation_id,
    )

    batch = replace(
        binding.batch,
        evidence=(identified,),
    )

    valid = replace(binding, batch=batch)

    result = validate(valid)

    assert result.measurements[0].status is HealthStatus.HEALTHY



def test_red005_valid_degraded_evidence_is_preserved():
    from dataclasses import replace

    binding = make_binding()

    item = replace(
        binding.batch.evidence[0],
        observation_id=binding.inventory_observation_id,
        status=HealthStatus.DEGRADED,
    )

    binding = replace(
        binding,
        batch=replace(
            binding.batch,
            evidence=(item,),
        ),
    )

    result = validate(binding)

    assert result.measurements[0].status is HealthStatus.DEGRADED


def test_red005_valid_critical_evidence_is_preserved():
    from dataclasses import replace

    binding = make_binding()

    item = replace(
        binding.batch.evidence[0],
        observation_id=binding.inventory_observation_id,
        status=HealthStatus.CRITICAL,
    )

    binding = replace(
        binding,
        batch=replace(
            binding.batch,
            evidence=(item,),
        ),
    )

    result = validate(binding)

    assert result.measurements[0].status is HealthStatus.CRITICAL


def test_red005_invalid_individual_identity_rejected():
    from dataclasses import replace

    binding = make_binding()

    with pytest.raises(ValueError):
        replace(
            binding.batch.evidence[0],
            observation_id="   ",
        )

    with pytest.raises(TypeError):
        replace(
            binding.batch.evidence[0],
            observation_id=123,
        )


def test_red005_unplanned_unidentified_evidence_rejected():
    from dataclasses import replace

    binding = make_binding()

    unexpected = replace(
        binding.batch.evidence[0],
        dimension="unexpected_measurement",
        observation_id=None,
    )

    binding = replace(
        binding,
        batch=replace(
            binding.batch,
            evidence=(unexpected,),
        ),
    )

    with pytest.raises(ValueError):
        validate(binding)
