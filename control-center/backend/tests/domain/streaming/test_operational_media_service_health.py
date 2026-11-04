"""RED contract for service-level operational media availability.

The evaluator must derive availability from observed components,
without consulting expected codecs, profiles, or levels.

This contract does not certify audiovisual content quality.
"""

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
    OperationalMediaServiceHealth,
)


@pytest.mark.parametrize(
    ("video", "audio", "expected"),
    [
        (
            EvidenceAvailability.AVAILABLE,
            EvidenceAvailability.AVAILABLE,
            HealthStatus.HEALTHY,
        ),
        (
            EvidenceAvailability.AVAILABLE,
            EvidenceAvailability.UNAVAILABLE,
            HealthStatus.DEGRADED,
        ),
        (
            EvidenceAvailability.UNAVAILABLE,
            EvidenceAvailability.AVAILABLE,
            HealthStatus.DEGRADED,
        ),
        (
            EvidenceAvailability.UNAVAILABLE,
            EvidenceAvailability.UNAVAILABLE,
            HealthStatus.DEGRADED,
        ),
        (
            EvidenceAvailability.AVAILABLE,
            EvidenceAvailability.INSUFFICIENT,
            HealthStatus.UNKNOWN,
        ),
        (
            EvidenceAvailability.INSUFFICIENT,
            EvidenceAvailability.INSUFFICIENT,
            HealthStatus.UNKNOWN,
        ),
    ],
)
def test_service_operational_availability(
    video,
    audio,
    expected,
):
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_service_availability(
        service_id="ejtv",
        path_name="ejtv",
        video_availability=video,
        audio_availability=audio,
    )

    assert isinstance(result, OperationalMediaServiceHealth)
    assert result.service_id == "ejtv"
    assert result.path_name == "ejtv"
    assert result.status is expected


def test_service_preserves_component_results():
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_service_availability(
        service_id="enlace",
        path_name="enlace",
        video_availability=EvidenceAvailability.AVAILABLE,
        audio_availability=EvidenceAvailability.UNAVAILABLE,
    )

    assert result.video_status is HealthStatus.HEALTHY
    assert result.audio_status is HealthStatus.DEGRADED
    assert result.status is HealthStatus.DEGRADED


def test_service_does_not_require_expected_media_profile():
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_service_availability(
        service_id="impact",
        path_name="impact",
        video_availability=EvidenceAvailability.AVAILABLE,
        audio_availability=EvidenceAvailability.AVAILABLE,
    )

    assert result.status is HealthStatus.HEALTHY


def test_service_rejects_missing_identity():
    evaluator = OperationalMediaHealthEvaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate_service_availability(
            service_id="",
            path_name="ejtv",
            video_availability=EvidenceAvailability.AVAILABLE,
            audio_availability=EvidenceAvailability.AVAILABLE,
        )
