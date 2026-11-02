"""RED contract for INCOMING Transport Health Reason rendering."""

from datetime import datetime, timezone

from rich.console import Console

from app.dashboard.models.incoming_panel import (
    IncomingPanelData,
    IncomingRowData,
)
from app.dashboard.renderers.incoming_transport_cards_renderer import (
    IncomingTransportCardsRenderer,
)
from app.domain.streaming.health import HealthStatus


REFERENCE = datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc)


def render_reason(*, transport_reason, signal_reason):
    row = IncomingRowData(
        path_name="impact",
        source="IMPACT",
        status="ACTIVE",
        bitrate_receive_mbps=6.0,
        health_status=HealthStatus.CRITICAL,
        health_reason=signal_reason,
        protocol="SRT",
        transport_health_status=HealthStatus.DEGRADED,
        transport_health_reason=transport_reason,
        transport_observed_at=REFERENCE,
        transport_health_since=REFERENCE,
    )

    panel = IncomingPanelData(
        rows=(row,),
        reference_at=REFERENCE,
    )

    rendered = IncomingTransportCardsRenderer().render(
        data=panel,
        selected_path_name="impact",
    )

    console = Console(
        width=160,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(rendered)

    return console.export_text()


def test_transport_reason_is_rendered():
    output = render_reason(
        transport_reason="no traffic",
        signal_reason="media critical",
    )

    assert "TRANSPORT HEALTH" in output
    assert "Reason" in output
    assert "no traffic" in output


def test_missing_transport_reason_remains_unavailable():
    output = render_reason(
        transport_reason=None,
        signal_reason="media critical",
    )

    assert "TRANSPORT HEALTH" in output
    assert "Reason" in output
    assert "N/A" in output


def test_transport_reason_does_not_fallback_to_signal_reason():
    output = render_reason(
        transport_reason="telemetry unavailable",
        signal_reason="media critical",
    )

    assert "telemetry unavailable" in output
    assert "media critical" not in output
