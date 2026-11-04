"""Contract for adapting normalized observations to operational components.

The current observation schema exposes at most one video and one audio
track. Missing optional observation fields are not proof of track absence.
"""

from types import SimpleNamespace

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    VideoTrackObservation,
    AudioTrackObservation,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
)
from app.domain.streaming.operational_media_observation_adapter import (
    OperationalMediaObservationAdapter,
)


def observation(
    *,
    video=None,
    audio=None,
    service_id="test-service",
    path_name="test",
):
    """Construct a lightweight observation-shaped object.

    These tests isolate the adapter mapping contract.
    A separate integration test will use InputMediaObservation.
    """
    return SimpleNamespace(
        service_id=service_id,
        path_name=path_name,
        video=video,
        audio=audio,
    )


@pytest.mark.parametrize(
    ("video_availability", "audio_availability", "expected"),
    [
        (
            EvidenceAvailability.AVAILABLE,
            EvidenceAvailability.AVAILABLE,
            HealthStatus.HEALTHY,
        ),
        (
            EvidenceAvailability.UNAVAILABLE,
            EvidenceAvailability.AVAILABLE,
            HealthStatus.DEGRADED,
        ),
        (
            EvidenceAvailability.AVAILABLE,
            EvidenceAvailability.INSUFFICIENT,
            HealthStatus.UNKNOWN,
        ),
    ],
)
def test_adapter_preserves_observed_availability(
    video_availability,
    audio_availability,
    expected,
):
    adapter = OperationalMediaObservationAdapter()
    evaluator = OperationalMediaHealthEvaluator()

    source = observation(
        video=VideoTrackObservation(
            availability=video_availability,
        ),
        audio=AudioTrackObservation(
            availability=audio_availability,
        ),
    )

    components = adapter.to_components(source)

    assert len(components) == 2

    assert components[0].component_id == "video-1"
    assert components[0].component_type == "video"
    assert components[0].availability is video_availability

    assert components[1].component_id == "audio-1"
    assert components[1].component_type == "audio"
    assert components[1].availability is audio_availability

    result = evaluator.evaluate_components(
        service_id=source.service_id,
        path_name=source.path_name,
        components=components,
    )

    assert result.status is expected


def test_audio_only_observation():
    adapter = OperationalMediaObservationAdapter()

    source = observation(
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
        ),
    )

    components = adapter.to_components(source)

    assert len(components) == 1
    assert components[0].component_type == "audio"


def test_video_only_observation():
    adapter = OperationalMediaObservationAdapter()

    source = observation(
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
        ),
    )

    components = adapter.to_components(source)

    assert len(components) == 1
    assert components[0].component_type == "video"


def test_missing_observations_do_not_create_fake_tracks():
    adapter = OperationalMediaObservationAdapter()
    evaluator = OperationalMediaHealthEvaluator()

    source = observation()

    components = adapter.to_components(source)

    assert components == ()

    result = evaluator.evaluate_components(
        service_id=source.service_id,
        path_name=source.path_name,
        components=components,
    )

    assert result.status is HealthStatus.UNKNOWN


def test_adapter_preserves_not_applicable_evidence():
    adapter = OperationalMediaObservationAdapter()

    source = observation(
        video=VideoTrackObservation(
            availability=EvidenceAvailability.NOT_APPLICABLE,
        ),
    )

    components = adapter.to_components(source)

    assert len(components) == 1
    assert (
        components[0].availability
        is EvidenceAvailability.NOT_APPLICABLE
    )
