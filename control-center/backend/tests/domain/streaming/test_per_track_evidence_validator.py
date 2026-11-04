"""Validate per-track evidence against planned measurements."""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.per_track_measurement_planner import (
    PerTrackMeasurementPlan,
    PerTrackMeasurementPlanningResult,
)

from app.domain.streaming.per_track_operational_evidence import (
    PerTrackOperationalEvidence,
    PerTrackOperationalEvidenceBatch,
)

from app.domain.streaming.per_track_evidence_validator import (
    PerTrackEvidenceValidator,
)


NOW = datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)


def make_plan():
    return PerTrackMeasurementPlanningResult(
        service_id="enlace",
        path_name="enlace",
        tracks=(
            PerTrackMeasurementPlan(
                stream_index=0,
                component_type="video",
                codec="h264",
                measurements=("freeze_detection",),
            ),
            PerTrackMeasurementPlan(
                stream_index=1,
                component_type="audio",
                codec="aac",
                measurements=("silence_detection",),
            ),
            PerTrackMeasurementPlan(
                stream_index=2,
                component_type="audio",
                codec="ac3",
                measurements=("silence_detection",),
            ),
        ),
    )


def measurement(
    index,
    dimension,
    status=HealthStatus.HEALTHY,
    observed_at=NOW,
):
    return PerTrackOperationalEvidence(
        stream_index=index,
        dimension=dimension,
        status=status,
        observed_at=observed_at,
    )


def make_batch(*items, service_id="enlace", path_name="enlace"):
    return PerTrackOperationalEvidenceBatch(
        service_id=service_id,
        path_name=path_name,
        evidence=tuple(items),
    )


def validate(batch, *, max_age=30):
    return PerTrackEvidenceValidator().validate(
        plan=make_plan(),
        batch=batch,
        now=NOW,
        max_age_seconds=max_age,
    )


def result_for(result, index, dimension):
    return next(
        item
        for item in result.measurements
        if item.stream_index == index
        and item.dimension == dimension
    )


def test_valid_evidence_preserves_status():
    result = validate(
        make_batch(
            measurement(
                1,
                "silence_detection",
                HealthStatus.DEGRADED,
            ),
        )
    )

    assert (
        result_for(result, 1, "silence_detection").status
        == HealthStatus.DEGRADED
    )


def test_missing_evidence_is_unknown():
    result = validate(make_batch())

    assert (
        result_for(result, 1, "silence_detection").status
        == HealthStatus.UNKNOWN
    )


def test_expired_evidence_is_unknown():
    result = validate(
        make_batch(
            measurement(
                1,
                "silence_detection",
                observed_at=NOW - timedelta(seconds=31),
            ),
        )
    )

    assert (
        result_for(result, 1, "silence_detection").status
        == HealthStatus.UNKNOWN
    )


def test_future_evidence_is_unknown():
    result = validate(
        make_batch(
            measurement(
                1,
                "silence_detection",
                observed_at=NOW + timedelta(seconds=1),
            ),
        )
    )

    assert (
        result_for(result, 1, "silence_detection").status
        == HealthStatus.UNKNOWN
    )


def test_unplanned_track_rejected():
    with pytest.raises(ValueError):
        validate(
            make_batch(
                measurement(99, "silence_detection"),
            )
        )


def test_unplanned_measurement_rejected():
    with pytest.raises(ValueError):
        validate(
            make_batch(
                measurement(1, "freeze_detection"),
            )
        )


def test_other_service_rejected():
    with pytest.raises(ValueError):
        validate(
            make_batch(
                measurement(1, "silence_detection"),
                service_id="impact",
            )
        )


def test_other_path_rejected():
    with pytest.raises(ValueError):
        validate(
            make_batch(
                measurement(1, "silence_detection"),
                path_name="impact",
            )
        )


def test_multiple_audio_tracks_remain_independent():
    result = validate(
        make_batch(
            measurement(
                1,
                "silence_detection",
                HealthStatus.HEALTHY,
            ),
            measurement(
                2,
                "silence_detection",
                HealthStatus.CRITICAL,
            ),
        )
    )

    assert (
        result_for(result, 1, "silence_detection").status
        == HealthStatus.HEALTHY
    )

    assert (
        result_for(result, 2, "silence_detection").status
        == HealthStatus.CRITICAL
    )


def test_invalid_max_age_rejected():
    with pytest.raises(ValueError):
        validate(make_batch(), max_age=0)


def test_naive_now_rejected():
    with pytest.raises(ValueError):
        PerTrackEvidenceValidator().validate(
            plan=make_plan(),
            batch=make_batch(),
            now=datetime(2026, 11, 4, 12, 0),
            max_age_seconds=30,
        )


def test_all_planned_measurements_have_results():
    result = validate(make_batch())

    identities = {
        (item.stream_index, item.dimension)
        for item in result.measurements
    }

    assert identities == {
        (0, "freeze_detection"),
        (1, "silence_detection"),
        (2, "silence_detection"),
    }
