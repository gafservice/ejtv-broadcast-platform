"""Three-service dynamic media acquisition integration test."""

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
from app.domain.streaming import (
    MeasurementQuality,
    MediaMTXSnapshot,
    StreamingMeasurement,
)
from app.dashboard.models.incoming_panel import IncomingPanelData


def test_application_acquires_three_independent_dynamic_inventories() -> None:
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

    dynamic_repository.latest.side_effect = latest_dynamic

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

    assert result is dashboard_data

    expected_calls = [
        call(
            profile_id=profile_id,
            service_id=service_id,
            path_name=path_name,
        )
        for profile_id, service_id, path_name in (
            ("impact-main", "impact", "impact"),
            ("ejtv-main", "ejtv", "ejtv"),
            ("enlace-main", "enlace", "enlace"),
        )
    ]

    assert (
        dynamic_repository.latest.call_args_list
        == expected_calls
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    actual_states = snapshot_input.dynamic_media_current_states

    assert len(actual_states) == 3

    actual_by_identity = {
        (
            state.profile_id,
            state.service_id,
            state.path_name,
        ): state
        for state in actual_states
    }

    assert set(actual_by_identity) == set(states_by_identity)

    for identity, expected in states_by_identity.items():
        actual = actual_by_identity[identity]

        assert actual is expected
        assert actual.inventory.service_id == identity[1]
        assert actual.inventory.path_name == identity[2]

    audio_counts = {
        identity[1]: sum(
            track.component_type == "audio"
            for track in state.inventory.tracks
        )
        for identity, state in actual_by_identity.items()
    }

    assert audio_counts == {
        "impact": 3,
        "ejtv": 2,
        "enlace": 1,
    }
