"""Operational Media Health composition independent of profile conformance."""

from dataclasses import dataclass

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
)


@dataclass(frozen=True)
class MediaOperationalHealthResult:
    """Operational availability, quality and composed status."""

    availability_status: HealthStatus
    quality_status: HealthStatus
    status: HealthStatus


def evaluate_media_operational_health(
    *,
    video_availability: EvidenceAvailability,
    audio_availability: EvidenceAvailability,
    quality_status: HealthStatus,
    video_required: bool = True,
    audio_required: bool = True,
) -> MediaOperationalHealthResult:
    """Compose health without consulting expected codec or profile.

    Availability is evaluated from observed video/audio evidence.
    Quality is supplied separately and must not be invented here.
    """

    if not isinstance(video_availability, EvidenceAvailability):
        raise TypeError(
            "video_availability must be EvidenceAvailability"
        )

    if not isinstance(audio_availability, EvidenceAvailability):
        raise TypeError(
            "audio_availability must be EvidenceAvailability"
        )

    if not isinstance(quality_status, HealthStatus):
        raise TypeError(
            "quality_status must be HealthStatus"
        )

    if not isinstance(video_required, bool):
        raise TypeError("video_required must be bool")

    if not isinstance(audio_required, bool):
        raise TypeError("audio_required must be bool")

    evaluator = OperationalMediaHealthEvaluator()

    video_status = evaluator.evaluate_track_availability(
        availability=video_availability
    )

    audio_status = evaluator.evaluate_track_availability(
        availability=audio_availability
    )

    if not video_required:
        video_status = HealthStatus.HEALTHY

    if not audio_required:
        audio_status = HealthStatus.HEALTHY

    if HealthStatus.CRITICAL in (
        video_status,
        audio_status,
    ):
        availability_status = HealthStatus.CRITICAL

    elif HealthStatus.DEGRADED in (
        video_status,
        audio_status,
    ):
        availability_status = HealthStatus.DEGRADED

    elif HealthStatus.UNKNOWN in (
        video_status,
        audio_status,
    ):
        availability_status = HealthStatus.UNKNOWN

    else:
        availability_status = HealthStatus.HEALTHY

    status = evaluator.evaluate_operational_status(
        availability_status=availability_status,
        quality_status=quality_status,
    )

    return MediaOperationalHealthResult(
        availability_status=availability_status,
        quality_status=quality_status,
        status=status,
    )
