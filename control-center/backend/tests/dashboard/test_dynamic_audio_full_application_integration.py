"""Full application-to-renderer dynamic audio integration."""

from datetime import datetime, timezone
from unittest.mock import Mock, call, patch

import pytest
from rich.console import Console
from rich.layout import Layout

from app.dashboard.application import DashboardApplication
from app.dashboard.models import DashboardData
from app.dashboard.models.panel_viewport import PanelViewport
from app.dashboard.models.dashboard_navigation_action import DashboardNavigationAction
from app.dashboard.models.dashboard_navigation_state import DashboardNavigationState
from app.dashboard.models.dashboard_navigation_totals import DashboardNavigationTotals
from app.domain.streaming import (
    MeasurementQuality,
    MediaMTXSnapshot,
    StreamingMeasurement,
)
from app.dashboard.models.incoming_panel import IncomingPanelData
from app.dashboard.models.terminal_navigation_state import (
    TerminalNavigationState,
    TerminalView,
)
from app.dashboard.models.incoming_selection_state import (
    IncomingSelectionState,
)
from app.dashboard.models.incoming_detail_tab_state import (
    IncomingDetailTab,
    IncomingDetailTabState,
)
from app.dashboard.renderers.dashboard_renderer import DashboardRenderer
from app.dashboard.services.dashboard_snapshot_service import (
    DashboardSnapshotService,
)


@pytest.mark.parametrize("repository_mode", ["mock", "sqlite"])
def test_full_application_renders_three_independent_audio_inventories(repository_mode, tmp_path) -> None:
    """Dashboard propagates audiovisual observation by profile identity."""
    from datetime import datetime, timezone

    from app.domain.sessions import SessionSnapshot
    from app.domain.streaming import (
        MeasurementQuality,
        MediaMTXSnapshot,
        StreamingMeasurement,
    )
    from app.domain.streaming.expected_media_profile import (
        ExpectedMediaProfile,
    )
    from app.domain.streaming.health import HealthStatus
    from app.domain.streaming.signal_health import SignalHealth
    from app.noc.current_state.signal_health_current_state import (
        SignalHealthCurrentState,
        SignalHealthCurrentStateRepository,
    )

    captured_at = datetime(
        2026,
        10,
        6,
        14,
        30,
        tzinfo=timezone.utc,
    )

    snapshot = MediaMTXSnapshot(
        captured_at=captured_at,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    measurement = StreamingMeasurement(
        captured_at=captured_at,
        previous_captured_at=None,
        interval_seconds=None,
        paths=(),
        total_inbound_bitrate_bps=None,
        total_outbound_bitrate_bps=None,
        quality=MeasurementQuality.NOT_AVAILABLE,
    )

    session_snapshot = SessionSnapshot(
        captured_at=captured_at,
        sessions=(),
    )

    from app.services.session_service import SessionService

    session_measurement = SessionService().measure(
        session_snapshot
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = session_snapshot

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = session_measurement

    dashboard_service = Mock()
    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    dashboard_data.active_connections = Mock()
    dashboard_data.active_connections.total_items = 0
    dashboard_data.active_alarms = None
    dashboard_data.recent_events = None
    dashboard_service.build_dashboard_from_measurement.return_value = (
        dashboard_data
    )

    dashboard_snapshot_service = DashboardSnapshotService()

    dashboard_renderer = Mock()

    system_service = Mock()
    system_info = Mock()
    system_info.hostname = 'server-01'
    system_service.get_system_info.return_value = system_info
    from app.domain.system import (
        CPUInfo,
        MemoryInfo,
        DiskInfo,
        NetworkInfo,
        UptimeInfo,
        SystemResources,
    )

    system_resources = SystemResources(
        cpu=CPUInfo(
            usage_percent=25.5,
            logical_cores=8,
            physical_cores=4,
            frequency_mhz=2800.0,
        ),
        memory=MemoryInfo(
            total_bytes=8000,
            available_bytes=5000,
            used_bytes=3000,
            usage_percent=37.5,
        ),
        disk=DiskInfo(
            total_bytes=100000,
            used_bytes=40000,
            free_bytes=60000,
            usage_percent=40.0,
        ),
        network=NetworkInfo(
            interface="ens2f0",
            bytes_sent=1000000,
            bytes_received=2000000,
            packets_sent=10000,
            packets_received=20000,
            errors_in=0,
            errors_out=0,
            dropped_in=0,
            dropped_out=0,
        ),
        uptime=UptimeInfo(
            uptime_seconds=86400,
        ),
        captured_at=captured_at,
    )

    system_service.get_system_resources.return_value = (
        system_resources
    )
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = Mock()
    dashboard_service.build_network_interfaces_panel.return_value = Mock()

    signal_state = SignalHealthCurrentState(
        profile_id='impact-main',
        service_id='impact',
        path_name='impact',
        observed_at=captured_at,
        health_since=captured_at,
        health=SignalHealth(
            profile_id='impact-main',
            service_id='impact',
            path_name='impact',
            media_status=HealthStatus.HEALTHY,
            transport_status=HealthStatus.HEALTHY,
            status=HealthStatus.HEALTHY,
        ),
    )

    signal_repository = Mock(
        spec=SignalHealthCurrentStateRepository
    )
    signal_repository.latest.return_value = signal_state

    media_profiles = (
        ExpectedMediaProfile(
            profile_id="impact-main",
            service_id="impact",
            path_name="impact",
        ),
        ExpectedMediaProfile(
            profile_id="ejtv-main",
            service_id="ejtv",
            path_name="ejtv",
        ),
        ExpectedMediaProfile(
            profile_id="enlace-main",
            service_id="enlace",
            path_name="enlace",
        ),
    )


    from app.domain.streaming.media_observation import (
        AudioTrackObservation,
        EvidenceAvailability,
        InputMediaObservation,
        VideoTrackObservation,
    )
    from app.noc.current_state.media_observation_current_state import (
        MediaObservationCurrentState,
    )
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    node_id = NodeId(
        id="ejtv-01",
        name="ejtv-01",
        display_name="EJTV 01",
        created_at=captured_at,
    )

    observation = InputMediaObservation(
        node_id=node_id,
        instance_id=NodeInstanceId("test-instance"),
        service_id="impact",
        path_name="impact",
        observed_at=captured_at,
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="h264",
        ),
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            sample_rate=48000,
            channels=2,
        ),
    )

    media_state = MediaObservationCurrentState(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=captured_at,
        observation=observation,
    )

    media_repository = Mock()
    media_repository.latest.return_value = media_state


    from types import SimpleNamespace

    from app.domain.streaming.media_track_inventory import (
        ObservedMediaInventory,
        ObservedMediaTrack,
    )

    from app.domain.streaming.media_observation import (
        EvidenceAvailability,
    )

    dynamic_inventory = ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=True,
        tracks=(
            ObservedMediaTrack(
                stream_index=0,
                component_type="video",
                codec="h264",
                availability=EvidenceAvailability.AVAILABLE,
            ),
            ObservedMediaTrack(
                stream_index=1,
                component_type="audio",
                codec="aac",
                availability=EvidenceAvailability.AVAILABLE,
            ),
            ObservedMediaTrack(
                stream_index=2,
                component_type="audio",
                codec="mp2",
                availability=EvidenceAvailability.AVAILABLE,
            ),
            ObservedMediaTrack(
                stream_index=3,
                component_type="audio",
                codec="aac",
                availability=EvidenceAvailability.AVAILABLE,
            ),
        ),
    )

    dynamic_state = SimpleNamespace(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=captured_at,
        inventory=dynamic_inventory,
    )

    dynamic_repository = Mock()
    dynamic_repository.latest.return_value = dynamic_state

    if repository_mode == 'sqlite':
        from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
            SQLiteDynamicMediaCurrentStateRepository,
        )
        database_path = tmp_path / 'dashboard-dynamic-media.db'
        dynamic_repository = SQLiteDynamicMediaCurrentStateRepository(
            database_path=database_path,
        )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        dashboard_snapshot_service=dashboard_snapshot_service,
        network_telemetry_service=network_telemetry_service,
        media_profiles=media_profiles,
        signal_health_current_state_repository=signal_repository,
        media_observation_current_state_repository=media_repository,
        dynamic_media_current_state_repository=dynamic_repository,
    )


    def make_state(profile_id, service_id, codecs):
        inventory = ObservedMediaInventory(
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
        )

        return SimpleNamespace(
            profile_id=profile_id,
            service_id=service_id,
            path_name=service_id,
            observed_at=captured_at,
            inventory=inventory,
        )

    states = (
        make_state(
            "impact-main", "impact",
            ("aac", "mp2", "aac"),
        ),
        make_state(
            "ejtv-main", "ejtv",
            ("aac", "aac"),
        ),
        make_state(
            "enlace-main", "enlace",
            ("mp2",),
        ),
    )

    states_by_identity = {
        (
            state.profile_id,
            state.service_id,
            state.path_name,
        ): state
        for state in states
    }

    def latest_dynamic(*, profile_id, service_id, path_name):
        return states_by_identity.get(
            (profile_id, service_id, path_name)
        )

    if repository_mode == 'mock':
        dynamic_repository.latest.side_effect = latest_dynamic
    else:
        from app.domain.streaming.operational_media_health import (
            OperationalMediaComponent,
            OperationalMediaHealthEvaluator,
        )
        from app.noc.current_state.dynamic_media_current_state import (
            DynamicMediaCurrentState,
        )
        from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
            SQLiteDynamicMediaCurrentStateRepository,
        )

        for state in states:
            components = tuple(
                OperationalMediaComponent(
                    component_id=f'stream-{track.stream_index}',
                    component_type=track.component_type,
                    availability=track.availability,
                )
                for track in state.inventory.tracks
            )
            health = OperationalMediaHealthEvaluator().evaluate_components(
                service_id=state.service_id,
                path_name=state.path_name,
                components=components,
            )
            dynamic_repository.save(
                state=DynamicMediaCurrentState(
                    profile_id=state.profile_id,
                    service_id=state.service_id,
                    path_name=state.path_name,
                    observed_at=state.observed_at,
                    inventory=state.inventory,
                    availability_health=health,
                )
            )

        assert database_path.is_file()
        dynamic_repository = SQLiteDynamicMediaCurrentStateRepository(
            database_path=database_path,
        )
        application._dynamic_media_current_state_repository = dynamic_repository

    signal_repository.latest.side_effect = (
        lambda *, profile_id, service_id, path_name:
        signal_state
        if (profile_id, service_id, path_name)
        == ("impact-main", "impact", "impact")
        else None
    )

    media_repository.latest.side_effect = (
        lambda *, profile_id, service_id, path_name:
        media_state
        if (profile_id, service_id, path_name)
        == ("impact-main", "impact", "impact")
        else None
    )


    result = application.build_dashboard()

    assert result is not dashboard_data
    assert len(result.dynamic_media_current_states) == 3

    expected = {
        "impact": ("impact-main", 3),
        "ejtv": ("ejtv-main", 2),
        "enlace": ("enlace-main", 1),
    }

    for path_name, (profile_id, count) in expected.items():
        layout = DashboardRenderer().render(
            result,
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
        output = console.export_text()

        assert "AUDIO DETAIL" in output
        assert profile_id in output

        track_rows = [
            line
            for line in output.splitlines()
            if "Track " in line and "Codec:" in line
        ]

        assert len(track_rows) == count, (
            path_name,
            count,
            track_rows,
        )
