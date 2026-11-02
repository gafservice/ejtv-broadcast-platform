"""AUDIO tab must render normalized media evidence."""

from dataclasses import replace
from datetime import datetime, timezone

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
from app.dashboard.renderers.dashboard_renderer import (
    DashboardRenderer,
)
from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    EvidenceAvailability,
    InputMediaObservation,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId

from tests.dashboard.test_dashboard_renderer import (
    build_dashboard_data,
)


def test_audio_tab_renders_selected_media_observation():
    observed_at = datetime(
        2026, 10, 30, 18, 0, tzinfo=timezone.utc
    )

    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=observed_at,
        ),
        instance_id=NodeInstanceId("test-instance"),
        service_id="impact",
        observed_at=observed_at,
        path_name="impact",
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            profile="LC",
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )

    state = MediaObservationCurrentState(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=observed_at,
        observation=observation,
    )

    data = replace(
        build_dashboard_data(),
        media_observation_current_states=(state,),
    )

    layout = DashboardRenderer().render(
        data,
        terminal_navigation_state=TerminalNavigationState(
            active_view=TerminalView.INCOMING,
        ),
        incoming_selection_state=IncomingSelectionState(
            selected_path_name="impact",
        ),
        incoming_detail_tab_state=IncomingDetailTabState(
            active_tab=IncomingDetailTab.AUDIO,
        ),
    )

    detail = layout["incoming"]["signal_detail"].renderable

    console = Console(
        width=120,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(detail)
    rendered = console.export_text().lower()

    assert "impact" in rendered
    assert "aac" in rendered
    assert "48000" in rendered
    assert "stereo" in rendered
    assert "metrics: n/a" not in rendered
