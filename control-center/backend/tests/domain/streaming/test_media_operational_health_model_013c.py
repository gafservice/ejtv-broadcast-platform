"""ENG-013C operational MediaHealth contract tests."""

from app.domain.streaming.expected_media_profile import (
    MediaPresenceExpectation as Presence,
)
from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import (
    EvidenceAvailability as Availability,
)
from app.domain.streaming.media_operational_health_model import (
    evaluate_operational_component,
    evaluate_operational_media_health,
)


def test_required_video_absence_degrades():
    result = evaluate_operational_component(
        component="video",
        presence=Presence.REQUIRED,
        availability=Availability.UNAVAILABLE,
    )

    assert result.status is HealthStatus.DEGRADED


def test_optional_audio_absence_does_not_degrade():
    result = evaluate_operational_component(
        component="audio",
        presence=Presence.OPTIONAL,
        availability=Availability.UNAVAILABLE,
    )

    assert result.status is HealthStatus.HEALTHY


def test_optional_audio_present_is_evaluated():
    result = evaluate_operational_component(
        component="audio",
        presence=Presence.OPTIONAL,
        availability=Availability.AVAILABLE,
    )

    assert result.status is HealthStatus.HEALTHY


def test_forbidden_presence_is_conformance_only():
    result = evaluate_operational_component(
        component="audio",
        presence=Presence.FORBIDDEN,
        availability=Availability.AVAILABLE,
    )

    assert result.status is HealthStatus.HEALTHY


def test_missing_required_evidence_is_unknown():
    result = evaluate_operational_component(
        component="video",
        presence=Presence.REQUIRED,
        availability=None,
    )

    assert result.status is HealthStatus.UNKNOWN


def test_media_health_preserves_identity_and_unknown_quality():
    result = evaluate_operational_media_health(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        container_presence=None,
        container_availability=None,
        video_presence=Presence.REQUIRED,
        video_availability=Availability.AVAILABLE,
        audio_presence=Presence.REQUIRED,
        audio_availability=Availability.AVAILABLE,
    )

    assert result.profile_id == "impact-main"
    assert result.service_id == "impact"
    assert result.path_name == "impact"

    assert result.video.status is HealthStatus.HEALTHY
    assert result.audio.status is HealthStatus.HEALTHY
    assert result.status is HealthStatus.UNKNOWN


def test_media_health_real_absence_degrades():
    result = evaluate_operational_media_health(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        container_presence=None,
        container_availability=None,
        video_presence=Presence.REQUIRED,
        video_availability=Availability.UNAVAILABLE,
        audio_presence=Presence.REQUIRED,
        audio_availability=Availability.AVAILABLE,
    )

    assert result.status is HealthStatus.DEGRADED


def test_optional_absence_keeps_unknown_quality():
    result = evaluate_operational_media_health(
        profile_id="enlace-main",
        service_id="enlace",
        path_name="enlace",
        container_presence=None,
        container_availability=None,
        video_presence=Presence.REQUIRED,
        video_availability=Availability.AVAILABLE,
        audio_presence=Presence.OPTIONAL,
        audio_availability=Availability.UNAVAILABLE,
    )

    assert result.audio.status is HealthStatus.HEALTHY
    assert result.status is HealthStatus.UNKNOWN
