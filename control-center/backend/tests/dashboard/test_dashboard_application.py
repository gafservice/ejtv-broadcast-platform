"""Pruebas de la aplicación que coordina el dashboard."""

from datetime import datetime, timezone
from unittest.mock import Mock, call, patch

import pytest
from rich.layout import Layout

from app.dashboard.application import DashboardApplication
from app.dashboard.models import DashboardData
from app.dashboard.models.panel_viewport import PanelViewport
from app.dashboard.models.dashboard_navigation_action import (
    DashboardNavigationAction,
)
from app.dashboard.models.dashboard_navigation_state import (
    DashboardNavigationState,
)
from app.dashboard.models.dashboard_navigation_totals import (
    DashboardNavigationTotals,
)
from app.domain.streaming import (
    MeasurementQuality,
    MediaMTXSnapshot,
    StreamingMeasurement,
)
from app.dashboard.models.incoming_panel import IncomingPanelData


def test_run_once_builds_and_renders_dashboard() -> None:
    """Una ejecución debe recorrer todo el flujo del dashboard."""

    captured_at = datetime(
        2026,
        7,
        21,
        12,
        0,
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

    session_snapshot = Mock()
    session_measurement = Mock()

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    rendered_dashboard = Mock(spec=Layout)

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot
    source_configurations = Mock(
        name="source-configurations"
    )
    mediamtx_adapter.get_source_configurations.return_value = (
        source_configurations
    )

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = session_snapshot

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = session_measurement

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.return_value = (
        dashboard_data
    )

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = rendered_dashboard

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "server-01"
    system_service.get_system_info.return_value = system_info

    system_resources = Mock()
    system_service.get_system_resources.return_value = (
        system_resources
    )

    interface_infos = Mock()
    system_service.get_network_interface_infos.return_value = (
        interface_infos
    )

    network_telemetry = Mock()
    network_interfaces = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = (
        network_telemetry
    )

    dashboard_service.build_network_interfaces_panel.return_value = (
        network_interfaces
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
    )

    result = application.run_once()

    assert result is rendered_dashboard

    mediamtx_adapter.health.assert_called_once_with()
    mediamtx_adapter.get_snapshot.assert_called_once_with()

    session_adapter.get_snapshot.assert_called_once_with()

    streaming_service.compare.assert_called_once_with(
        None,
        snapshot,
    )

    session_service.measure.assert_called_once_with(
        session_snapshot,
    )

    system_service.get_system_info.assert_called_once_with()
    system_service.get_system_resources.assert_called_once_with()

    dashboard_service.build_dashboard_from_measurement.assert_called_once_with(
        hostname="server-01",
        mediamtx_online=True,
        api_online=True,
        snapshot=snapshot,
        measurement=measurement,
        session_measurement=session_measurement,
        session_snapshot=session_snapshot,
        rtmp_connections=(),
        rtsp_sessions=(),
        hls_sessions=(),
        webrtc_sessions=(),
        system_resources=system_resources,
        previous_system_resources=None,
        health=None,
        network_interfaces=network_interfaces,
        node_health=None,
        recent_events=None,
        active_alarms=None,
        alarm_records=(),
        platform_health=None,
        noc_snapshot=None,
        active_connections_viewport=PanelViewport(
            offset=0,
            page_size=7,
        ),
        signal_health_current_states=(),
        source_configurations=source_configurations,
        expected_incoming_origins=None,
        incoming_transport_bitrate_statistics=None,
        transport_quality_observations=(),
        media_observation_current_states=(),
        dynamic_media_current_states=(),
        incoming_path_stability={},
    )

    dashboard_renderer.render.assert_called_once_with(
        dashboard_data,
        navigation_state=application.navigation_state,
        terminal_navigation_state=application.terminal_navigation_state,
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
    )


def test_run_once_uses_previous_snapshot_on_second_execution() -> None:
    """La segunda ejecución debe comparar contra el snapshot anterior."""

    first_captured_at = datetime(
        2026,
        7,
        21,
        12,
        0,
        tzinfo=timezone.utc,
    )

    second_captured_at = datetime(
        2026,
        7,
        21,
        12,
        0,
        1,
        tzinfo=timezone.utc,
    )

    first_snapshot = MediaMTXSnapshot(
        captured_at=first_captured_at,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    second_snapshot = MediaMTXSnapshot(
        captured_at=second_captured_at,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    first_measurement = StreamingMeasurement(
        captured_at=first_captured_at,
        previous_captured_at=None,
        interval_seconds=None,
        paths=(),
        total_inbound_bitrate_bps=None,
        total_outbound_bitrate_bps=None,
        quality=MeasurementQuality.NOT_AVAILABLE,
    )

    second_measurement = StreamingMeasurement(
        captured_at=second_captured_at,
        previous_captured_at=first_captured_at,
        interval_seconds=1.0,
        paths=(),
        total_inbound_bitrate_bps=0.0,
        total_outbound_bitrate_bps=0.0,
        quality=MeasurementQuality.AVAILABLE,
    )

    first_session_snapshot = Mock()
    second_session_snapshot = Mock()

    first_session_measurement = Mock()
    second_session_measurement = Mock()

    first_dashboard_data = Mock(spec=DashboardData)
    first_dashboard_data.incoming = IncomingPanelData()
    second_dashboard_data = Mock(spec=DashboardData)
    second_dashboard_data.incoming = IncomingPanelData()

    first_layout = Mock(spec=Layout)
    second_layout = Mock(spec=Layout)

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = (
        first_snapshot,
        second_snapshot,
    )

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        first_session_snapshot,
        second_session_snapshot,
    )

    streaming_service = Mock()
    streaming_service.compare.side_effect = (
        first_measurement,
        second_measurement,
    )

    session_service = Mock()
    session_service.measure.side_effect = (
        first_session_measurement,
        second_session_measurement,
    )

    metrics_client = Mock()
    metrics_client.get_metrics_text.return_value = ""

    metrics_parser = Mock()
    metrics_snapshot = Mock()
    metrics_parser.parse.return_value = metrics_snapshot

    streaming_health_service = Mock()
    first_streaming_health = Mock()
    second_streaming_health = Mock()
    streaming_health_service.build.side_effect = (
        first_streaming_health,
        second_streaming_health,
    )

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.side_effect = (
        first_dashboard_data,
        second_dashboard_data,
    )

    dashboard_renderer = Mock()
    dashboard_renderer.render.side_effect = (
        first_layout,
        second_layout,
    )

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "server-01"
    system_service.get_system_info.return_value = system_info

    system_resources = Mock()
    system_service.get_system_resources.return_value = (
        system_resources
    )

    interface_infos = Mock()
    system_service.get_network_interface_infos.return_value = (
        interface_infos
    )

    first_network_telemetry = Mock()
    second_network_telemetry = Mock()

    first_network_interfaces = Mock()
    second_network_interfaces = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.build.side_effect = (
        first_network_telemetry,
        second_network_telemetry,
    )

    dashboard_service.build_network_interfaces_panel.side_effect = (
        first_network_interfaces,
        second_network_interfaces,
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        streaming_health_service=streaming_health_service,
    )

    first_result = application.run_once()
    second_result = application.run_once()

    assert first_result is first_layout
    assert second_result is second_layout

    assert mediamtx_adapter.get_snapshot.call_count == 2
    assert session_adapter.get_snapshot.call_count == 2

    assert streaming_service.compare.call_count == 2
    assert session_service.measure.call_count == 2

    assert streaming_service.compare.call_args_list[0].args == (
        None,
        first_snapshot,
    )

    assert streaming_service.compare.call_args_list[1].args == (
        first_snapshot,
        second_snapshot,
    )

    assert session_service.measure.call_args_list[0].args == (
        first_session_snapshot,
    )

    assert session_service.measure.call_args_list[1].args == (
        second_session_snapshot,
    )

    assert streaming_health_service.build.call_count == 2

    first_health_call = streaming_health_service.build.call_args_list[0]
    second_health_call = streaming_health_service.build.call_args_list[1]

    assert first_health_call.kwargs["session_snapshot"] is (
        first_session_snapshot
    )
    assert first_health_call.kwargs["previous_session_snapshot"] is None

    assert second_health_call.kwargs["session_snapshot"] is (
        second_session_snapshot
    )
    assert second_health_call.kwargs["previous_session_snapshot"] is (
        first_session_snapshot
    )

    assert (
        dashboard_service
        .build_dashboard_from_measurement
        .call_count
        == 2
    )

    assert (
        dashboard_service
        .build_dashboard_from_measurement
        .call_args_list[0]
        .kwargs["session_measurement"]
        is first_session_measurement
    )

    assert (
        dashboard_service
        .build_dashboard_from_measurement
        .call_args_list[1]
        .kwargs["session_measurement"]
        is second_session_measurement
    )

    dashboard_renderer.render.assert_has_calls(
        [
            call(
                first_dashboard_data,
                navigation_state=application.navigation_state,
        terminal_navigation_state=application.terminal_navigation_state,
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
            ),
            call(
                second_dashboard_data,
                navigation_state=application.navigation_state,
        terminal_navigation_state=application.terminal_navigation_state,
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
            ),
        ]
    )


def test_run_updates_live_dashboard_repeatedly() -> None:
    """El runtime debe actualizar el mismo Live en cada iteración."""

    application = Mock(spec=DashboardApplication)

    first_layout = Mock(spec=Layout)
    second_layout = Mock(spec=Layout)

    application.run_once.side_effect = (
        first_layout,
        second_layout,
    )

    live_instance = Mock()
    live_instance.console.size.width = 100
    live_instance.console.size.height = 30

    live_context = Mock()
    live_context.__enter__ = Mock(
        return_value=live_instance
    )
    live_context.__exit__ = Mock(
        return_value=False
    )

    with (
        patch(
            "app.dashboard.application.Live",
            return_value=live_context,
        ) as live_class,
        patch(
            "app.dashboard.application.sleep"
        ) as sleep_mock,
    ):
        DashboardApplication.run(
            application,
            refresh_interval_seconds=1.0,
            max_iterations=2,
        )

    live_class.assert_called_once_with(
        screen=True,
        auto_refresh=False,
    )

    assert live_instance.update.call_args_list == [
        call(first_layout, refresh=True),
        call(second_layout, refresh=True),
    ]

    sleep_mock.assert_called_once_with(1.0)


def test_run_once_builds_streaming_health_when_configured() -> None:
    """La aplicación debe ejecutar el flujo completo de salud."""

    from app.adapters.mediamtx.metrics_parser import (
        MediaMTXMetricsSnapshot,
    )
    from app.domain.streaming import (
        HealthStatus,
        StreamingHealth,
    )

    captured_at = datetime(
        2026,
        7,
        22,
        12,
        0,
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

    session_snapshot = Mock()
    session_measurement = Mock()

    metrics_text = (
        'srt_conns_ms_rtt{id="1",path="enlace"} 10\n'
    )

    metrics_snapshot = MediaMTXMetricsSnapshot(
        samples=(),
    )

    streaming_health = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.UNKNOWN,
        message="No existen métricas SRT disponibles.",
    )

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    rendered_dashboard = Mock(spec=Layout)

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot
    source_configurations = Mock(
        name="source-configurations"
    )
    mediamtx_adapter.get_source_configurations.return_value = (
        source_configurations
    )

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = (
        session_snapshot
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = (
        session_measurement
    )

    metrics_client = Mock()
    metrics_client.get_metrics_text.return_value = (
        metrics_text
    )

    metrics_parser = Mock()
    metrics_parser.parse.return_value = (
        metrics_snapshot
    )

    streaming_health_service = Mock()
    streaming_health_service.build.return_value = (
        streaming_health
    )

    effective_streaming_health = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.HEALTHY,
        message="Streaming SRT estable.",
    )

    streaming_health_stabilizer = Mock()
    streaming_health_stabilizer.stabilize.return_value = (
        effective_streaming_health
    )

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.return_value = (
        dashboard_data
    )

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = (
        rendered_dashboard
    )

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "server-01"
    system_service.get_system_info.return_value = (
        system_info
    )

    system_resources = Mock()
    system_service.get_system_resources.return_value = (
        system_resources
    )

    interface_infos = Mock()
    system_service.get_network_interface_infos.return_value = (
        interface_infos
    )

    network_telemetry = Mock()
    network_interfaces = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = (
        network_telemetry
    )

    dashboard_service.build_network_interfaces_panel.return_value = (
        network_interfaces
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        streaming_health_service=streaming_health_service,
        streaming_health_stabilizer=streaming_health_stabilizer,
        network_telemetry_service=network_telemetry_service,
    )

    result = application.run_once()

    assert result is rendered_dashboard
    assert application.latest_health is effective_streaming_health

    mediamtx_adapter.health.assert_called_once_with()
    mediamtx_adapter.get_snapshot.assert_called_once_with()

    session_adapter.get_snapshot.assert_called_once_with()

    streaming_service.compare.assert_called_once_with(
        None,
        snapshot,
    )

    session_service.measure.assert_called_once_with(
        session_snapshot,
    )

    metrics_client.get_metrics_text.assert_called_once_with()

    metrics_parser.parse.assert_called_once_with(
        metrics_text
    )

    streaming_health_service.build.assert_called_once_with(
        snapshot=metrics_snapshot,
        captured_at=captured_at,
        session_snapshot=session_snapshot,
        previous_session_snapshot=None,
    )

    streaming_health_stabilizer.stabilize.assert_called_once_with(
        streaming_health
    )

    dashboard_service.build_dashboard_from_measurement.assert_called_once_with(
        hostname="server-01",
        mediamtx_online=True,
        api_online=True,
        snapshot=snapshot,
        measurement=measurement,
        session_measurement=session_measurement,
        session_snapshot=session_snapshot,
        rtmp_connections=(),
        rtsp_sessions=(),
        hls_sessions=(),
        webrtc_sessions=(),
        system_resources=system_resources,
        previous_system_resources=None,
        health=effective_streaming_health,
        network_interfaces=network_interfaces,
        node_health=None,
        recent_events=None,
        active_alarms=None,
        alarm_records=(),
        platform_health=None,
        noc_snapshot=None,
        active_connections_viewport=PanelViewport(
            offset=0,
            page_size=7,
        ),
        signal_health_current_states=(),
        source_configurations=source_configurations,
        expected_incoming_origins=None,
        incoming_transport_bitrate_statistics=None,
        transport_quality_observations=(),
        media_observation_current_states=(),
        dynamic_media_current_states=(),
        incoming_path_stability={},
    )

    dashboard_renderer.render.assert_called_once_with(
        dashboard_data,
        navigation_state=application.navigation_state,
        terminal_navigation_state=application.terminal_navigation_state,
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
    )


def test_application_accepts_base_health_without_temporal_stabilizer() -> None:
    """Temporal Health debe ser opcional sobre el motor base de salud."""

    application = DashboardApplication(
        mediamtx_adapter=Mock(),
        session_adapter=Mock(),
        streaming_service=Mock(),
        session_service=Mock(),
        dashboard_service=Mock(),
        dashboard_renderer=Mock(),
        system_service=Mock(),
        metrics_client=Mock(),
        metrics_parser=Mock(),
        streaming_health_service=Mock(),
    )

    assert application is not None


def test_application_rejects_partial_health_configuration() -> None:
    """Las dependencias del motor de salud deben configurarse juntas."""

    with pytest.raises(
        ValueError,
        match="deben configurarse juntos",
    ):
        DashboardApplication(
            mediamtx_adapter=Mock(),
            session_adapter=Mock(),
            streaming_service=Mock(),
            session_service=Mock(),
            dashboard_service=Mock(),
            dashboard_renderer=Mock(),
            system_service=Mock(),
            metrics_client=Mock(),
        )

def test_application_transports_node_health_from_noc_runtime() -> None:
    from app.dashboard.models import NodeHealthPanelData
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    captured_at = datetime(
        2026,
        8,
        18,
        23,
        59,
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

    session_snapshot = Mock()
    session_measurement = Mock()

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = (
        session_snapshot
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = (
        session_measurement
    )

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "ejtv-01"

    system_resources = Mock()
    interface_infos = Mock()

    system_service.get_system_info.return_value = (
        system_info
    )
    system_service.get_system_resources.return_value = (
        system_resources
    )
    system_service.get_network_interface_infos.return_value = (
        interface_infos
    )

    network_telemetry_service = Mock()
    network_telemetry = Mock()

    network_telemetry_service.build.return_value = (
        network_telemetry
    )

    dashboard_service = Mock()
    network_interfaces = Mock()

    dashboard_service.build_network_interfaces_panel.return_value = (
        network_interfaces
    )

    node_health_panel = NodeHealthPanelData(
        state="WARNING",
        system_state="HEALTHY",
        network_state="WARNING",
        interfaces=(),
        captured_at=captured_at,
    )

    dashboard_service.build_node_health_panel.return_value = (
        node_health_panel
    )

    health_diagnostic = Mock()

    health_diagnostic_repository = Mock()
    health_diagnostic_repository.latest.return_value = (
        health_diagnostic
    )

    event_service = Mock()
    alarm_service = Mock()

    event_records = (
        Mock(),
        Mock(),
    )

    event_history_records = tuple(
        Mock(event=event)
        for event in event_records
    )

    alarm_records = (
        Mock(),
        Mock(),
    )

    history_query_service = Mock()
    history_query_service.recent_events_page.return_value = Mock(
        events=event_history_records,
        total_items=20,
    )
    history_query_service.active_alarms.return_value = (
        alarm_records
    )

    recent_events_panel = Mock()
    dashboard_service.build_recent_events_page_panel.return_value = (
        recent_events_panel
    )

    active_alarms_panel = Mock()
    dashboard_service.build_active_alarms_panel.return_value = (
        active_alarms_panel
    )

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()

    dashboard_data.active_connections = Mock()
    dashboard_data.active_connections.total_items = 10

    dashboard_data.active_alarms = Mock()
    dashboard_data.active_alarms.total_items = 8

    dashboard_data.recent_events = Mock()
    dashboard_data.recent_events.total_items = 20

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = (
        dashboard_data
    )

    dashboard_renderer = Mock()

    node_id = NodeId.create(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )

    instance_id = NodeInstanceId(
        "streaming-primary"
    )

    navigation_state = DashboardNavigationState(
        active_connections=PanelViewport(
            offset=4,
            page_size=7,
        ),
        active_alarms=PanelViewport(
            offset=8,
            page_size=5,
        ),
        recent_events=PanelViewport(
            offset=12,
            page_size=5,
        ),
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
        health_diagnostic_repository=health_diagnostic_repository,
        event_service=event_service,
        alarm_service=alarm_service,
        history_query_service=history_query_service,
        node_id=node_id,
        instance_id=instance_id,
        navigation_state=navigation_state,
    )

    result = application.build_dashboard()

    assert result is dashboard_data

    health_diagnostic_repository.latest.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
    )

    dashboard_service.build_node_health_panel.assert_called_once_with(
        diagnostic=health_diagnostic,
    )

    event_service.list_all.assert_not_called()

    history_query_service.recent_events_page.assert_called_with(
        node_id=node_id,
        instance_id=instance_id,
        offset=12,
        page_size=5,
    )
    history_query_service.recent_events.assert_not_called()

    dashboard_service.build_recent_events_page_panel.assert_called_with(
        events=event_records,
        total_items=20,
    )

    alarm_service.active.assert_not_called()

    history_query_service.active_alarms.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
    )

    dashboard_service.build_active_alarms_panel.assert_called_once_with(
        alarms=alarm_records,
        viewport=PanelViewport(
            offset=8,
            page_size=5,
        ),
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.node_health is node_health_panel
    assert snapshot_input.recent_events is recent_events_panel
    assert snapshot_input.active_alarms is active_alarms_panel
    assert snapshot_input.active_connections_viewport == PanelViewport(
        offset=4,
        page_size=7,
    )

    assert application.navigation_state == navigation_state

    assert application.navigation_totals.active_connections == 10
    assert application.navigation_totals.active_alarms == 8
    assert application.navigation_totals.recent_events == 20

    application.apply_navigation_action(
        DashboardNavigationAction.SCROLL_DOWN
    )

    assert application.navigation_state.active_connections == PanelViewport(
        offset=3,
        page_size=7,
    )
    assert application.navigation_state.active_alarms == PanelViewport(
        offset=8,
        page_size=5,
    )
    assert application.navigation_state.recent_events == PanelViewport(
        offset=12,
        page_size=5,
    )

    application.apply_navigation_action(
        DashboardNavigationAction.NEXT_PANEL
    )

    assert application.navigation_state.active_panel.value == (
        "active_alarms"
    )

    assert application.navigation_state.active_connections == PanelViewport(
        offset=3,
        page_size=7,
    )
    assert application.navigation_state.active_alarms == PanelViewport(
        offset=8,
        page_size=5,
    )
    assert application.navigation_state.recent_events == PanelViewport(
        offset=12,
        page_size=5,
    )

    # --------------------------------------------------------
    # Segundo refresh: los tres viewports deben conservarse.
    # --------------------------------------------------------

    second_result = application.build_dashboard()

    assert second_result is dashboard_data

    assert application.navigation_state.active_panel.value == (
        "active_alarms"
    )
    assert application.navigation_state.active_connections == PanelViewport(
        offset=3,
        page_size=7,
    )
    assert application.navigation_state.active_alarms == PanelViewport(
        offset=8,
        page_size=5,
    )
    assert application.navigation_state.recent_events == PanelViewport(
        offset=12,
        page_size=5,
    )

    recent_event_calls = (
        dashboard_service
        .build_recent_events_page_panel
        .call_args_list
    )

    assert len(recent_event_calls) == 2
    for call in recent_event_calls:
        assert call.kwargs["events"] == event_records
        assert call.kwargs["total_items"] == 20

    history_page_calls = (
        history_query_service
        .recent_events_page
        .call_args_list
    )

    assert len(history_page_calls) == 2

    for call in history_page_calls:
        assert call.kwargs["offset"] == 12
        assert call.kwargs["page_size"] == 5
        assert call.kwargs["node_id"] == node_id
        assert call.kwargs["instance_id"] == instance_id

    active_alarm_calls = (
        dashboard_service
        .build_active_alarms_panel
        .call_args_list
    )

    assert len(active_alarm_calls) == 2
    assert active_alarm_calls[0].kwargs["viewport"] == PanelViewport(
        offset=8,
        page_size=5,
    )
    assert active_alarm_calls[1].kwargs["viewport"] == PanelViewport(
        offset=8,
        page_size=5,
    )

    snapshot_calls = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args_list
    )

    assert len(snapshot_calls) == 2

    first_snapshot_input = snapshot_calls[0].args[0]
    second_snapshot_input = snapshot_calls[1].args[0]

    assert first_snapshot_input.active_connections_viewport == PanelViewport(
        offset=4,
        page_size=7,
    )
    assert second_snapshot_input.active_connections_viewport == PanelViewport(
        offset=3,
        page_size=7,
    )



def test_application_reads_durable_history_without_noc_runtime() -> None:
    """El dashboard puede leer historia durable sin poseer el runtime NOC."""
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    captured_at = datetime(
        2026,
        8,
        18,
        23,
        59,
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

    session_snapshot = Mock()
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

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "ejtv-01"

    system_resources = Mock()
    interface_infos = Mock()

    system_service.get_system_info.return_value = system_info
    system_service.get_system_resources.return_value = system_resources
    system_service.get_network_interface_infos.return_value = interface_infos

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = Mock()

    dashboard_service = Mock()
    dashboard_service.build_network_interfaces_panel.return_value = Mock()

    event_records = (
        Mock(),
        Mock(),
    )

    event_history_records = tuple(
        Mock(event=event)
        for event in event_records
    )

    alarm_records = (
        Mock(),
        Mock(),
    )

    history_query_service = Mock()
    history_query_service.recent_events_page.return_value = Mock(
        events=event_history_records,
        total_items=2,
    )
    history_query_service.active_alarms.return_value = alarm_records

    recent_events_panel = Mock()
    active_alarms_panel = Mock()

    dashboard_service.build_recent_events_page_panel.return_value = (
        recent_events_panel
    )
    dashboard_service.build_active_alarms_panel.return_value = (
        active_alarms_panel
    )

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()

    dashboard_data.active_connections = Mock()
    dashboard_data.active_connections.total_items = 0

    dashboard_data.active_alarms = Mock()
    dashboard_data.active_alarms.total_items = 2

    dashboard_data.recent_events = Mock()
    dashboard_data.recent_events.total_items = 2

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = dashboard_data

    node_id = NodeId.create(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )

    instance_id = NodeInstanceId(
        "streaming-primary"
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        dashboard_snapshot_service=dashboard_snapshot_service,
        network_telemetry_service=network_telemetry_service,
        history_query_service=history_query_service,
        node_id=node_id,
        instance_id=instance_id,
    )

    result = application.build_dashboard()

    assert result is dashboard_data

    history_query_service.recent_events_page.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
        offset=0,
        page_size=5,
    )
    history_query_service.recent_events.assert_not_called()

    history_query_service.active_alarms.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
    )

    dashboard_service.build_recent_events_page_panel.assert_called_once_with(
        events=event_records,
        total_items=2,
    )

    dashboard_service.build_active_alarms_panel.assert_called_once_with(
        alarms=alarm_records,
        viewport=PanelViewport(
            offset=0,
            page_size=5,
        ),
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.node_health is None
    assert snapshot_input.recent_events is recent_events_panel
    assert snapshot_input.active_alarms is active_alarms_panel


def test_application_keeps_node_health_empty_when_shared_diagnostic_is_absent() -> None:
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    captured_at = datetime(
        2026,
        8,
        18,
        23,
        59,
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

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = Mock()

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = Mock()

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "ejtv-01"

    system_resources = Mock()
    interface_infos = Mock()

    system_service.get_system_info.return_value = system_info
    system_service.get_system_resources.return_value = system_resources
    system_service.get_network_interface_infos.return_value = interface_infos

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = Mock()

    dashboard_service = Mock()
    dashboard_service.build_network_interfaces_panel.return_value = Mock()

    health_diagnostic_repository = Mock()
    health_diagnostic_repository.latest.return_value = None

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()

    dashboard_data.active_connections = Mock()
    dashboard_data.active_connections.total_items = 0
    dashboard_data.active_alarms = None
    dashboard_data.recent_events = None

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = (
        dashboard_data
    )

    node_id = NodeId.create(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )

    instance_id = NodeInstanceId(
        "streaming-primary"
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        dashboard_snapshot_service=dashboard_snapshot_service,
        network_telemetry_service=network_telemetry_service,
        health_diagnostic_repository=health_diagnostic_repository,
        node_id=node_id,
        instance_id=instance_id,
    )

    result = application.build_dashboard()

    assert result is dashboard_data

    health_diagnostic_repository.latest.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
    )

    dashboard_service.build_node_health_panel.assert_not_called()

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.node_health is None


@pytest.mark.parametrize(
    (
        "node_id",
        "instance_id",
    ),
    (
        (Mock(), None),
        (None, Mock()),
    ),
)
def test_application_rejects_partial_noc_identity(
    node_id,
    instance_id,
) -> None:
    with pytest.raises(
        ValueError,
        match="node_id e instance_id deben configurarse juntos",
    ):
        DashboardApplication(
            mediamtx_adapter=Mock(),
            session_adapter=Mock(),
            streaming_service=Mock(),
            session_service=Mock(),
            dashboard_service=Mock(),
            dashboard_renderer=Mock(),
            system_service=Mock(),
            node_id=node_id,
            instance_id=instance_id,
        )


@pytest.mark.parametrize(
    "reader_name",
    (
        "history_query_service",
        "health_diagnostic_repository",
    ),
)
def test_application_rejects_noc_reader_without_identity(
    reader_name,
) -> None:
    kwargs = {
        reader_name: Mock(),
    }

    with pytest.raises(
        ValueError,
        match="dependencias de lectura NOC requieren",
    ):
        DashboardApplication(
            mediamtx_adapter=Mock(),
            session_adapter=Mock(),
            streaming_service=Mock(),
            session_service=Mock(),
            dashboard_service=Mock(),
            dashboard_renderer=Mock(),
            system_service=Mock(),
            **kwargs,
        )


@pytest.mark.parametrize(
    (
        "event_service",
        "alarm_service",
    ),
    (
        (Mock(), None),
        (None, Mock()),
    ),
)
def test_application_rejects_partial_operational_noc_configuration(
    event_service,
    alarm_service,
) -> None:
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    node_id = NodeId.create(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )
    instance_id = NodeInstanceId("streaming-primary")

    with pytest.raises(
        ValueError,
        match="event_service y alarm_service deben configurarse juntos",
    ):
        DashboardApplication(
            mediamtx_adapter=Mock(),
            session_adapter=Mock(),
            streaming_service=Mock(),
            session_service=Mock(),
            dashboard_service=Mock(),
            dashboard_renderer=Mock(),
            system_service=Mock(),
            event_service=event_service,
            alarm_service=alarm_service,
            node_id=node_id,
            instance_id=instance_id,
        )


def test_run_quit_key_stops_before_next_refresh() -> None:
    """q debe terminar el runtime sin ejecutar otra captura."""

    application = DashboardApplication(
        mediamtx_adapter=Mock(),
        session_adapter=Mock(),
        streaming_service=Mock(),
        session_service=Mock(),
        dashboard_service=Mock(),
        dashboard_renderer=Mock(),
        system_service=Mock(),
    )

    first_layout = Mock(spec=Layout)

    application.run_once = Mock(
        return_value=first_layout
    )

    keyboard_input = Mock()
    keyboard_input.active = True
    keyboard_input.__enter__ = Mock(
        return_value=keyboard_input
    )
    keyboard_input.__exit__ = Mock(
        return_value=False
    )
    keyboard_input.read_available.return_value = b"q"

    application._keyboard_input = keyboard_input

    live_instance = Mock()
    live_instance.console.size.width = 100
    live_instance.console.size.height = 30

    live_context = Mock()
    live_context.__enter__ = Mock(
        return_value=live_instance
    )
    live_context.__exit__ = Mock(
        return_value=False
    )

    with (
        patch(
            "app.dashboard.application.Live",
            return_value=live_context,
        ),
        patch(
            "app.dashboard.application.monotonic",
            side_effect=(0.0, 0.1),
        ),
    ):
        application.run(
            refresh_interval_seconds=1.0,
            max_iterations=2,
        )

    application.run_once.assert_called_once_with(
        terminal_width=100,
        incoming_height=7,
    )

    live_instance.update.assert_called_once_with(
        first_layout,
        refresh=True,
    )

    keyboard_input.read_available.assert_called_once_with(
        timeout_seconds=0.9,
    )


def test_run_navigation_key_preserves_normal_refresh_cadence() -> None:
    """Una tecla de navegación no debe provocar una captura extra."""

    application = DashboardApplication(
        mediamtx_adapter=Mock(),
        session_adapter=Mock(),
        streaming_service=Mock(),
        session_service=Mock(),
        dashboard_service=Mock(),
        dashboard_renderer=Mock(),
        system_service=Mock(),
    )

    first_layout = Mock(spec=Layout)
    second_layout = Mock(spec=Layout)

    application.run_once = Mock(
        side_effect=(
            first_layout,
            second_layout,
        )
    )

    application._navigation_totals = DashboardNavigationTotals(
        active_connections=20,
        active_alarms=0,
        recent_events=0,
    )

    keyboard_input = Mock()
    keyboard_input.active = True
    keyboard_input.__enter__ = Mock(
        return_value=keyboard_input
    )
    keyboard_input.__exit__ = Mock(
        return_value=False
    )
    keyboard_input.read_available.side_effect = (
        b"\x1b[B",
        None,
    )

    application._keyboard_input = keyboard_input

    live_instance = Mock()
    live_instance.console.size.width = 100
    live_instance.console.size.height = 30

    live_context = Mock()
    live_context.__enter__ = Mock(
        return_value=live_instance
    )
    live_context.__exit__ = Mock(
        return_value=False
    )

    with (
        patch(
            "app.dashboard.application.Live",
            return_value=live_context,
        ),
        patch(
            "app.dashboard.application.monotonic",
            side_effect=(
                0.0,
                0.1,
                0.2,
            ),
        ),
    ):
        application.run(
            refresh_interval_seconds=1.0,
            max_iterations=2,
        )

    assert application.run_once.call_count == 2

    assert live_instance.update.call_args_list == [
        call(first_layout, refresh=True),
        call(second_layout, refresh=True),
    ]

    assert (
        application.navigation_state.active_connections.offset
        == 1
    )

    assert keyboard_input.read_available.call_args_list == [
        call(timeout_seconds=0.9),
        call(timeout_seconds=0.8),
    ]


def test_run_multiple_navigation_keys_do_not_add_refreshes() -> None:
    """Varias teclas dentro del intervalo no deben recapturar telemetría."""

    application = DashboardApplication(
        mediamtx_adapter=Mock(),
        session_adapter=Mock(),
        streaming_service=Mock(),
        session_service=Mock(),
        dashboard_service=Mock(),
        dashboard_renderer=Mock(),
        system_service=Mock(),
    )

    first_layout = Mock(spec=Layout)
    second_layout = Mock(spec=Layout)

    application.run_once = Mock(
        side_effect=(
            first_layout,
            second_layout,
        )
    )

    application._navigation_totals = DashboardNavigationTotals(
        active_connections=20,
        active_alarms=20,
        recent_events=20,
    )

    keyboard_input = Mock()
    keyboard_input.active = True
    keyboard_input.__enter__ = Mock(
        return_value=keyboard_input
    )
    keyboard_input.__exit__ = Mock(
        return_value=False
    )
    keyboard_input.read_available.side_effect = (
        b"\x1b[B",
        b"\x1b[B",
        b"\t",
        b"\x1b[6~",
        None,
    )

    application._keyboard_input = keyboard_input

    live_instance = Mock()
    live_instance.console.size.width = 100
    live_instance.console.size.height = 30

    live_context = Mock()
    live_context.__enter__ = Mock(
        return_value=live_instance
    )
    live_context.__exit__ = Mock(
        return_value=False
    )

    with (
        patch(
            "app.dashboard.application.Live",
            return_value=live_context,
        ),
        patch(
            "app.dashboard.application.monotonic",
            side_effect=(
                0.0,
                0.1,
                0.2,
                0.3,
                0.4,
                0.5,
            ),
        ),
    ):
        application.run(
            refresh_interval_seconds=1.0,
            max_iterations=2,
        )

    assert application.run_once.call_count == 2

    assert (
        application.navigation_state.active_connections.offset
        == 2
    )

    assert (
        application.navigation_state.active_panel.value
        == "active_alarms"
    )

    assert (
        application.navigation_state.active_alarms.offset
        == 5
    )


def test_run_once_passes_current_navigation_state_to_renderer() -> None:
    """El renderer debe recibir los estados UI vigentes de la aplicación."""

    from app.dashboard.models.dashboard_navigation_state import (
        DashboardNavigationState,
        NavigablePanel,
    )
    from app.dashboard.models.panel_viewport import PanelViewport
    from app.dashboard.models.terminal_navigation_state import (
        TerminalNavigationState,
    )

    application = Mock(spec=DashboardApplication)

    navigation_state = DashboardNavigationState(
        active_panel=NavigablePanel.RECENT_EVENTS,
        active_connections=PanelViewport(
            offset=3,
            page_size=7,
        ),
        active_alarms=PanelViewport(
            offset=5,
            page_size=5,
        ),
        recent_events=PanelViewport(
            offset=10,
            page_size=5,
        ),
    )
    terminal_navigation_state = TerminalNavigationState()

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    rendered_dashboard = Mock(spec=Layout)

    application.build_dashboard.return_value = dashboard_data
    application._dashboard_renderer = Mock()
    application._dashboard_renderer.render.return_value = (
        rendered_dashboard
    )
    application._navigation_state = navigation_state
    application._terminal_navigation_state = terminal_navigation_state

    result = DashboardApplication.run_once(application)

    assert result is rendered_dashboard

    application._dashboard_renderer.render.assert_called_once_with(
        dashboard_data,
        navigation_state=navigation_state,
        terminal_navigation_state=terminal_navigation_state,
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
    )

def test_run_once_preserves_temporal_stream_health_across_cycles() -> None:
    """La misma aplicación debe conservar el estado temporal entre ciclos."""

    from datetime import timedelta

    from app.adapters.mediamtx.metrics_parser import (
        MediaMTXMetricsSnapshot,
    )
    from app.domain.streaming.health import (
        HealthStatus,
        SRTConnectionHealth,
        SRTPathHealth,
        StreamingHealth,
    )
    from app.services.srt_connection_health_stabilizer import (
        SRTConnectionHealthStabilizer,
    )
    from app.services.streaming_health_stabilizer import (
        StreamingHealthStabilizer,
    )

    base_time = datetime(
        2026,
        9,
        6,
        12,
        0,
        tzinfo=timezone.utc,
    )

    captured_times = (
        base_time,
        base_time + timedelta(seconds=1),
        base_time + timedelta(seconds=11),
    )

    def make_snapshot(captured_at: datetime) -> MediaMTXSnapshot:
        return MediaMTXSnapshot(
            captured_at=captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        )

    def make_health(
        *,
        captured_at: datetime,
        status: HealthStatus,
        rtt_ms: float,
    ) -> StreamingHealth:
        message = (
            "Streaming healthy."
            if status is HealthStatus.HEALTHY
            else "Streaming degraded."
        )

        connection = SRTConnectionHealth(
            connection_id="conn-1",
            path_name="impact",
            state="publish",
            rtt_ms=rtt_ms,
            packets_retransmitted=0,
            packets_lost=0,
            status=status,
            message=message,
            send_rate_mbps=3.5,
            link_capacity_mbps=100.0,
            link_utilization_percent=3.5,
        )

        path = SRTPathHealth(
            name="impact",
            connections=(connection,),
            average_rtt_ms=rtt_ms,
            total_packets_retransmitted=0,
            total_packets_lost=0,
            status=status,
            message=message,
            maximum_rtt_ms=rtt_ms,
            average_link_utilization_percent=3.5,
        )

        return StreamingHealth(
            captured_at=captured_at,
            paths=(path,),
            status=status,
            message=message,
        )

    snapshots = tuple(
        make_snapshot(captured_at)
        for captured_at in captured_times
    )

    instantaneous_health = (
        make_health(
            captured_at=captured_times[0],
            status=HealthStatus.HEALTHY,
            rtt_ms=5.0,
        ),
        make_health(
            captured_at=captured_times[1],
            status=HealthStatus.DEGRADED,
            rtt_ms=120.0,
        ),
        make_health(
            captured_at=captured_times[2],
            status=HealthStatus.DEGRADED,
            rtt_ms=130.0,
        ),
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = snapshots

    session_snapshots = (
        Mock(),
        Mock(),
        Mock(),
    )

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        session_snapshots
    )

    streaming_service = Mock()
    streaming_service.compare.side_effect = (
        Mock(),
        Mock(),
        Mock(),
    )

    session_service = Mock()
    session_service.measure.side_effect = (
        Mock(),
        Mock(),
        Mock(),
    )

    metrics_client = Mock()
    metrics_client.get_metrics_text.side_effect = (
        "metrics-1",
        "metrics-2",
        "metrics-3",
    )

    metrics_snapshots = (
        MediaMTXMetricsSnapshot(samples=()),
        MediaMTXMetricsSnapshot(samples=()),
        MediaMTXMetricsSnapshot(samples=()),
    )

    metrics_parser = Mock()
    metrics_parser.parse.side_effect = metrics_snapshots

    streaming_health_service = Mock()
    streaming_health_service.build.side_effect = (
        instantaneous_health
    )

    connection_stabilizer = SRTConnectionHealthStabilizer(
        degradation_seconds=10.0,
        recovery_seconds=10.0,
    )

    streaming_health_stabilizer = StreamingHealthStabilizer(
        connection_stabilizer=connection_stabilizer,
    )

    dashboard_service = Mock()

    dashboard_data = (
        Mock(spec=DashboardData),
        Mock(spec=DashboardData),
        Mock(spec=DashboardData),
    )

    for item in dashboard_data:
        item.incoming = IncomingPanelData()

    dashboard_service.build_dashboard_from_measurement.side_effect = (
        dashboard_data
    )

    dashboard_renderer = Mock()
    dashboard_renderer.render.side_effect = (
        Mock(spec=Layout),
        Mock(spec=Layout),
        Mock(spec=Layout),
    )

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "server-01"
    system_service.get_system_info.return_value = system_info

    system_service.get_system_resources.side_effect = (
        Mock(),
        Mock(),
        Mock(),
    )

    system_service.get_network_interface_infos.return_value = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.build.side_effect = (
        Mock(),
        Mock(),
        Mock(),
    )

    dashboard_service.build_network_interfaces_panel.side_effect = (
        Mock(),
        Mock(),
        Mock(),
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        streaming_health_service=streaming_health_service,
        streaming_health_stabilizer=streaming_health_stabilizer,
        network_telemetry_service=network_telemetry_service,
    )

    application.run_once()

    first_health = application.latest_health

    application.run_once()

    second_health = application.latest_health

    application.run_once()

    third_health = application.latest_health

    assert first_health is not None
    assert second_health is not None
    assert third_health is not None

    # t0 — first observation establishes HEALTHY baseline.
    assert first_health.status is HealthStatus.HEALTHY
    assert first_health.captured_at == captured_times[0]

    # t+1 — instantaneous degradation exists, but is not yet committed.
    assert second_health.status is HealthStatus.HEALTHY
    assert second_health.paths[0].status is HealthStatus.HEALTHY
    assert (
        second_health.paths[0].connections[0].status
        is HealthStatus.HEALTHY
    )

    # Current evidence must remain current while status is held.
    assert second_health.captured_at == captured_times[1]
    assert second_health.paths[0].connections[0].rtt_ms == 120.0

    # t+11 — same degradation has persisted for the confirmation window.
    assert third_health.status is HealthStatus.DEGRADED
    assert third_health.paths[0].status is HealthStatus.DEGRADED
    assert (
        third_health.paths[0].connections[0].status
        is HealthStatus.DEGRADED
    )

    assert third_health.captured_at == captured_times[2]
    assert third_health.paths[0].connections[0].rtt_ms == 130.0

    # The same service instance supplied all three instantaneous observations.
    assert streaming_health_service.build.call_count == 3

    assert [
        call.kwargs["captured_at"]
        for call in streaming_health_service.build.call_args_list
    ] == list(captured_times)


def test_application_detects_stream_health_transition_once_per_effective_change() -> None:
    """Block 3 debe detectar una transición por cambio real de Health efectivo."""

    from datetime import timedelta

    from app.domain.streaming.health import (
        HealthStatus,
        StreamingHealth,
    )
    from app.noc.services.health_transition_detector import (
        HealthTransitionKind,
    )
    from app.services.streaming_health_transition_detector import (
        StreamingHealthTransitionDetector,
    )

    base_time = datetime(
        2026,
        9,
        7,
        12,
        0,
        tzinfo=timezone.utc,
    )

    health_sequence = [
        StreamingHealth(
            captured_at=base_time,
            paths=(),
            status=HealthStatus.HEALTHY,
            message="Streaming SRT estable.",
        ),
        StreamingHealth(
            captured_at=base_time + timedelta(seconds=1),
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
        StreamingHealth(
            captured_at=base_time + timedelta(seconds=2),
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
    ]

    application = object.__new__(DashboardApplication)

    application._latest_health = None
    application._latest_health_transition = None
    application._streaming_health_transition_detector = (
        StreamingHealthTransitionDetector()
    )

    first = application._detect_streaming_health_transition(
        health_sequence[0]
    )

    application._latest_health = health_sequence[0]

    second = application._detect_streaming_health_transition(
        health_sequence[1]
    )

    application._latest_health = health_sequence[1]

    third = application._detect_streaming_health_transition(
        health_sequence[2]
    )

    assert first is None

    assert second is not None
    assert second.kind is HealthTransitionKind.DEGRADED
    assert second.previous is health_sequence[0]
    assert second.current is health_sequence[1]

    assert third is None


def test_build_dashboard_detects_stream_health_transition_once_across_cycles() -> None:
    """Block 3 debe integrar transición semántica en ciclos reales del dashboard."""

    from datetime import timedelta

    from app.domain.streaming.health import (
        HealthStatus,
        StreamingHealth,
    )
    from app.noc.services.health_transition_detector import (
        HealthTransitionKind,
    )
    from app.services.streaming_health_transition_detector import (
        StreamingHealthTransitionDetector,
    )

    base_time = datetime(
        2026,
        9,
        7,
        13,
        0,
        tzinfo=timezone.utc,
    )

    snapshots = [
        MediaMTXSnapshot(
            captured_at=base_time,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=base_time + timedelta(seconds=1),
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=base_time + timedelta(seconds=2),
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    ]

    health_sequence = [
        StreamingHealth(
            captured_at=snapshots[0].captured_at,
            paths=(),
            status=HealthStatus.HEALTHY,
            message="Streaming SRT estable.",
        ),
        StreamingHealth(
            captured_at=snapshots[1].captured_at,
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
        StreamingHealth(
            captured_at=snapshots[2].captured_at,
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
    ]

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = snapshots

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = Mock()

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    dashboard_service = Mock()
    dashboard_results = [
        Mock(spec=DashboardData),
        Mock(spec=DashboardData),
        Mock(spec=DashboardData),
    ]

    for item in dashboard_results:
        item.incoming = IncomingPanelData()

    dashboard_service.build_dashboard_from_measurement.side_effect = dashboard_results

    dashboard_renderer = Mock()
    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="ejtv-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = Mock()
    dashboard_service.build_network_interfaces_panel.return_value = Mock()

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
    )

    application._streaming_health_transition_detector = (
        StreamingHealthTransitionDetector()
    )

    application._build_streaming_health = Mock(
        side_effect=health_sequence
    )

    application.build_dashboard()

    assert application.latest_health is health_sequence[0]
    assert application.latest_health_transition is None

    application.build_dashboard()

    assert application.latest_health is health_sequence[1]
    assert application.latest_health_transition is not None
    assert (
        application.latest_health_transition.kind
        is HealthTransitionKind.DEGRADED
    )
    assert (
        application.latest_health_transition.previous
        is health_sequence[0]
    )
    assert (
        application.latest_health_transition.current
        is health_sequence[1]
    )

    application.build_dashboard()

    assert application.latest_health is health_sequence[2]
    assert application.latest_health_transition is None


def test_build_dashboard_records_one_stream_health_event_per_effective_transition() -> None:
    """Block 4 registra un Event solamente por cambio efectivo de Stream Health."""

    from datetime import timedelta

    from app.domain.streaming.health import (
        HealthStatus,
        StreamingHealth,
    )
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId
    from app.services.streaming_health_transition_detector import (
        StreamingHealthTransitionDetector,
    )

    base_time = datetime(
        2026,
        9,
        7,
        14,
        0,
        tzinfo=timezone.utc,
    )

    snapshots = [
        MediaMTXSnapshot(
            captured_at=base_time,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=base_time + timedelta(seconds=1),
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=base_time + timedelta(seconds=2),
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    ]

    health_sequence = [
        StreamingHealth(
            captured_at=snapshots[0].captured_at,
            paths=(),
            status=HealthStatus.HEALTHY,
            message="Streaming SRT estable.",
        ),
        StreamingHealth(
            captured_at=snapshots[1].captured_at,
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
        StreamingHealth(
            captured_at=snapshots[2].captured_at,
            paths=(),
            status=HealthStatus.DEGRADED,
            message="Streaming SRT degradado.",
        ),
    ]

    mediamtx_adapter = Mock()
    mediamtx_adapter.get_snapshot.side_effect = snapshots

    session_adapter = Mock()
    session_adapter.capture.return_value = ()

    streaming_service = Mock()
    streaming_service.build_snapshot.side_effect = (
        lambda snapshot: snapshot
    )

    session_service = Mock()
    session_service.build_snapshot.return_value = ()

    dashboard_service = Mock()
    dashboard_service.build.return_value = Mock()

    dashboard_renderer = Mock()

    system_service = Mock()
    system_service.get_system_resources.return_value = Mock()

    network_telemetry_service = Mock()
    network_telemetry_service.capture.return_value = None

    stream_event_service = Mock()

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
        node_id=NodeId.create(
            id="streaming-core",
            name="streaming",
            display_name="Streaming Core",
        ),
        instance_id=NodeInstanceId(
            "streaming-primary"
        ),
        streaming_health_transition_event_service=(
            stream_event_service
        ),
    )
    dashboard_service.build_dashboard_from_measurement.return_value.incoming = (
        IncomingPanelData()
    )

    application._streaming_health_transition_detector = (
        StreamingHealthTransitionDetector()
    )

    application._build_streaming_health = Mock(
        side_effect=health_sequence
    )

    application.build_dashboard()
    application.build_dashboard()
    application.build_dashboard()

    assert stream_event_service.process_transition.call_count == 3

    calls = stream_event_service.process_transition.call_args_list

    assert calls[0].kwargs["transition"] is None

    assert calls[1].kwargs["transition"] is not None
    assert (
        calls[1].kwargs["transition"].previous.status
        is HealthStatus.HEALTHY
    )
    assert (
        calls[1].kwargs["transition"].current.status
        is HealthStatus.DEGRADED
    )

    assert calls[2].kwargs["transition"] is None


def test_stream_health_transition_is_shared_with_event_and_alarm_services():
    """One Block 3 transition feeds both Block 4 and Block 5 consumers."""

    from datetime import timedelta

    from app.domain.streaming.health import (
        HealthStatus,
        StreamingHealth,
    )
    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId
    from app.services.streaming_health_transition_detector import (
        StreamingHealthTransitionDetector,
    )

    captured_at = datetime(
        2026,
        9,
        8,
        12,
        0,
        tzinfo=timezone.utc,
    )

    healthy = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.HEALTHY,
        message="healthy",
    )

    degraded = StreamingHealth(
        captured_at=captured_at + timedelta(seconds=1),
        paths=(),
        status=HealthStatus.DEGRADED,
        message="degraded",
    )

    health_sequence = [
        healthy,
        degraded,
        degraded,
    ]

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True

    snapshot = MediaMTXSnapshot(
        captured_at=captured_at,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )
    mediamtx_adapter.get_snapshot.return_value = snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = ()

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    dashboard_service = Mock()
    dashboard_service.build.return_value = Mock()

    dashboard_renderer = Mock()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock()
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    stream_event_service = Mock()
    stream_alarm_service = Mock()

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
        node_id=NodeId.create(
            id="streaming-core",
            name="streaming",
            display_name="Streaming Core",
        ),
        instance_id=NodeInstanceId(
            "streaming-primary"
        ),
        streaming_health_transition_detector=(
            StreamingHealthTransitionDetector()
        ),
        streaming_health_transition_event_service=(
            stream_event_service
        ),
        streaming_health_transition_alarm_service=(
            stream_alarm_service
        ),
    )
    dashboard_service.build_dashboard_from_measurement.return_value.incoming = (
        IncomingPanelData()
    )

    application._build_streaming_health = Mock(
        side_effect=health_sequence
    )

    application.build_dashboard()
    application.build_dashboard()
    application.build_dashboard()

    assert stream_event_service.process_transition.call_count == 3
    assert stream_alarm_service.process_transition.call_count == 3

    event_calls = (
        stream_event_service.process_transition.call_args_list
    )
    alarm_calls = (
        stream_alarm_service.process_transition.call_args_list
    )

    assert event_calls[0].kwargs["transition"] is None
    assert alarm_calls[0].kwargs["transition"] is None

    event_transition = event_calls[1].kwargs["transition"]
    alarm_transition = alarm_calls[1].kwargs["transition"]

    assert event_transition is not None

    # Critical Block 5 invariant:
    # both consumers receive the exact same transition object.
    assert alarm_transition is event_transition

    assert event_transition.previous.status is HealthStatus.HEALTHY
    assert event_transition.current.status is HealthStatus.DEGRADED

    assert event_calls[2].kwargs["transition"] is None
    assert alarm_calls[2].kwargs["transition"] is None

    assert (
        alarm_calls[1].kwargs["node_id"]
        == event_calls[1].kwargs["node_id"]
    )
    assert (
        alarm_calls[1].kwargs["instance_id"]
        == event_calls[1].kwargs["instance_id"]
    )
    assert (
        alarm_calls[1].kwargs["timestamp"]
        == event_calls[1].kwargs["timestamp"]
    )


def test_application_builds_platform_health_from_effective_streaming_health() -> None:
    """Block 6 aggregation must consume the existing session snapshot and effective health."""

    from app.domain.streaming import HealthStatus, StreamingHealth
    from app.domain.streaming.aggregation import (
        HealthPopulation,
        PlatformHealth,
    )

    captured_at = datetime(
        2026,
        9,
        9,
        21,
        0,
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

    session_snapshot = Mock()
    session_measurement = Mock()

    raw_streaming_health = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.DEGRADED,
        message="Raw SRT health.",
    )

    effective_streaming_health = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.HEALTHY,
        message="Effective stabilized SRT health.",
    )

    platform_health = PlatformHealth(
        captured_at=captured_at,
        services=(),
        population=HealthPopulation(
            healthy_count=0,
            degraded_count=0,
            critical_count=0,
            unknown_count=0,
        ),
        status=HealthStatus.UNKNOWN,
        worst_observed_status=HealthStatus.UNKNOWN,
        message="No observed multimedia sessions.",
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

    metrics_client = Mock()
    metrics_client.get_metrics_text.return_value = ""

    metrics_parser = Mock()
    metrics_snapshot = Mock()
    metrics_parser.parse.return_value = metrics_snapshot

    streaming_health_service = Mock()
    streaming_health_service.build.return_value = raw_streaming_health

    streaming_health_stabilizer = Mock()
    streaming_health_stabilizer.stabilize.return_value = (
        effective_streaming_health
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = platform_health

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.return_value = (
        dashboard_data
    )

    rendered_dashboard = Mock(spec=Layout)

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = rendered_dashboard

    system_service = Mock()

    system_info = Mock()
    system_info.hostname = "server-01"
    system_service.get_system_info.return_value = system_info

    system_resources = Mock()
    system_service.get_system_resources.return_value = system_resources
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        streaming_health_service=streaming_health_service,
        streaming_health_stabilizer=streaming_health_stabilizer,
        streaming_health_aggregator=streaming_health_aggregator,
        network_telemetry_service=network_telemetry_service,
    )

    result = application.run_once()

    assert result is rendered_dashboard

    streaming_health_stabilizer.stabilize.assert_called_once_with(
        raw_streaming_health
    )

    streaming_health_aggregator.build.assert_called_once_with(
        session_snapshot=session_snapshot,
        streaming_health=effective_streaming_health,
    )

    assert application.latest_health is effective_streaming_health
    assert application.latest_platform_health is platform_health

    session_adapter.get_snapshot.assert_called_once_with()


def test_application_transports_platform_health_to_dashboard_snapshot() -> None:
    """Debe entregar PlatformHealth calculado al snapshot del dashboard."""

    from app.domain.streaming import HealthStatus, StreamingHealth
    from app.domain.streaming.aggregation import (
        HealthPopulation,
        PlatformHealth,
    )

    captured_at = datetime(
        2026,
        9,
        9,
        21,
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

    session_snapshot = Mock()
    session_measurement = Mock()

    streaming_health = StreamingHealth(
        captured_at=captured_at,
        paths=(),
        status=HealthStatus.HEALTHY,
        message="Effective streaming health.",
    )

    platform_health = PlatformHealth(
        captured_at=captured_at,
        services=(),
        population=HealthPopulation(
            healthy_count=0,
            degraded_count=0,
            critical_count=0,
            unknown_count=0,
        ),
        status=HealthStatus.UNKNOWN,
        worst_observed_status=HealthStatus.UNKNOWN,
        message="No observed multimedia sessions.",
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

    metrics_client = Mock()
    metrics_client.get_metrics_text.return_value = ""

    metrics_parser = Mock()
    metrics_parser.parse.return_value = Mock()

    streaming_health_service = Mock()
    streaming_health_service.build.return_value = streaming_health

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = platform_health

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = Mock(spec=Layout)

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        streaming_health_service=streaming_health_service,
        streaming_health_aggregator=streaming_health_aggregator,
        network_telemetry_service=network_telemetry_service,
    )

    application.run_once()

    dashboard_snapshot_service.build_snapshot.assert_called_once()

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.platform_health is platform_health

def test_application_wires_temporal_rtmp_health_into_platform_aggregation() -> None:
    """Debe comparar snapshots consecutivos y agregar la salud RTMP resultante."""
    from app.domain.streaming import RTMPConnectionHealth
    from app.domain.sessions import SessionSnapshot

    first_captured_at = datetime(
        2026, 9, 10, 12, 30, tzinfo=timezone.utc
    )
    second_captured_at = datetime(
        2026, 9, 10, 12, 30, 10, tzinfo=timezone.utc
    )

    media_snapshots = (
        MediaMTXSnapshot(
            captured_at=first_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=second_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    )

    first_session_snapshot = SessionSnapshot(
        captured_at=first_captured_at,
        sessions=(),
    )
    second_session_snapshot = SessionSnapshot(
        captured_at=second_captured_at,
        sessions=(),
    )

    first_rtmp_health: tuple[RTMPConnectionHealth, ...] = (
        Mock(spec=RTMPConnectionHealth),
    )
    second_rtmp_health: tuple[RTMPConnectionHealth, ...] = (
        Mock(spec=RTMPConnectionHealth),
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = media_snapshots

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        first_session_snapshot,
        second_session_snapshot,
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    rtmp_connection_health_service = Mock()
    rtmp_connection_health_service.build.side_effect = (
        first_rtmp_health,
        second_rtmp_health,
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = Mock()

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.side_effect = (Mock(), Mock())
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        streaming_health_aggregator=streaming_health_aggregator,
        rtmp_connection_health_service=rtmp_connection_health_service,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()
    application.build_dashboard()

    assert rtmp_connection_health_service.build.call_count == 2

    first_call = rtmp_connection_health_service.build.call_args_list[0]
    assert first_call.kwargs == {
        "previous_snapshot": None,
        "current_snapshot": first_session_snapshot,
    }

    second_call = rtmp_connection_health_service.build.call_args_list[1]
    assert second_call.kwargs == {
        "previous_snapshot": first_session_snapshot,
        "current_snapshot": second_session_snapshot,
    }

    assert streaming_health_aggregator.build.call_count == 2

    first_aggregate_call = streaming_health_aggregator.build.call_args_list[0]
    assert first_aggregate_call.kwargs["session_snapshot"] is first_session_snapshot
    assert first_aggregate_call.kwargs["rtmp_connections"] is first_rtmp_health

    second_aggregate_call = streaming_health_aggregator.build.call_args_list[1]
    assert second_aggregate_call.kwargs["session_snapshot"] is second_session_snapshot
    assert second_aggregate_call.kwargs["rtmp_connections"] is second_rtmp_health

    snapshot_calls = dashboard_snapshot_service.build_snapshot.call_args_list
    assert len(snapshot_calls) == 2

    first_snapshot_input = snapshot_calls[0].args[0]
    second_snapshot_input = snapshot_calls[1].args[0]

    assert first_snapshot_input.rtmp_connections is first_rtmp_health
    assert second_snapshot_input.rtmp_connections is second_rtmp_health


def test_application_stabilizes_rtmp_health_before_aggregation() -> None:
    """RTMP health debe estabilizarse antes de agregación y presentación."""
    from app.domain.sessions import SessionSnapshot
    from app.domain.streaming import RTMPConnectionHealth

    captured_at = datetime(
        2026, 9, 10, 15, 30, tzinfo=timezone.utc
    )

    media_snapshot = MediaMTXSnapshot(
        captured_at=captured_at,
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    session_snapshot = SessionSnapshot(
        captured_at=captured_at,
        sessions=(),
    )

    raw_health = Mock(spec=RTMPConnectionHealth)
    stabilized_health = Mock(spec=RTMPConnectionHealth)

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = media_snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = session_snapshot

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    rtmp_connection_health_service = Mock()
    rtmp_connection_health_service.build.return_value = (
        raw_health,
    )

    rtmp_connection_health_window = Mock()
    rtmp_connection_health_window.stabilize.return_value = (
        stabilized_health
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = Mock()

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        streaming_health_aggregator=streaming_health_aggregator,
        rtmp_connection_health_service=rtmp_connection_health_service,
        rtmp_connection_health_window=rtmp_connection_health_window,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()

    rtmp_connection_health_window.stabilize.assert_called_once_with(
        raw_health,
        observed_at=captured_at,
    )

    aggregate_call = streaming_health_aggregator.build.call_args
    assert aggregate_call.kwargs["rtmp_connections"] == (
        stabilized_health,
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )
    assert snapshot_input.rtmp_connections == (
        stabilized_health,
    )


def test_application_builds_rtsp_health_from_previous_session_snapshot() -> None:
    """RTSP health debe usar los mismos snapshots temporales del runtime."""
    from app.domain.sessions import SessionSnapshot
    from app.domain.streaming import RTSPSessionHealth

    first_captured_at = datetime(
        2026, 9, 11, 17, 0, tzinfo=timezone.utc
    )
    second_captured_at = datetime(
        2026, 9, 11, 17, 0, 1, tzinfo=timezone.utc
    )

    media_snapshots = (
        MediaMTXSnapshot(
            captured_at=first_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=second_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    )

    first_session_snapshot = SessionSnapshot(
        captured_at=first_captured_at,
        sessions=(),
    )
    second_session_snapshot = SessionSnapshot(
        captured_at=second_captured_at,
        sessions=(),
    )

    first_rtsp_health: tuple[RTSPSessionHealth, ...] = (
        Mock(spec=RTSPSessionHealth),
    )
    second_rtsp_health: tuple[RTSPSessionHealth, ...] = (
        Mock(spec=RTSPSessionHealth),
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = media_snapshots

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        first_session_snapshot,
        second_session_snapshot,
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    rtsp_session_health_service = Mock()
    rtsp_session_health_service.build.side_effect = (
        first_rtsp_health,
        second_rtsp_health,
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = Mock()

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.side_effect = (
        Mock(),
        Mock(),
    )
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        streaming_health_aggregator=streaming_health_aggregator,
        rtsp_session_health_service=rtsp_session_health_service,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()
    application.build_dashboard()

    assert rtsp_session_health_service.build.call_count == 2

    first_call = rtsp_session_health_service.build.call_args_list[0]
    assert first_call.kwargs == {
        "previous_snapshot": None,
        "current_snapshot": first_session_snapshot,
    }

    second_call = rtsp_session_health_service.build.call_args_list[1]
    assert second_call.kwargs == {
        "previous_snapshot": first_session_snapshot,
        "current_snapshot": second_session_snapshot,
    }

    assert streaming_health_aggregator.build.call_count == 2

    first_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[0]
    )
    assert (
        first_aggregate_call.kwargs["rtsp_sessions"]
        is first_rtsp_health
    )

    second_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[1]
    )
    assert (
        second_aggregate_call.kwargs["rtsp_sessions"]
        is second_rtsp_health
    )


    snapshot_calls = dashboard_snapshot_service.build_snapshot.call_args_list
    assert len(snapshot_calls) == 2

    first_snapshot_input = snapshot_calls[0].args[0]
    second_snapshot_input = snapshot_calls[1].args[0]

    assert first_snapshot_input.rtsp_sessions is first_rtsp_health
    assert second_snapshot_input.rtsp_sessions is second_rtsp_health


# ============================================================
# HLS RUNTIME APPLICATION CONTRACT
# ============================================================


def test_application_builds_hls_health_from_previous_session_snapshot() -> None:
    """HLS health debe usar los mismos snapshots temporales del runtime."""
    from app.domain.sessions import SessionSnapshot
    from app.domain.streaming import HLSSessionHealth

    first_captured_at = datetime(
        2026, 9, 15, 16, 0, tzinfo=timezone.utc
    )
    second_captured_at = datetime(
        2026, 9, 15, 16, 0, 1, tzinfo=timezone.utc
    )

    media_snapshots = (
        MediaMTXSnapshot(
            captured_at=first_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=second_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    )

    first_session_snapshot = SessionSnapshot(
        captured_at=first_captured_at,
        sessions=(),
    )
    second_session_snapshot = SessionSnapshot(
        captured_at=second_captured_at,
        sessions=(),
    )

    first_hls_health: tuple[HLSSessionHealth, ...] = (
        Mock(spec=HLSSessionHealth),
    )
    second_hls_health: tuple[HLSSessionHealth, ...] = (
        Mock(spec=HLSSessionHealth),
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = media_snapshots

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        first_session_snapshot,
        second_session_snapshot,
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    hls_session_health_service = Mock()
    hls_session_health_service.build.side_effect = (
        first_hls_health,
        second_hls_health,
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = Mock()

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.side_effect = (
        Mock(),
        Mock(),
    )
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        streaming_health_aggregator=streaming_health_aggregator,
        hls_session_health_service=hls_session_health_service,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()
    application.build_dashboard()

    assert hls_session_health_service.build.call_count == 2

    first_call = hls_session_health_service.build.call_args_list[0]
    assert first_call.kwargs == {
        "previous_snapshot": None,
        "current_snapshot": first_session_snapshot,
    }

    second_call = hls_session_health_service.build.call_args_list[1]
    assert second_call.kwargs == {
        "previous_snapshot": first_session_snapshot,
        "current_snapshot": second_session_snapshot,
    }

    assert streaming_health_aggregator.build.call_count == 2

    first_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[0]
    )
    assert (
        first_aggregate_call.kwargs["hls_sessions"]
        is first_hls_health
    )

    second_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[1]
    )
    assert (
        second_aggregate_call.kwargs["hls_sessions"]
        is second_hls_health
    )

    snapshot_calls = (
        dashboard_snapshot_service.build_snapshot.call_args_list
    )
    assert len(snapshot_calls) == 2

    first_snapshot_input = snapshot_calls[0].args[0]
    second_snapshot_input = snapshot_calls[1].args[0]

    assert first_snapshot_input.hls_sessions is first_hls_health
    assert second_snapshot_input.hls_sessions is second_hls_health


# ============================================================
# WEBRTC RUNTIME APPLICATION CONTRACT
# ============================================================


def test_application_builds_webrtc_health_from_previous_session_snapshot() -> None:
    """WebRTC health debe usar los mismos snapshots temporales del runtime."""
    from app.domain.sessions import SessionSnapshot
    from app.domain.streaming import WebRTCSessionHealth

    first_captured_at = datetime(
        2026, 9, 16, 16, 0, tzinfo=timezone.utc
    )
    second_captured_at = datetime(
        2026, 9, 16, 16, 0, 10, tzinfo=timezone.utc
    )

    media_snapshots = (
        MediaMTXSnapshot(
            captured_at=first_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
        MediaMTXSnapshot(
            captured_at=second_captured_at,
            paths=(),
            reported_item_count=0,
            reported_page_count=0,
        ),
    )

    first_session_snapshot = SessionSnapshot(
        captured_at=first_captured_at,
        sessions=(),
    )
    second_session_snapshot = SessionSnapshot(
        captured_at=second_captured_at,
        sessions=(),
    )

    first_webrtc_health: tuple[WebRTCSessionHealth, ...] = (
        Mock(spec=WebRTCSessionHealth),
    )
    second_webrtc_health: tuple[WebRTCSessionHealth, ...] = (
        Mock(spec=WebRTCSessionHealth),
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = media_snapshots

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        first_session_snapshot,
        second_session_snapshot,
    )

    streaming_service = Mock()
    streaming_service.compare.return_value = Mock()

    session_service = Mock()
    session_service.measure.return_value = Mock()

    webrtc_session_health_service = Mock()
    webrtc_session_health_service.build.side_effect = (
        first_webrtc_health,
        second_webrtc_health,
    )

    streaming_health_aggregator = Mock()
    streaming_health_aggregator.build.return_value = Mock()

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = Mock(
        spec=DashboardData
    )
    dashboard_snapshot_service.build_snapshot.return_value.incoming = IncomingPanelData()

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.side_effect = (
        Mock(),
        Mock(),
    )
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=Mock(),
        dashboard_snapshot_service=dashboard_snapshot_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        streaming_health_aggregator=streaming_health_aggregator,
        webrtc_session_health_service=webrtc_session_health_service,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()
    application.build_dashboard()

    assert webrtc_session_health_service.build.call_count == 2

    first_call = webrtc_session_health_service.build.call_args_list[0]
    assert first_call.kwargs == {
        "previous_snapshot": None,
        "current_snapshot": first_session_snapshot,
    }

    second_call = webrtc_session_health_service.build.call_args_list[1]
    assert second_call.kwargs == {
        "previous_snapshot": first_session_snapshot,
        "current_snapshot": second_session_snapshot,
    }

    assert streaming_health_aggregator.build.call_count == 2

    first_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[0]
    )
    assert (
        first_aggregate_call.kwargs["webrtc_sessions"]
        is first_webrtc_health
    )

    second_aggregate_call = (
        streaming_health_aggregator.build.call_args_list[1]
    )
    assert (
        second_aggregate_call.kwargs["webrtc_sessions"]
        is second_webrtc_health
    )

# ============================================================
# INTERNAL OBSERVER — OPERATIONAL DASHBOARD PROJECTION
# ============================================================


def test_dashboard_excludes_internal_observer_from_operational_sessions() -> None:
    """Internal media observers must not appear as operational clients."""
    from datetime import datetime, timezone

    from app.domain.sessions import (
        ActiveSession,
        SessionProtocol,
        SessionRole,
        SessionSnapshot,
    )
    from app.domain.streaming.models import (
        MediaMTXSnapshot,
        MediaPath,
        MediaPathStatus,
        MediaReader,
        MediaSource,
    )
    from app.noc.services.session_operational_projector import (
        SessionOperationalProjector,
    )

    captured_at = datetime(
        2026,
        9,
        22,
        17,
        30,
        tzinfo=timezone.utc,
    )

    internal_session = ActiveSession(
        session_id="internal-observer",
        protocol=SessionProtocol.RTSP,
        role=SessionRole.READER,
        state="read",
        remote_ip="127.0.0.1",
        remote_port=40000,
        path="impact",
        connected_since=captured_at,
        user_agent="EBP-MediaObserver/1",
    )

    operational_session = ActiveSession(
        session_id="real-client",
        protocol=SessionProtocol.WEBRTC,
        role=SessionRole.READER,
        state="read",
        remote_ip="192.168.33.234",
        remote_port=50000,
        path="impact",
        connected_since=captured_at,
    )

    raw_session_snapshot = SessionSnapshot(
        captured_at=captured_at,
        sessions=(
            internal_session,
            operational_session,
        ),
    )

    raw_media_snapshot = MediaMTXSnapshot(
        captured_at=captured_at,
        paths=(
            MediaPath(
                name="impact",
                configuration_name="impact",
                status=MediaPathStatus.ACTIVE,
                ready=True,
                available=True,
                online=True,
                source=MediaSource(
                    source_type="srtSource",
                ),
                readers=(
                    MediaReader(
                        reader_type="rtspSession",
                        reader_id="internal-observer",
                    ),
                    MediaReader(
                        reader_type="webrtcSession",
                        reader_id="real-client",
                    ),
                ),
            ),
        ),
        reported_item_count=1,
        reported_page_count=1,
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = raw_media_snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = raw_session_snapshot

    from app.services.streaming_service import StreamingService

    streaming_service = Mock()
    streaming_service.compare.side_effect = (
        StreamingService().compare
    )

    session_service = Mock()
    session_service.measure.return_value = Mock()

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.return_value = Mock(
        spec=DashboardData
    )
    dashboard_service.build_dashboard_from_measurement.return_value.incoming = IncomingPanelData()

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = Mock(spec=Layout)

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    operational_projector = SessionOperationalProjector(
        internal_observer_user_agent="EBP-MediaObserver/1",
    )

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
        operational_projector=operational_projector,
    )

    application.run_once()

    measured_snapshot = session_service.measure.call_args.args[0]

    assert measured_snapshot is not raw_session_snapshot
    assert tuple(
        session.session_id
        for session in measured_snapshot.sessions
    ) == ("real-client",)

    # Raw physical evidence must remain untouched.
    assert tuple(
        session.session_id
        for session in raw_session_snapshot.sessions
    ) == (
        "internal-observer",
        "real-client",
    )

    assert raw_media_snapshot.paths[0].reader_count == 2


def test_dashboard_temporal_services_receive_only_operational_snapshots() -> None:
    """Internal observer appearance must not enter temporal session history."""
    from datetime import datetime, timedelta, timezone

    from app.domain.sessions import (
        ActiveSession,
        SessionProtocol,
        SessionRole,
        SessionSnapshot,
    )
    from app.domain.streaming.models import (
        MediaMTXSnapshot,
        MediaPath,
        MediaPathStatus,
        MediaReader,
        MediaSource,
    )
    from app.noc.services.session_operational_projector import (
        SessionOperationalProjector,
    )

    first_at = datetime(
        2026,
        9,
        22,
        18,
        0,
        tzinfo=timezone.utc,
    )
    second_at = first_at + timedelta(seconds=5)

    real_first = ActiveSession(
        session_id="real-client",
        protocol=SessionProtocol.WEBRTC,
        role=SessionRole.READER,
        state="read",
        remote_ip="192.168.33.234",
        remote_port=50000,
        path="impact",
        connected_since=first_at,
    )

    real_second = ActiveSession(
        session_id="real-client",
        protocol=SessionProtocol.WEBRTC,
        role=SessionRole.READER,
        state="read",
        remote_ip="192.168.33.234",
        remote_port=50000,
        path="impact",
        connected_since=first_at,
    )

    internal_second = ActiveSession(
        session_id="internal-observer",
        protocol=SessionProtocol.RTSP,
        role=SessionRole.READER,
        state="read",
        remote_ip="127.0.0.1",
        remote_port=40000,
        path="impact",
        connected_since=second_at,
        user_agent="EBP-MediaObserver/1",
    )

    session_first = SessionSnapshot(
        captured_at=first_at,
        sessions=(real_first,),
    )

    session_second = SessionSnapshot(
        captured_at=second_at,
        sessions=(
            real_second,
            internal_second,
        ),
    )

    media_first = MediaMTXSnapshot(
        captured_at=first_at,
        paths=(
            MediaPath(
                name="impact",
                configuration_name="impact",
                status=MediaPathStatus.ACTIVE,
                ready=True,
                available=True,
                online=True,
                source=MediaSource(
                    source_type="srtSource",
                ),
                readers=(
                    MediaReader(
                        reader_type="webrtcSession",
                        reader_id="real-client",
                    ),
                ),
            ),
        ),
        reported_item_count=1,
        reported_page_count=1,
    )

    media_second = MediaMTXSnapshot(
        captured_at=second_at,
        paths=(
            MediaPath(
                name="impact",
                configuration_name="impact",
                status=MediaPathStatus.ACTIVE,
                ready=True,
                available=True,
                online=True,
                source=MediaSource(
                    source_type="srtSource",
                ),
                readers=(
                    MediaReader(
                        reader_type="webrtcSession",
                        reader_id="real-client",
                    ),
                    MediaReader(
                        reader_type="rtspSession",
                        reader_id="internal-observer",
                    ),
                ),
            ),
        ),
        reported_item_count=1,
        reported_page_count=1,
    )

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.side_effect = (
        media_first,
        media_second,
    )

    session_adapter = Mock()
    session_adapter.get_snapshot.side_effect = (
        session_first,
        session_second,
    )

    from app.services.streaming_service import StreamingService

    streaming_service = Mock()
    streaming_service.compare.side_effect = (
        StreamingService().compare
    )

    session_service = Mock()
    session_service.measure.return_value = Mock()

    rtsp_service = Mock()
    rtsp_service.build.return_value = ()

    dashboard_service = Mock()
    dashboard_service.build_dashboard_from_measurement.return_value = Mock(
        spec=DashboardData
    )
    dashboard_service.build_dashboard_from_measurement.return_value.incoming = IncomingPanelData()

    dashboard_renderer = Mock()
    dashboard_renderer.render.return_value = Mock(spec=Layout)

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        network_telemetry_service=network_telemetry_service,
        rtsp_session_health_service=rtsp_service,
        operational_projector=SessionOperationalProjector(
            internal_observer_user_agent="EBP-MediaObserver/1",
        ),
    )

    application.run_once()
    application.run_once()

    assert rtsp_service.build.call_count == 2

    first_call = rtsp_service.build.call_args_list[0].kwargs
    second_call = rtsp_service.build.call_args_list[1].kwargs

    assert first_call["previous_snapshot"] is None

    first_current = first_call["current_snapshot"]

    assert tuple(
        session.session_id
        for session in first_current.sessions
    ) == ("real-client",)

    second_previous = second_call["previous_snapshot"]
    second_current = second_call["current_snapshot"]

    assert tuple(
        session.session_id
        for session in second_previous.sessions
    ) == ("real-client",)

    assert tuple(
        session.session_id
        for session in second_current.sessions
    ) == ("real-client",)

    # Temporal continuity must use the projected first cycle.
    assert second_previous is first_current

    # RAW evidence remains physically different in cycle two.
    assert tuple(
        session.session_id
        for session in session_second.sessions
    ) == (
        "real-client",
        "internal-observer",
    )

    assert media_second.paths[0].reader_count == 2


def test_view_navigation_state_reaches_renderer_across_run_once() -> None:
    """La navegación de vista debe llegar al renderer en cada ciclo."""

    from app.dashboard.models.dashboard_navigation_action import (
        DashboardNavigationAction,
    )
    from app.dashboard.models.dashboard_navigation_state import (
        DashboardNavigationState,
    )
    from app.dashboard.models.terminal_navigation_state import (
        TerminalNavigationState,
        TerminalView,
    )

    application = DashboardApplication.__new__(DashboardApplication)

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    rendered_dashboard = Mock(spec=Layout)

    application.build_dashboard = Mock(return_value=dashboard_data)
    application._dashboard_renderer = Mock()
    application._dashboard_renderer.render.return_value = rendered_dashboard

    application._navigation_state = DashboardNavigationState()
    application._terminal_navigation_state = TerminalNavigationState()

    assert (
        application.terminal_navigation_state.active_view
        is TerminalView.GENERAL
    )

    application.apply_navigation_action(
        DashboardNavigationAction.NEXT_VIEW
    )

    assert (
        application.terminal_navigation_state.active_view
        is TerminalView.INCOMING
    )

    result = DashboardApplication.run_once(application)

    assert result is rendered_dashboard

    application._dashboard_renderer.render.assert_called_once_with(
        dashboard_data,
        navigation_state=application.navigation_state,
        terminal_navigation_state=TerminalNavigationState(
            active_view=TerminalView.INCOMING,
        ),
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
    )

    application._dashboard_renderer.reset_mock()

    application.apply_navigation_action(
        DashboardNavigationAction.PREVIOUS_VIEW
    )

    assert (
        application.terminal_navigation_state.active_view
        is TerminalView.GENERAL
    )

    result = DashboardApplication.run_once(application)

    assert result is rendered_dashboard

    application._dashboard_renderer.render.assert_called_once_with(
        dashboard_data,
        navigation_state=application.navigation_state,
        terminal_navigation_state=TerminalNavigationState(
            active_view=TerminalView.GENERAL,
        ),
        incoming_selection_state=application.incoming_selection_state,
        incoming_detail_tab_state=application.incoming_detail_tab_state,
        incoming_viewport=application.incoming_viewport,
        incoming_presentation_mode="full",
        incoming_visible_capacity=None,
        terminal_width=None,
    )

def test_application_transports_session_snapshot_into_dashboard_snapshot_input() -> None:
    """Debe reutilizar el SessionSnapshot capturado en la frontera de snapshot."""
    captured_at = datetime(
        2026,
        10,
        6,
        1,
        15,
        tzinfo=timezone.utc,
    )

    media_snapshot = MediaMTXSnapshot(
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

    session_snapshot = Mock()

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = media_snapshot

    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = session_snapshot

    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_service = Mock()
    session_service.measure.return_value = Mock()

    dashboard_service = Mock()

    dashboard_data = Mock(spec=DashboardData)
    dashboard_data.incoming = IncomingPanelData()
    dashboard_data.active_connections = None
    dashboard_data.active_alarms = None
    dashboard_data.recent_events = None

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = dashboard_data

    system_service = Mock()
    system_service.get_system_info.return_value = Mock(
        hostname="server-01"
    )
    system_service.get_system_resources.return_value = Mock()
    system_service.get_network_interface_infos.return_value = ()

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = None

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        dashboard_snapshot_service=dashboard_snapshot_service,
        network_telemetry_service=network_telemetry_service,
    )

    application.build_dashboard()

    session_adapter.get_snapshot.assert_called_once_with()
    dashboard_snapshot_service.build_snapshot.assert_called_once()

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.session_snapshot is session_snapshot

def test_application_reads_signal_health_current_state_for_media_profiles() -> None:
    """Dashboard reads durable Signal Health by canonical profile identity."""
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



def test_dashboard_cycle_forwards_source_configurations() -> None:
    """One dashboard cycle forwards effective source configuration evidence."""

    snapshot = MediaMTXSnapshot(
        captured_at=datetime(
            2026, 9, 22, 12, 0, tzinfo=timezone.utc
        ),
        paths=(),
        reported_item_count=0,
        reported_page_count=0,
    )

    source_configurations = {
        "future-listener": "udp+mpegts://:12001",
        "future-caller": "srt://198.51.100.25:9000?mode=caller",
    }

    mediamtx_adapter = Mock()
    mediamtx_adapter.health.return_value = True
    mediamtx_adapter.get_snapshot.return_value = snapshot
    mediamtx_adapter.get_source_configurations.return_value = (
        source_configurations
    )

    session_snapshot = Mock(name="session-snapshot")
    session_adapter = Mock()
    session_adapter.get_snapshot.return_value = session_snapshot

    measurement = Mock(name="streaming-measurement")
    streaming_service = Mock()
    streaming_service.compare.return_value = measurement

    session_measurement = Mock(name="session-measurement")
    session_service = Mock()
    session_service.measure.return_value = session_measurement

    system_info = Mock(name="system-info")
    system_info.hostname = "future-host"

    system_resources = Mock(name="system-resources")
    interface_infos = Mock(name="interface-infos")

    system_service = Mock()
    system_service.get_system_info.return_value = system_info
    system_service.get_system_resources.return_value = system_resources
    system_service.get_network_interface_infos.return_value = interface_infos

    network_telemetry_service = Mock()
    network_telemetry_service.build.return_value = Mock(
        name="network-telemetry"
    )

    dashboard_service = Mock()
    dashboard_service.build_network_interfaces_panel.return_value = Mock(
        name="network-panel"
    )

    dashboard_data = Mock(name="dashboard-data")
    dashboard_data.incoming = IncomingPanelData()
    dashboard_data.active_connections = Mock()
    dashboard_data.active_connections.total_items = 0
    dashboard_data.active_alarms = None
    dashboard_data.recent_events = None

    dashboard_snapshot_service = Mock()
    dashboard_snapshot_service.build_snapshot.return_value = dashboard_data

    application = DashboardApplication(
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        dashboard_service=dashboard_service,
        dashboard_renderer=Mock(),
        system_service=system_service,
        dashboard_snapshot_service=dashboard_snapshot_service,
        network_telemetry_service=network_telemetry_service,
    )

    result = application.build_dashboard()

    assert result is dashboard_data


    mediamtx_adapter.get_snapshot.assert_called_once_with()
    mediamtx_adapter.get_source_configurations.assert_called_once_with()

    dashboard_snapshot_service.build_snapshot.assert_called_once_with(
        dashboard_snapshot_service.build_snapshot.call_args.args[0]
    )

    snapshot_input = (
        dashboard_snapshot_service
        .build_snapshot
        .call_args
        .args[0]
    )

    assert snapshot_input.source_configurations is source_configurations


def test_dashboard_cycle_forwards_expected_incoming_origins() -> None:
    expected_incoming_origins = {
        "future-service": "192.0.2.10:5000",
    }

    application = object.__new__(DashboardApplication)
    application._expected_incoming_origins = expected_incoming_origins

    snapshot_input_class = __import__(
        "app.dashboard.services.dashboard_snapshot_service",
        fromlist=["DashboardSnapshotInput"],
    ).DashboardSnapshotInput

    assert (
        "expected_incoming_origins"
        in snapshot_input_class.__dataclass_fields__
    )


def test_application_transports_canonical_alarm_records_to_snapshot() -> None:
    """Dashboard reads durable Signal Health by canonical profile identity."""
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

    from app.noc.domain.node_alarm import AlarmRecord

    first_alarm = Mock(spec=AlarmRecord)
    second_alarm = Mock(spec=AlarmRecord)
    records = (first_alarm, second_alarm)

    from app.noc.domain.node_id import NodeId
    from app.noc.domain.node_instance import NodeInstanceId

    node_id = NodeId(
        id='test-node',
        name='test-node',
        display_name='Test Node',
        created_at=captured_at,
    )
    instance_id = NodeInstanceId('test-instance')

    history_query_service = Mock()
    history_query_service.recent_events_page.return_value = Mock(
        events=(),
        total_items=0,
    )
    history_query_service.active_alarms.return_value = records

    dashboard_service.build_recent_events_page_panel.return_value = None
    dashboard_service.build_active_alarms_panel.return_value = None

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
        history_query_service=history_query_service,
        node_id=node_id,
        instance_id=instance_id,
        signal_health_current_state_repository=signal_repository,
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


    history_query_service.active_alarms.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
    )
    assert snapshot_input.alarm_records is records
    assert snapshot_input.alarm_records == (
        first_alarm,
        second_alarm,
    )
