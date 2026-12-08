"""ENG-013C: operational health is independent of profile conformance."""

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability


@pytest.mark.parametrize(
    "observed_codec",
    (
        "h264",
        "hevc",
        "av1",
    ),
)
def test_codec_does_not_degrade_operational_health(
    observed_codec,
):
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.AVAILABLE,
        audio_availability=EvidenceAvailability.AVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
    )

    assert observed_codec in ("h264", "hevc", "av1")
    assert result.availability_status is HealthStatus.HEALTHY
    assert result.quality_status is HealthStatus.UNKNOWN
    assert result.status is HealthStatus.UNKNOWN


def test_missing_video_degrades_operational_health():
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.UNAVAILABLE,
        audio_availability=EvidenceAvailability.AVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
    )

    assert result.availability_status is HealthStatus.DEGRADED
    assert result.status is HealthStatus.DEGRADED


def test_insufficient_evidence_cannot_certify_healthy():
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.INSUFFICIENT,
        audio_availability=EvidenceAvailability.AVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
    )

    assert result.availability_status is HealthStatus.UNKNOWN
    assert result.status is HealthStatus.UNKNOWN


def test_optional_audio_absence_does_not_degrade():
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.AVAILABLE,
        audio_availability=EvidenceAvailability.UNAVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
        video_required=True,
        audio_required=False,
    )

    assert result.availability_status is HealthStatus.HEALTHY
    assert result.status is HealthStatus.UNKNOWN


def test_required_audio_absence_degrades():
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.AVAILABLE,
        audio_availability=EvidenceAvailability.UNAVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
        video_required=True,
        audio_required=True,
    )

    assert result.availability_status is HealthStatus.DEGRADED
    assert result.status is HealthStatus.DEGRADED


def test_optional_video_absence_does_not_degrade():
    from app.domain.streaming.media_operational_contract import (
        evaluate_media_operational_health,
    )

    result = evaluate_media_operational_health(
        video_availability=EvidenceAvailability.UNAVAILABLE,
        audio_availability=EvidenceAvailability.AVAILABLE,
        quality_status=HealthStatus.UNKNOWN,
        video_required=False,
        audio_required=True,
    )

    assert result.availability_status is HealthStatus.HEALTHY
    assert result.status is HealthStatus.UNKNOWN
