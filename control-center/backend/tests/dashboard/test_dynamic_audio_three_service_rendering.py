"""Three-service dynamic audio rendering integration tests."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from rich.console import Console

from app.dashboard.models.incoming_detail_tab_state import (
    IncomingDetailTab,
    IncomingDetailTabState,
)
from app.dashboard.models.incoming_selection_state import (
    IncomingSelectionState,
)
from app.dashboard.models.terminal_navigation_state import (
    TerminalNavigationState,
    TerminalView,
)
from app.dashboard.renderers.dashboard_renderer import DashboardRenderer
from app.dashboard.services.dashboard_snapshot_service import (
    DashboardSnapshotInput,
    DashboardSnapshotService,
)
from app.domain.streaming import (
    MeasurementQuality,
    MediaMTXSnapshot,
    StreamingMeasurement,
)
from app.domain.streaming.media_observation import EvidenceAvailability
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)


CAPTURED_AT = datetime(2026, 11, 4, 15, 0, tzinfo=UTC)


def _state(profile_id, service_id, codecs):
    return SimpleNamespace(
        profile_id=profile_id,
        service_id=service_id,
        path_name=service_id,
        observed_at=CAPTURED_AT,
        inventory=ObservedMediaInventory(
            service_id=service_id,
            path_name=service_id,
            observation_complete=True,
            tracks=tuple(
                ObservedMediaTrack(
                    stream_index=index,
                    component_type="audio",
                    codec=codec,
                    availability=EvidenceAvailability.AVAILABLE,
                )
                for index, codec in enumerate(codecs, start=1)
            ),
        ),
    )


def _build_dashboard():
    snapshot = MediaMTXSnapshot(
        captured_at=CAPTURED_AT,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    measurement = StreamingMeasurement(
        captured_at=CAPTURED_AT,
        previous_captured_at=None,
        interval_seconds=None,
        paths=(),
        total_inbound_bitrate_bps=None,
        total_outbound_bitrate_bps=None,
        quality=MeasurementQuality.NOT_AVAILABLE,
    )

    states = (
        _state(
            "impact-main",
            "impact",
            ("aac", "mp2", "aac"),
        ),
        _state(
            "ejtv-main",
            "ejtv",
            ("aac", "aac"),
        ),
        _state(
            "enlace-main",
            "enlace",
            ("mp2",),
        ),
    )

    data = DashboardSnapshotService().build_snapshot(
        DashboardSnapshotInput(
            hostname="ejtv-01",
            mediamtx_online=True,
            api_online=True,
            snapshot=snapshot,
            measurement=measurement,
            dynamic_media_current_states=states,
        )
    )

    assert data.dynamic_media_current_states == states

    return data


def _render(data, path_name):
    layout = DashboardRenderer().render(
        data,
        terminal_navigation_state=TerminalNavigationState(
            active_view=TerminalView.INCOMING,
        ),
        incoming_selection_state=IncomingSelectionState(
            selected_path_name=path_name,
        ),
        incoming_detail_tab_state=IncomingDetailTabState(
            active_tab=IncomingDetailTab.AUDIO,
        ),
    )

    console = Console(
        record=True,
        width=200,
        height=80,
        color_system=None,
        force_terminal=False,
    )

    console.print(layout)

    return console.export_text()


@pytest.mark.parametrize(
    "path_name,profile_id,expected_tracks,unexpected_tracks",
    [
        (
            "impact",
            "impact-main",
            ("Track 1", "Track 2", "Track 3"),
            (),
        ),
        (
            "ejtv",
            "ejtv-main",
            ("Track 1", "Track 2"),
            ("Track 3",),
        ),
        (
            "enlace",
            "enlace-main",
            ("Track 1",),
            ("Track 2", "Track 3"),
        ),
    ],
)
def test_three_service_audio_selection_is_isolated(
    path_name,
    profile_id,
    expected_tracks,
    unexpected_tracks,
):
    data = _build_dashboard()

    output = _render(data, path_name)

    assert "VIEW: INCOMING" in output
    assert "AUDIO DETAIL" in output
    assert profile_id in output

    for marker in expected_tracks:
        assert marker in output

    for marker in unexpected_tracks:
        assert marker not in output

    assert "Track 0" not in output


def test_three_service_audio_inventory_counts():
    data = _build_dashboard()

    for path_name, expected_count in (
        ("impact", 3),
        ("ejtv", 2),
        ("enlace", 1),
    ):
        output = _render(data, path_name)

        assert "Inventory completeness" in output
        assert "COMPLETE" in output
        assert "Audio tracks" in output

        assert (
            f"Audio tracks"
            in output
        )

        track_rows = [
            line
            for line in output.splitlines()
            if "Track " in line and "Codec:" in line
        ]

        assert len(track_rows) == expected_count
