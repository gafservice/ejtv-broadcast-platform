"""Dynamic media application integration tests."""

from datetime import datetime, timezone
from unittest.mock import Mock, call, patch
import pytest
from rich.layout import Layout
from app.dashboard.application import DashboardApplication
from app.dashboard.models import DashboardData
from app.dashboard.models.panel_viewport import PanelViewport
from app.dashboard.models.dashboard_navigation_action import DashboardNavigationAction
from app.dashboard.models.dashboard_navigation_state import DashboardNavigationState
from app.dashboard.models.dashboard_navigation_totals import DashboardNavigationTotals
from app.domain.streaming import MeasurementQuality, MediaMTXSnapshot, StreamingMeasurement
from app.dashboard.models.incoming_panel import IncomingPanelData

def test_application_propagates_dynamic_multitrack_inventory() -> None:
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

    session_measurement = Mock()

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

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = (
        dashboard_data
    )

    dashboard_renderer = Mock()

    system_service = Mock()
    system_info = Mock()
    system_info.hostname = 'server-01'
    system_service.get_system_info.return_value = system_info
    system_service.get_system_resources.return_value = Mock()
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
            profile_id='impact-main',
            service_id='impact',
            path_name='impact',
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

    result = application.build_dashboard()

    assert result is dashboard_data

    signal_repository.latest.assert_called_once_with(
        profile_id='impact-main',
        service_id='impact',
        path_name='impact',
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.signal_health_current_states == (
        signal_state,
    )

    media_repository.latest.assert_called_once_with(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    )


    dynamic_repository.latest.assert_called_once_with(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    )

    assert snapshot_input.dynamic_media_current_states == (
        dynamic_state,
    )

    tracks = (
        snapshot_input.dynamic_media_current_states[0]
        .inventory.tracks
    )

    audio_tracks = tuple(
        track
        for track in tracks
        if track.component_type == "audio"
    )

    assert len(audio_tracks) == 3
    assert tuple(
        track.stream_index
        for track in audio_tracks
    ) == (1, 2, 3)

    assert tuple(
        track.codec
        for track in audio_tracks
    ) == ("aac", "mp2", "aac")

    assert snapshot_input.media_observation_current_states == (
        media_state,
    )

    assert (
        snapshot_input.media_observation_current_states[0]
        .observation.video.codec
        == "h264"
    )

    assert (
        snapshot_input.media_observation_current_states[0]
        .observation.audio.codec
        == "aac"
    )
