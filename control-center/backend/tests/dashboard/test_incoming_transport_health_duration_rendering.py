"""Rendering integration for INCOMING Transport Health Duration."""

from datetime import datetime, timedelta, timezone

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


def render_duration(*, health_since, available_since):
    row = IncomingRowData(
        path_name="impact",
        source="IMPACT",
        status="ACTIVE",
        bitrate_receive_mbps=6.0,
        health_status=HealthStatus.HEALTHY,
        protocol="SRT",
        transport_health_status=HealthStatus.HEALTHY,
        transport_health_since=health_since,
        transport_available=True,
        transport_available_since=available_since,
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
        width=120,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(rendered)

    return console.export_text()


def test_duration_uses_transport_health_since():
    output = render_duration(
        health_since=REFERENCE - timedelta(
            hours=2,
            minutes=15,
        ),
        available_since=REFERENCE - timedelta(days=4),
    )

    assert "Duration" in output
    assert "2h 15m" in output
    assert "TRANSPORT HEALTH" in output
    assert "HEALTHY" in output


def test_duration_missing_health_since_is_unavailable():
    output = render_duration(
        health_since=None,
        available_since=REFERENCE - timedelta(days=4),
    )

    assert "Duration" in output
    assert "N/A" in output
    assert "4d" in output
