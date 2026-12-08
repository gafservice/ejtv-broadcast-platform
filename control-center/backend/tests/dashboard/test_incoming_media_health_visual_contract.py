"""Contract for independent MEDIA HEALTH in SIGNAL cards."""

from io import StringIO

import pytest
from rich.console import Console

from app.domain.streaming.health import HealthStatus
from app.dashboard.models.incoming_panel import (
    IncomingPanelData,
    IncomingRowData,
)
from app.dashboard.renderers.incoming_signal_cards_renderer import (
    IncomingSignalCardsRenderer,
)


def render_health(*, signal_status, media_status):
    row = IncomingRowData(
        path_name="impact",
        source="SRT",
        status="ACTIVE",
        bitrate_receive_mbps=6.0,
        health_status=signal_status,
        media_health_status=media_status,
    )

    panel = IncomingSignalCardsRenderer().render(
        IncomingPanelData(rows=(row,)),
        selected_path_name="impact",
    )

    output = StringIO()

    console = Console(
        file=output,
        width=122,
        force_terminal=False,
        color_system=None,
    )

    console.print(panel)

    return output.getvalue()


@pytest.mark.parametrize(
    ("signal_status", "media_status", "expected_media"),
    (
        (
            HealthStatus.DEGRADED,
            HealthStatus.HEALTHY,
            "HEALTHY",
        ),
        (
            HealthStatus.HEALTHY,
            HealthStatus.UNKNOWN,
            "UNKNOWN",
        ),
        (
            HealthStatus.UNKNOWN,
            HealthStatus.UNKNOWN,
            "UNKNOWN",
        ),
        (
            HealthStatus.HEALTHY,
            None,
            "N/A",
        ),
    ),
)
def test_media_health_has_independent_visual_row(
    signal_status,
    media_status,
    expected_media,
):
    screen = render_health(
        signal_status=signal_status,
        media_status=media_status,
    )

    assert "HEALTH" in screen
    assert "Status" in screen

    # SIGNAL remains the canonical global status.
    assert signal_status.value in screen

    # MEDIA must have its own labelled row.
    media_lines = [
        line
        for line in screen.splitlines()
        if "Media" in line
    ]

    assert len(media_lines) == 1

    assert expected_media in media_lines[0]
