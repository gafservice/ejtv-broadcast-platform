"""Operational Signal Health integration using validated dynamic evidence."""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.streaming.expected_media_profile import ExpectedMediaProfile
from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.domain.streaming.metrics import (
    MeasurementQuality,
    StreamingMeasurement,
    StreamingPathMeasurement,
)
from app.domain.streaming.models import (
    MediaMTXSnapshot,
    MediaPath,
    MediaPathStatus,
    MediaSource,
)
from app.domain.streaming.signal_health import SignalHealthEvaluator
from app.noc.runtime.dynamic_media_state_builder import (
    DynamicMediaStateBuilder,
)
from app.noc.runtime.signal_health_operational_runtime import (
    SignalHealthOperationalRuntime,
)
from app.services.source_transport_health_evaluator import (
    SourceTransportHealthEvaluator,
)


NOW = datetime(2026, 9, 23, 22, 30, tzinfo=timezone.utc)


def _profile():
    return ExpectedMediaProfile(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    )


def _dynamic_state(
    *,
    video=EvidenceAvailability.AVAILABLE,
    audio=EvidenceAvailability.AVAILABLE,
    observed_at=NOW,
    profile_id="impact-main",
):
    inventory = ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=True,
        tracks=(
            ObservedMediaTrack(
                stream_index=0,
                component_type="video",
                codec="h264",
                availability=video,
            ),
            ObservedMediaTrack(
                stream_index=1,
                component_type="audio",
                codec="aac",
                availability=audio,
            ),
        ),
    )

    return DynamicMediaStateBuilder().build(
        profile_id=profile_id,
        service_id="impact",
        path_name="impact",
        observed_at=observed_at,
        inventory=inventory,
    )


def _snapshot():
    return MediaMTXSnapshot(
        captured_at=NOW,
        paths=(
            MediaPath(
                name="impact",
                configuration_name="impact",
                status=MediaPathStatus.ACTIVE,
                ready=True,
                available=True,
                online=True,
                source=MediaSource(source_type="srtSource"),
                inbound_bytes=1_000_000,
            ),
        ),
        reported_item_count=1,
        reported_page_count=1,
    )


def _measurement(*, inbound_bytes=1_000_000):
    path = StreamingPathMeasurement(
        name="impact",
        status=MediaPathStatus.ACTIVE,
        previous_status=MediaPathStatus.ACTIVE,
        reader_count=0,
        reader_delta=0,
        inbound_delta_bytes=inbound_bytes,
        outbound_delta_bytes=0,
        inbound_bitrate_bps=(
            1_600_000.0 if inbound_bytes else 0.0
        ),
        outbound_bitrate_bps=0.0,
        state_changed=False,
        quality=MeasurementQuality.AVAILABLE,
    )

    return StreamingMeasurement(
        captured_at=NOW,
        previous_captured_at=NOW,
        interval_seconds=5.0,
        paths=(path,),
        total_inbound_bitrate_bps=(
            1_600_000.0 if inbound_bytes else 0.0
        ),
        total_outbound_bitrate_bps=0.0,
        quality=MeasurementQuality.AVAILABLE,
    )


def _runtime():
    return SignalHealthOperationalRuntime(
        source_transport_health_evaluator=SourceTransportHealthEvaluator(),
        signal_health_evaluator=SignalHealthEvaluator(),
    )


def _evaluate(state, *, inbound_bytes=1_000_000):
    return _runtime().process_operational_current_state(
        profile=_profile(),
        dynamic_media_current_state=state,
        quality_status=HealthStatus.UNKNOWN,
        media_snapshot=_snapshot(),
        measurement=_measurement(inbound_bytes=inbound_bytes),
        max_age_seconds=16.0,
    )


def test_available_tracks_without_quality_evidence_are_unknown():
    result = _evaluate(_dynamic_state())

    assert result.media_status is HealthStatus.UNKNOWN
    assert result.transport_status is HealthStatus.HEALTHY
    assert result.status is HealthStatus.UNKNOWN


def test_unavailable_audio_preserves_negative_evidence():
    result = _evaluate(
        _dynamic_state(audio=EvidenceAvailability.UNAVAILABLE)
    )

    assert result.media_status is HealthStatus.DEGRADED
    assert result.status is HealthStatus.DEGRADED


def test_missing_dynamic_state_is_unknown():
    result = _evaluate(None)

    assert result.media_status is HealthStatus.UNKNOWN


def test_stale_dynamic_state_is_unknown():
    state = _dynamic_state(
        observed_at=NOW - timedelta(seconds=17)
    )

    result = _evaluate(state)

    assert result.media_status is HealthStatus.UNKNOWN


def test_future_dynamic_state_is_rejected():
    state = _dynamic_state(
        observed_at=NOW + timedelta(seconds=1)
    )

    with pytest.raises(ValueError):
        _evaluate(state)


def test_mismatched_profile_identity_is_rejected():
    state = _dynamic_state(profile_id="different-profile")

    with pytest.raises(ValueError):
        _evaluate(state)


def test_negative_transport_dominates_unknown_media():
    result = _evaluate(
        _dynamic_state(),
        inbound_bytes=0,
    )

    assert result.media_status is HealthStatus.UNKNOWN
    assert result.transport_status is HealthStatus.DEGRADED
    assert result.status is HealthStatus.DEGRADED


def test_invalid_dynamic_state_type_is_rejected():
    with pytest.raises(TypeError):
        _evaluate(object())


@pytest.mark.parametrize(
    "unverified_quality",
    [
        HealthStatus.HEALTHY,
        HealthStatus.DEGRADED,
        HealthStatus.CRITICAL,
    ],
)
def test_unverified_quality_status_is_rejected(
    unverified_quality,
):
    """No quality conclusion without observation-bound evidence."""

    with pytest.raises(ValueError):
        _runtime().process_operational_current_state(
            profile=_profile(),
            dynamic_media_current_state=_dynamic_state(),
            quality_status=unverified_quality,
            media_snapshot=_snapshot(),
            measurement=_measurement(),
            max_age_seconds=16.0,
        )
