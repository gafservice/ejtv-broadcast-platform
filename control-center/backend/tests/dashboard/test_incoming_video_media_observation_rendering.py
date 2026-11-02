"""VIDEO tab must render normalized media evidence."""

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
from app.dashboard.renderers.dashboard_renderer import DashboardRenderer

from tests.dashboard.test_dashboard_renderer import (
    build_dashboard_data,
)
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    InputMediaObservation,
    VideoTrackObservation,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


def test_video_tab_renders_selected_media_observation():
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
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="h264",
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
            active_view=TerminalView.INCOMING
        ),
        incoming_selection_state=IncomingSelectionState(
            selected_path_name="impact"
        ),
        incoming_detail_tab_state=IncomingDetailTabState(
            active_tab=IncomingDetailTab.VIDEO
        ),
    )

    console = Console(
        width=120,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(layout)
    rendered = console.export_text()

    assert "impact" in rendered.lower()
    assert "h264" in rendered.lower()
    assert "Metrics: N/A" not in rendered
