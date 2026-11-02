"""Transport reason presentation contract."""

from app.dashboard.models.incoming_panel import IncomingRowData
from app.domain.streaming.health import HealthStatus


def test_incoming_row_accepts_independent_transport_reason():
    row = IncomingRowData(
        path_name="impact",
        source="impact",
        status="ready",
        bitrate_receive_mbps=6.0,
        health_status=HealthStatus.CRITICAL,
        health_reason="media critical",
        transport_health_status=HealthStatus.DEGRADED,
        transport_health_reason="no traffic",
    )

    assert row.health_reason == "media critical"
    assert row.transport_health_reason == "no traffic"


def test_transport_reason_defaults_to_none():
    row = IncomingRowData(
        path_name="impact",
        source="impact",
        status="ready",
        bitrate_receive_mbps=6.0,
        health_status=HealthStatus.CRITICAL,
        health_reason="media critical",
        transport_health_status=HealthStatus.DEGRADED,
    )

    assert row.transport_health_reason is None
