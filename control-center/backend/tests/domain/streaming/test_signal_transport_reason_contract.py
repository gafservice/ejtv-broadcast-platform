"""Contract for independent Transport Health reason."""

import json

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import MediaHealth
from app.domain.streaming.signal_health import (
    SignalHealth,
    SignalHealthEvaluator,
)
from app.domain.streaming.source_transport_health import (
    SourceTransportHealth,
)
from app.noc.current_state.signal_health_codec import (
    SignalHealthCodec,
)


def make_health(*, transport_reason=None):
    return SignalHealth(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        media_status=HealthStatus.CRITICAL,
        transport_status=HealthStatus.DEGRADED,
        status=HealthStatus.CRITICAL,
        reason="media critical",
        transport_reason=transport_reason,
    )


def test_signal_health_preserves_independent_transport_reason():
    health = make_health(transport_reason="no traffic")

    assert health.reason == "media critical"
    assert health.transport_reason == "no traffic"


def test_evaluator_preserves_transport_reason_when_media_dominates():
    media = MediaHealth(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        status=HealthStatus.CRITICAL,
    )

    transport = SourceTransportHealth(
        service_id="impact",
        path_name="impact",
        source_type="futureSource",
        status=HealthStatus.DEGRADED,
        reason="no traffic",
    )

    result = SignalHealthEvaluator().evaluate(
        media_health=media,
        transport_health=transport,
    )

    assert result.status is HealthStatus.CRITICAL
    assert result.reason == "media critical"
    assert result.transport_status is HealthStatus.DEGRADED
    assert result.transport_reason == "no traffic"


def test_codec_round_trip_preserves_transport_reason():
    codec = SignalHealthCodec()

    health = make_health(transport_reason="no traffic")

    encoded = codec.encode(health)
    decoded = codec.decode(encoded)

    assert json.loads(encoded)["transport_reason"] == "no traffic"
    assert decoded.transport_reason == "no traffic"
    assert decoded.reason == "media critical"


def test_legacy_payload_without_transport_reason_defaults_to_none():
    codec = SignalHealthCodec()

    legacy = json.dumps(
        {
            "profile_id": "impact-main",
            "service_id": "impact",
            "path_name": "impact",
            "media_status": "CRITICAL",
            "transport_status": "DEGRADED",
            "status": "CRITICAL",
            "reason": "media critical",
        }
    )

    result = codec.decode(legacy)

    assert result.reason == "media critical"
    assert result.transport_reason is None
