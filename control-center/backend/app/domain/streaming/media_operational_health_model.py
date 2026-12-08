"""Operational MEDIA HEALTH independent of profile conformance."""

from app.domain.streaming.expected_media_profile import (
    MediaPresenceExpectation,
)
from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import (
    MediaComponentHealth,
    MediaHealth,
)
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
)


def evaluate_operational_component(
    *,
    component: str,
    presence: MediaPresenceExpectation,
    availability: EvidenceAvailability | None,
) -> MediaComponentHealth:
    """Evaluate component availability without codec comparisons."""

    if not isinstance(presence, MediaPresenceExpectation):
        raise TypeError(
            "presence must be MediaPresenceExpectation"
        )

    if availability is not None and not isinstance(
        availability,
        EvidenceAvailability,
    ):
        raise TypeError(
            "availability must be EvidenceAvailability or None"
        )

    evaluator = OperationalMediaHealthEvaluator()

    if presence is MediaPresenceExpectation.FORBIDDEN:
        status = HealthStatus.HEALTHY

    elif availability is None:
        status = HealthStatus.UNKNOWN

    elif (
        presence is MediaPresenceExpectation.OPTIONAL
        and availability is EvidenceAvailability.UNAVAILABLE
    ):
        status = HealthStatus.HEALTHY

    else:
        status = evaluator.evaluate_track_availability(
            availability=availability,
        )

    return MediaComponentHealth(
        component=component,
        status=status,
    )


def evaluate_operational_media_health(
    *,
    profile_id: str,
    service_id: str,
    path_name: str | None,
    container_presence: MediaPresenceExpectation | None,
    container_availability: EvidenceAvailability | None,
    video_presence: MediaPresenceExpectation | None,
    video_availability: EvidenceAvailability | None,
    audio_presence: MediaPresenceExpectation | None,
    audio_availability: EvidenceAvailability | None,
    quality_status: HealthStatus = HealthStatus.UNKNOWN,
) -> MediaHealth:
    """Build MediaHealth from operational evidence only."""

    if not isinstance(quality_status, HealthStatus):
        raise TypeError(
            "quality_status must be HealthStatus"
        )

    components = {}

    for name, presence, availability in (
        (
            "container",
            container_presence,
            container_availability,
        ),
        (
            "video",
            video_presence,
            video_availability,
        ),
        (
            "audio",
            audio_presence,
            audio_availability,
        ),
    ):
        if presence is None:
            components[name] = None
            continue

        components[name] = evaluate_operational_component(
            component=name,
            presence=presence,
            availability=availability,
        )

    statuses = tuple(
        component.status
        for component in components.values()
        if component is not None
    )

    if HealthStatus.CRITICAL in statuses:
        availability_status = HealthStatus.CRITICAL
    elif HealthStatus.DEGRADED in statuses:
        availability_status = HealthStatus.DEGRADED
    elif HealthStatus.UNKNOWN in statuses:
        availability_status = HealthStatus.UNKNOWN
    elif not statuses:
        availability_status = HealthStatus.UNKNOWN
    else:
        availability_status = HealthStatus.HEALTHY

    status = (
        OperationalMediaHealthEvaluator
        .evaluate_operational_status(
            availability_status=availability_status,
            quality_status=quality_status,
        )
    )

    return MediaHealth(
        profile_id=profile_id,
        service_id=service_id,
        path_name=path_name,
        status=status,
        container=components["container"],
        video=components["video"],
        audio=components["audio"],
    )
