"""Dynamic audio inventory propagation through real dashboard services."""

from datetime import UTC, datetime
from types import SimpleNamespace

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


def _track(index, kind, codec):
    return ObservedMediaTrack(
        stream_index=index,
        component_type=kind,
        codec=codec,
        availability=EvidenceAvailability.AVAILABLE,
    )


def _dashboard_data():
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

    inventory = ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=True,
        tracks=(
            _track(0, "video", "h264"),
            _track(1, "audio", "aac"),
            _track(2, "audio", "mp2"),
            _track(3, "audio", "aac"),
        ),
    )

    dynamic_state = SimpleNamespace(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=CAPTURED_AT,
        inventory=inventory,
    )

    data = DashboardSnapshotService().build_snapshot(
        DashboardSnapshotInput(
            hostname="ejtv-01",
            mediamtx_online=True,
            api_online=True,
            snapshot=snapshot,
            measurement=measurement,
            dynamic_media_current_states=(dynamic_state,),
        )
    )

    assert data.dynamic_media_current_states == (dynamic_state,)

    return data


def _render_audio(data, path_name):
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
        force_terminal=False,
        color_system=None,
    )

    console.print(layout)
    return console.export_text()


def test_dynamic_audio_survives_snapshot_and_renders_multitrack():
    data = _dashboard_data()

    output = _render_audio(data, "impact")

    assert "VIEW: INCOMING" in output
    assert "AUDIO DETAIL" in output
    assert "impact-main" in output
    assert "Audio tracks" in output

    for marker in ("Track 1", "Track 2", "Track 3", "mp2"):
        assert marker in output

    assert "Track 0" not in output


def test_dynamic_audio_inventory_does_not_leak_to_ejtv():
    output = _render_audio(_dashboard_data(), "ejtv")

    assert "Signal: ejtv" in output
    assert "Metrics: N/A" in output
    assert "Track 1" not in output
    assert "Track 2" not in output
    assert "Track 3" not in output


def test_dynamic_audio_inventory_does_not_leak_to_enlace():
    output = _render_audio(_dashboard_data(), "enlace")

    assert "Signal: enlace" in output
    assert "Metrics: N/A" in output
    assert "Track 1" not in output
    assert "Track 2" not in output
    assert "Track 3" not in output
