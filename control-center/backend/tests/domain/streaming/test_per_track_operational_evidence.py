"""Operational measurement evidence tied to individual tracks."""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.per_track_operational_evidence import (
    PerTrackOperationalEvidence,
    PerTrackOperationalEvidenceBatch,
)


NOW = datetime(
    2026, 11, 4, 12, 0, tzinfo=timezone.utc
)


def evidence(
    stream_index=1,
    dimension="silence_detection",
    status=HealthStatus.HEALTHY,
    observed_at=NOW,
):
    return PerTrackOperationalEvidence(
        stream_index=stream_index,
        dimension=dimension,
        status=status,
        observed_at=observed_at,
    )


def batch(*items):
    return PerTrackOperationalEvidenceBatch(
        service_id="enlace",
        path_name="enlace",
        evidence=tuple(items),
    )


def test_independent_audio_tracks():
    result = batch(
        evidence(1, status=HealthStatus.HEALTHY),
        evidence(2, status=HealthStatus.DEGRADED),
    )

    assert len(result.evidence) == 2
    assert result.evidence[0].stream_index == 1
    assert result.evidence[1].stream_index == 2
    assert result.evidence[1].status == HealthStatus.DEGRADED


def test_same_track_supports_multiple_measurements():
    result = batch(
        evidence(1, "silence_detection"),
        evidence(1, "audio_level"),
    )

    assert len(result.evidence) == 2


def test_duplicate_track_dimension_rejected():
    with pytest.raises(ValueError):
        batch(
            evidence(1, "silence_detection"),
            evidence(1, "silence_detection"),
        )


def test_negative_stream_index_rejected():
    with pytest.raises(ValueError):
        evidence(-1)


def test_boolean_stream_index_rejected():
    with pytest.raises((TypeError, ValueError)):
        evidence(True)


def test_blank_dimension_rejected():
    with pytest.raises(ValueError):
        evidence(dimension="   ")


def test_invalid_health_status_rejected():
    with pytest.raises(TypeError):
        evidence(status="HEALTHY")


def test_naive_timestamp_rejected():
    with pytest.raises(ValueError):
        evidence(
            observed_at=datetime(2026, 11, 4, 12, 0)
        )


def test_timestamp_preserved():
    timestamp = NOW + timedelta(seconds=5)
    result = evidence(observed_at=timestamp)

    assert result.observed_at == timestamp


def test_service_identity_preserved():
    result = batch(evidence())

    assert result.service_id == "enlace"
    assert result.path_name == "enlace"


def test_blank_service_rejected():
    with pytest.raises(ValueError):
        PerTrackOperationalEvidenceBatch(
            service_id=" ",
            path_name="enlace",
            evidence=(),
        )


def test_empty_batch_is_allowed_but_not_healthy():
    result = batch()

    assert result.evidence == ()
    assert not hasattr(result, "status") or (
        result.status != HealthStatus.HEALTHY
    )
