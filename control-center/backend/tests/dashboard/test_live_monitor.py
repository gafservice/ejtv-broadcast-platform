"""Pruebas del punto de entrada del monitor NOC."""

import pytest

from contextlib import ExitStack
from unittest.mock import ANY, Mock, call, patch

from app.dashboard.live_monitor import build_dashboard_application
from app.noc.services.session_operational_projector import INTERNAL_MEDIA_OBSERVER_USER_AGENT


def test_build_dashboard_application_composes_shared_read_dependencies() -> None:
    """El terminal debe leer el NOC compartido sin poseer su runtime."""

    settings = Mock()
    settings.node_network_policy_path = "/tmp/ejtv-01.yaml"
    settings.dynamic_media_enabled = False
    settings.mediamtx_api_url = "http://127.0.0.1:9997"
    settings.mediamtx_api_timeout_seconds = 3.0
    settings.mediamtx_metrics_url = "http://127.0.0.1:9998"
    settings.mediamtx_metrics_timeout_seconds = 4.0

    settings.stream_health_srt_degradation_seconds = 7.5
    settings.stream_health_srt_recovery_seconds = 12.0

    settings.geoip_database_path = (
        "data/geoip/GeoLite2-Country.mmdb"
    )
    settings.noc_history_database_path = (
        "/tmp/noc-history.db"
    )
    settings.noc_evidence_path = (
        "/tmp/noc-evidence"
    )

    api_http_client = Mock()
    metrics_http_client = Mock()

    mediamtx_client = Mock()
    mediamtx_adapter = Mock()

    geoip_service = Mock()
    session_client = Mock()
    session_adapter = Mock()
    session_service = Mock()
    operational_projector = Mock()

    metrics_client = Mock()
    metrics_parser = Mock()
    streaming_health_service = Mock()
    streaming_health_aggregator = Mock()
    rtmp_connection_health_service = Mock()
    rtmp_connection_health_window = Mock()
    rtsp_session_health_service = Mock()
    hls_session_health_service = Mock()
    webrtc_session_health_service = Mock()
    srt_connection_health_stabilizer = Mock()
    streaming_health_stabilizer = Mock()

    system_adapter = Mock()
    system_service = Mock()
    network_telemetry_service = Mock()

    node_id = Mock()
    node_instance_id = Mock()

    history_database = Mock()
    event_history_repository = Mock()
    alarm_history_repository = Mock()
    history_query_service = Mock()
    health_diagnostic_repository = Mock()

    streaming_service = Mock()
    dashboard_service = Mock()
    dashboard_snapshot_service = Mock()
    dashboard_renderer = Mock()
    dashboard_application = Mock()

    with ExitStack() as stack:
        media_profile_loader_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeMediaProfileLoader"
            )
        )
        incoming_origin_loader_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeIncomingOriginLoader"
            )
        )
        signal_current_state_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteSignalHealthCurrentStateRepository"
            )
        )

        media_observation_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteMediaObservationCurrentStateRepository"
            )
        )

        capacity_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.CapacityService"
            )
        )
        capacity_service = capacity_service_class.return_value

        capacity_provider_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemCapacityProvider"
            )
        )
        capacity_provider = capacity_provider_class.return_value

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.get_settings",
                return_value=settings,
            )
        )

        http_client_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HttpClient",
                side_effect=(
                    api_http_client,
                    metrics_http_client,
                ),
            )
        )

        mediamtx_client_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXClient",
                return_value=mediamtx_client,
            )
        )

        mediamtx_adapter_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXAdapter",
                return_value=mediamtx_adapter,
            )
        )

        geoip_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.GeoIPService",
                return_value=geoip_service,
            )
        )

        session_client_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionClient",
                return_value=session_client,
            )
        )

        session_adapter_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionAdapter",
                return_value=session_adapter,
            )
        )

        session_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SessionService",
                return_value=session_service,
            )
        )

        operational_projector_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SessionOperationalProjector",
                return_value=operational_projector,
            )
        )

        metrics_client_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsClient",
                return_value=metrics_client,
            )
        )

        metrics_parser_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsParser",
                return_value=metrics_parser,
            )
        )

        streaming_health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthService",
                return_value=streaming_health_service,
            )
        )

        streaming_health_aggregator_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthAggregator",
                return_value=streaming_health_aggregator,
            )
        )

        rtmp_connection_health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.RTMPConnectionHealthService",
                return_value=rtmp_connection_health_service,
            )
        )


        rtmp_connection_health_window_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.RTMPConnectionHealthWindow",
                return_value=rtmp_connection_health_window,
            )
        )

        rtsp_session_health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.RTSPSessionHealthService",
                return_value=rtsp_session_health_service,
            )
        )

        hls_session_health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HLSSessionHealthService",
                return_value=hls_session_health_service,
            )
        )

        webrtc_session_health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.WebRTCSessionHealthService",
                return_value=webrtc_session_health_service,
            )
        )

        srt_connection_health_stabilizer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SRTConnectionHealthStabilizer",
                return_value=srt_connection_health_stabilizer,
            )
        )

        streaming_health_stabilizer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthStabilizer",
                return_value=streaming_health_stabilizer,
            )
        )

        system_adapter_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.LinuxSystemAdapter",
                return_value=system_adapter,
            )
        )

        system_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemService",
                return_value=system_service,
            )
        )

        network_telemetry_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NetworkTelemetryService",
                return_value=network_telemetry_service,
            )
        )

        node_id_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeId",
            )
        )
        node_id_class.create.return_value = node_id

        node_instance_id_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeInstanceId",
                return_value=node_instance_id,
            )
        )

        history_database_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteHistoryDatabase",
                return_value=history_database,
            )
        )

        event_history_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteEventHistoryRepository",
                return_value=event_history_repository,
            )
        )

        alarm_history_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteAlarmHistoryRepository",
                return_value=alarm_history_repository,
            )
        )

        history_query_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HistoryQueryService",
                return_value=history_query_service,
            )
        )

        health_diagnostic_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteNodeHealthDiagnosticRepository",
                return_value=health_diagnostic_repository,
            )
        )

        streaming_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingService",
                return_value=streaming_service,
            )
        )

        dashboard_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardService",
                return_value=dashboard_service,
            )
        )

        dashboard_snapshot_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardSnapshotService",
                return_value=dashboard_snapshot_service,
            )
        )

        dashboard_renderer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardRenderer",
                return_value=dashboard_renderer,
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.InMemoryNodeRepository",
            )
        )
        node_registry_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeRegistry",
            )
        )
        node_registry = node_registry_class.return_value

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.bootstrap_noc_runtime",
            )
        )
        evidence_writer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.JsonlEvidenceWriter",
            )
        )
        evidence_writer = evidence_writer_class.return_value
        event_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.EventService",
            )
        )
        event_service = event_service_class.return_value

        alarm_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.AlarmService",
            )
        )
        alarm_service = alarm_service_class.return_value

        stream_alarm_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionAlarmService",
            )
        )
        stream_alarm_service = (
            stream_alarm_service_class.return_value
        )

        transition_detector_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionDetector",
            )
        )
        transition_detector = (
            transition_detector_class.return_value
        )

        stream_event_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionEventService",
            )
        )
        stream_event_service = (
            stream_event_service_class.return_value
        )

        metric_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MetricService",
            )
        )
        metric_service = metric_service_class.return_value

        health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HealthService",
            )
        )
        health_service = health_service_class.return_value

        snapshot_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SnapshotService",
            )
        )
        snapshot_service = snapshot_service_class.return_value

        telemetry_refresh_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.TelemetryRefreshService",
            )
        )
        telemetry_refresh_service = (
            telemetry_refresh_service_class.return_value
        )

        noc_capacity_initializer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NocCapacityInitializer",
            )
        )
        noc_capacity_initializer = (
            noc_capacity_initializer_class.return_value
        )

        noc_snapshot_projection_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NocSnapshotProjection",
            )
        )
        noc_snapshot_projection = (
            noc_snapshot_projection_class.return_value
        )

        dashboard_application_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardApplication",
                return_value=dashboard_application,
            )
        )

        result = build_dashboard_application()

    assert result is dashboard_application

    application_kwargs = dashboard_application_class.call_args.kwargs

    acquisition = application_kwargs['metrics_acquisition_service']
    producer = application_kwargs['transport_quality_producer']

    from app.services.mediamtx_metrics_acquisition_service import (
        MediaMTXMetricsAcquisitionService,
    )
    from app.services.transport_quality_producer import (
        TransportQualityProducer,
    )

    assert isinstance(acquisition, MediaMTXMetricsAcquisitionService)
    assert acquisition._metrics_client is metrics_client
    assert acquisition._metrics_parser is metrics_parser
    assert isinstance(producer, TransportQualityProducer)


    assert http_client_class.call_args_list == [
        call(
            base_url="http://127.0.0.1:9997",
            timeout=3.0,
        ),
        call(
            base_url="http://127.0.0.1:9998",
            timeout=4.0,
            default_headers={
                "Accept": "text/plain",
            },
        ),
    ]

    mediamtx_client_class.assert_called_once_with(
        api_http_client
    )
    mediamtx_adapter_class.assert_called_once_with(
        mediamtx_client
    )

    geoip_service_class.assert_called_once_with(
        "data/geoip/GeoLite2-Country.mmdb"
    )
    session_client_class.assert_called_once_with(
        api_http_client
    )
    session_adapter_class.assert_called_once_with(
        session_client,
        geoip_service,
    )
    session_service_class.assert_called_once_with()

    operational_projector_class.assert_called_once_with(
        internal_observer_user_agent=(
            INTERNAL_MEDIA_OBSERVER_USER_AGENT
        ),
    )

    metrics_client_class.assert_called_once_with(
        metrics_http_client
    )
    metrics_parser_class.assert_called_once_with()
    streaming_health_service_class.assert_called_once_with()
    streaming_health_aggregator_class.assert_called_once_with()
    rtmp_connection_health_service_class.assert_called_once_with()
    rtmp_connection_health_window_class.assert_called_once_with(
        window_seconds=5.0
    )
    rtsp_session_health_service_class.assert_called_once_with()
    hls_session_health_service_class.assert_called_once_with()
    webrtc_session_health_service_class.assert_called_once_with()

    srt_connection_health_stabilizer_class.assert_called_once_with(
        degradation_seconds=7.5,
        recovery_seconds=12.0,
    )
    streaming_health_stabilizer_class.assert_called_once_with(
        connection_stabilizer=srt_connection_health_stabilizer,
    )

    transition_detector_class.assert_called_once_with()

    system_adapter_class.assert_called_once_with()
    system_service_class.assert_called_once_with(
        system_adapter
    )
    network_telemetry_service_class.assert_called_once_with()

    node_id_class.create.assert_called_once_with(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )
    node_instance_id_class.assert_called_once_with(
        "streaming-primary"
    )

    history_database_class.assert_called_once_with(
        "/tmp/noc-history.db"
    )
    event_history_repository_class.assert_called_once_with(
        history_database
    )
    alarm_history_repository_class.assert_called_once_with(
        history_database
    )
    history_query_service_class.assert_called_once_with(
        event_repository=event_history_repository,
        alarm_repository=alarm_history_repository,
    )
    health_diagnostic_repository_class.assert_called_once_with(
        history_database
    )

    streaming_service_class.assert_called_once_with()
    dashboard_service_class.assert_called_once_with()
    dashboard_snapshot_service_class.assert_called_once_with(
        dashboard_service
    )
    dashboard_renderer_class.assert_called_once_with()

    alarm_service_class.assert_called_once_with(
        node_registry,
        history_repository=alarm_history_repository,
        evidence_writer=evidence_writer,
    )

    stream_alarm_service_class.assert_called_once_with(
        alarm_service=alarm_service
    )

    metric_service_class.assert_called_once_with(
        node_registry
    )

    health_service_class.assert_called_once_with(
        node_registry
    )

    snapshot_service_class.assert_called_once_with(
        node_registry
    )

    telemetry_refresh_service_class.assert_called_once_with(
        system_service=system_service,
        metric_service=metric_service,
        health_service=health_service,
    )

    noc_capacity_initializer_class.assert_called_once_with(
        capacity_provider=capacity_provider,
        capacity_service=capacity_service,
        node_id=node_id,
        instance_id=node_instance_id,
    )

    noc_snapshot_projection_class.assert_called_once_with(
        telemetry_refresh_service=telemetry_refresh_service,
        snapshot_service=snapshot_service,
        node_id=node_id,
        instance_id=node_instance_id,
    )

    dashboard_application_class.assert_called_once_with(
        noc_capacity_initializer=noc_capacity_initializer,
        noc_snapshot_projection=noc_snapshot_projection,
        mediamtx_adapter=mediamtx_adapter,
        session_adapter=session_adapter,
        streaming_service=streaming_service,
        session_service=session_service,
        operational_projector=operational_projector,
        dashboard_service=dashboard_service,
        dashboard_renderer=dashboard_renderer,
        system_service=system_service,
        metrics_client=metrics_client,
        metrics_parser=metrics_parser,
        metrics_acquisition_service=ANY,
        transport_quality_producer=ANY,
        streaming_health_service=streaming_health_service,
        streaming_health_aggregator=streaming_health_aggregator,
        rtmp_connection_health_service=rtmp_connection_health_service,
        rtmp_connection_health_window=rtmp_connection_health_window,
        rtsp_session_health_service=rtsp_session_health_service,
        hls_session_health_service=hls_session_health_service,
        webrtc_session_health_service=webrtc_session_health_service,
        streaming_health_stabilizer=streaming_health_stabilizer,
        streaming_health_transition_detector=transition_detector,
        dashboard_snapshot_service=dashboard_snapshot_service,
        health_diagnostic_repository=health_diagnostic_repository,
        streaming_health_transition_event_service=(
            stream_event_service
        ),
        streaming_health_transition_alarm_service=(
            stream_alarm_service
        ),
        history_query_service=history_query_service,
        node_id=node_id,
        instance_id=node_instance_id,
        media_profiles=(media_profile_loader_class.return_value.load.return_value),
        expected_incoming_origins=(
            incoming_origin_loader_class.return_value.load.return_value
        ),
        signal_health_current_state_repository=(
            signal_current_state_repository_class.return_value
        ),
            media_observation_current_state_repository=(
                media_observation_repository_class.return_value
            ),
        dynamic_media_current_state_repository=None,
    )


def test_build_dashboard_application_disables_temporal_health_without_policy() -> None:
    """Sin política temporal, el monitor conserva Health instantáneo."""

    settings = Mock()
    settings.node_network_policy_path = "/tmp/ejtv-01.yaml"
    settings.mediamtx_api_url = "http://127.0.0.1:9997"
    settings.mediamtx_api_timeout_seconds = 3.0
    settings.mediamtx_metrics_url = "http://127.0.0.1:9998"
    settings.mediamtx_metrics_timeout_seconds = 4.0

    settings.stream_health_srt_degradation_seconds = None
    settings.stream_health_srt_recovery_seconds = None

    settings.geoip_database_path = (
        "data/geoip/GeoLite2-Country.mmdb"
    )
    settings.noc_history_database_path = (
        "/tmp/noc-history.db"
    )
    settings.noc_evidence_path = (
        "/tmp/noc-evidence"
    )

    dashboard_application = Mock()

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeMediaProfileLoader"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeIncomingOriginLoader"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteSignalHealthCurrentStateRepository"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteMediaObservationCurrentStateRepository"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.CapacityService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemCapacityProvider"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.get_settings",
                return_value=settings,
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HttpClient",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXClient",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXAdapter",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.GeoIPService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionClient",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionAdapter",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SessionService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsClient",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsParser",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthService",
            )
        )

        srt_connection_health_stabilizer_class = (
            stack.enter_context(
                patch(
                    "app.dashboard.live_monitor."
                    "SRTConnectionHealthStabilizer",
                )
            )
        )

        streaming_health_stabilizer_class = (
            stack.enter_context(
                patch(
                    "app.dashboard.live_monitor."
                    "StreamingHealthStabilizer",
                )
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.LinuxSystemAdapter",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NetworkTelemetryService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeId",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeInstanceId",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteHistoryDatabase",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteEventHistoryRepository",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteAlarmHistoryRepository",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HistoryQueryService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteNodeHealthDiagnosticRepository",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardSnapshotService",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardRenderer",
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.InMemoryNodeRepository",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeRegistry",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.bootstrap_noc_runtime",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.JsonlEvidenceWriter",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.EventService",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.AlarmService",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionAlarmService",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionEventService",
            )
        )

        metric_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MetricService",
            )
        )
        metric_service = metric_service_class.return_value

        health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HealthService",
            )
        )
        health_service = health_service_class.return_value

        snapshot_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SnapshotService",
            )
        )
        snapshot_service = snapshot_service_class.return_value

        telemetry_refresh_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.TelemetryRefreshService",
            )
        )
        telemetry_refresh_service = (
            telemetry_refresh_service_class.return_value
        )

        noc_snapshot_projection_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NocSnapshotProjection",
            )
        )
        noc_snapshot_projection = (
            noc_snapshot_projection_class.return_value
        )

        dashboard_application_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardApplication",
                return_value=dashboard_application,
            )
        )

        result = build_dashboard_application()

    assert result is dashboard_application

    srt_connection_health_stabilizer_class.assert_not_called()
    streaming_health_stabilizer_class.assert_not_called()

    dashboard_application_class.assert_called_once()

    _, kwargs = dashboard_application_class.call_args

    assert kwargs["streaming_health_stabilizer"] is None


def test_build_dashboard_application_composes_stream_health_event_runtime() -> None:
    """Block 4 debe conectar Stream Health Events al runtime real del terminal."""

    settings = Mock()
    settings.node_network_policy_path = "/tmp/ejtv-01.yaml"
    settings.mediamtx_api_url = "http://127.0.0.1:9997"
    settings.mediamtx_api_timeout_seconds = 3.0
    settings.mediamtx_metrics_url = "http://127.0.0.1:9998"
    settings.mediamtx_metrics_timeout_seconds = 4.0

    settings.stream_health_srt_degradation_seconds = None
    settings.stream_health_srt_recovery_seconds = None

    settings.geoip_database_path = (
        "data/geoip/GeoLite2-Country.mmdb"
    )
    settings.noc_history_database_path = (
        "/tmp/block4-noc-history.db"
    )
    settings.noc_evidence_path = (
        "/tmp/block4-noc-evidence"
    )

    dashboard_application = Mock()

    node_repository = Mock()
    node_registry = Mock()
    bootstrap_result = Mock()

    evidence_writer = Mock()
    event_service = Mock()
    stream_event_service = Mock()

    event_history_repository = Mock()

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeMediaProfileLoader"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "NodeIncomingOriginLoader"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteSignalHealthCurrentStateRepository"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.CapacityService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemCapacityProvider"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.get_settings",
                return_value=settings,
            )
        )

        # Existing unrelated composition is isolated.
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HttpClient"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXClient"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXAdapter"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.GeoIPService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionClient"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXSessionAdapter"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SessionService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsClient"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MediaMTXMetricsParser"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.LinuxSystemAdapter"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SystemService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NetworkTelemetryService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeId"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeInstanceId"
            )
        )

        history_database_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteHistoryDatabase"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteMediaObservationCurrentStateRepository"
            )
        )

        history_database = Mock()
        history_database_class.return_value = history_database

        event_history_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteEventHistoryRepository",
                return_value=event_history_repository,
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteAlarmHistoryRepository"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HistoryQueryService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteNodeHealthDiagnosticRepository"
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardSnapshotService"
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardRenderer"
            )
        )

        node_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.InMemoryNodeRepository",
                return_value=node_repository,
            )
        )

        node_registry_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NodeRegistry",
                return_value=node_registry,
            )
        )

        bootstrap = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.bootstrap_noc_runtime",
                return_value=bootstrap_result,
            )
        )

        evidence_writer_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.JsonlEvidenceWriter",
                return_value=evidence_writer,
            )
        )

        event_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.EventService",
                return_value=event_service,
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.AlarmService",
            )
        )
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "StreamingHealthTransitionAlarmService",
            )
        )

        stream_event_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthTransitionEventService",
                return_value=stream_event_service,
            )
        )

        transition_detector_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.StreamingHealthTransitionDetector"
            )
        )
        transition_detector = transition_detector_class.return_value

        metric_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.MetricService",
            )
        )
        metric_service = metric_service_class.return_value

        health_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.HealthService",
            )
        )
        health_service = health_service_class.return_value

        snapshot_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SnapshotService",
            )
        )
        snapshot_service = snapshot_service_class.return_value

        telemetry_refresh_service_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.TelemetryRefreshService",
            )
        )
        telemetry_refresh_service = (
            telemetry_refresh_service_class.return_value
        )

        noc_snapshot_projection_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.NocSnapshotProjection",
            )
        )
        noc_snapshot_projection = (
            noc_snapshot_projection_class.return_value
        )

        dashboard_application_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardApplication",
                return_value=dashboard_application,
            )
        )

        result = build_dashboard_application()

    assert result is dashboard_application

    node_repository_class.assert_called_once_with()
    node_registry_class.assert_called_once_with(
        node_repository
    )
    bootstrap.assert_called_once_with(
        node_registry
    )

    evidence_writer_class.assert_called_once_with(
        "/tmp/block4-noc-evidence"
    )

    event_history_repository_class.assert_called_once_with(
        history_database
    )

    event_service_class.assert_called_once_with(
        node_registry,
        history_repository=event_history_repository,
        evidence_writer=evidence_writer,
    )

    stream_event_service_class.assert_called_once_with(
        event_service=event_service
    )

    transition_detector_class.assert_called_once_with()

    _, kwargs = dashboard_application_class.call_args

    assert (
        kwargs["streaming_health_transition_detector"]
        is transition_detector
    )

    assert (
        kwargs["streaming_health_transition_event_service"]
        is stream_event_service
    )


def test_build_dashboard_application_uses_canonical_operational_projector(
    monkeypatch,
) -> None:
    """Dashboard composition must use the canonical observer identity."""
    from unittest.mock import Mock

    from app.dashboard import live_monitor

    projector = Mock()

    projector_class = Mock(return_value=projector)

    monkeypatch.setattr(
        live_monitor,
        "SessionOperationalProjector",
        projector_class,
    )

    application = live_monitor.build_dashboard_application()

    projector_class.assert_called_once_with(
        internal_observer_user_agent=(
            live_monitor.INTERNAL_MEDIA_OBSERVER_USER_AGENT
        ),
    )

    assert application._operational_projector is projector


@pytest.mark.parametrize("dynamic_enabled", [False, True])
def test_build_dashboard_application_wires_signal_health_current_state_reader(
    monkeypatch,
    dynamic_enabled,
) -> None:
    """Dashboard reader uses canonical profiles and shared Signal state storage."""

    from pathlib import Path
    from contextlib import ExitStack
    from types import SimpleNamespace
    from unittest.mock import Mock, patch

    from app.dashboard import live_monitor

    profile = SimpleNamespace(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    )
    media_profiles = (profile,)

    settings = Mock()
    settings.mediamtx_api_url = "http://127.0.0.1:9997"
    settings.mediamtx_api_timeout_seconds = 5.0
    settings.mediamtx_metrics_url = "http://127.0.0.1:9998"
    settings.mediamtx_metrics_timeout_seconds = 5.0
    settings.geoip_database_path = "data/geoip/GeoLite2-Country.mmdb"
    settings.noc_history_database_path = "/tmp/noc-history.db"
    settings.noc_evidence_path = "/tmp/noc-evidence"
    settings.stream_health_srt_degradation_seconds = 10.0
    settings.stream_health_srt_recovery_seconds = 5.0
    settings.node_network_policy_path = "/tmp/ejtv-01.yaml"
    settings.dynamic_media_enabled = dynamic_enabled
    settings.dynamic_media_database_path = "/tmp/ebp-dynamic-test.db"

    history_database = Mock(name="history_database")
    signal_repository = Mock(name="signal_repository")
    application = Mock(name="dashboard_application")
    dynamic_repository = Mock(name="dynamic_repository")

    loader_instance = Mock(name="media_profile_loader")
    loader_instance.load.return_value = media_profiles

    loader_class = Mock(
        name="NodeMediaProfileLoader",
        return_value=loader_instance,
    )

    signal_repository_class = Mock(
        name="SQLiteSignalHealthCurrentStateRepository",
        return_value=signal_repository,
    )

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "app.dashboard.live_monitor.get_settings",
                return_value=settings,
            )
        )

        for dependency in (
            "CapacityService",
            "SystemCapacityProvider",
            "HttpClient",
            "MediaMTXClient",
            "MediaMTXAdapter",
            "GeoIPService",
            "MediaMTXSessionClient",
            "MediaMTXSessionAdapter",
            "SessionService",
            "SessionOperationalProjector",
            "MediaMTXMetricsClient",
            "MediaMTXMetricsParser",
            "StreamingHealthService",
            "StreamingHealthAggregator",
            "RTMPConnectionHealthService",
            "RTMPConnectionHealthWindow",
            "RTSPSessionHealthService",
            "HLSSessionHealthService",
            "WebRTCSessionHealthService",
            "SRTConnectionHealthStabilizer",
            "StreamingHealthStabilizer",
            "LinuxSystemAdapter",
            "SystemService",
            "NetworkTelemetryService",
            "NodeId",
            "NodeInstanceId",
            "SQLiteEventHistoryRepository",
            "SQLiteAlarmHistoryRepository",
            "HistoryQueryService",
            "SQLiteNodeHealthDiagnosticRepository",
            "StreamingService",
            "DashboardService",
            "DashboardSnapshotService",
            "DashboardRenderer",
            "InMemoryNodeRepository",
            "NodeRegistry",
            "bootstrap_noc_runtime",
            "JsonlEvidenceWriter",
            "EventService",
            "AlarmService",
            "StreamingHealthTransitionAlarmService",
            "StreamingHealthTransitionEventService",
            "MetricService",
            "HealthService",
            "SnapshotService",
            "TelemetryRefreshService",
            "NocSnapshotProjection",
        ):
            stack.enter_context(
                patch(
                    "app.dashboard.live_monitor." + dependency
                )
            )

        history_database_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.SQLiteHistoryDatabase",
                return_value=history_database,
            )
        )

        stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteMediaObservationCurrentStateRepository"
            )
        )

        dynamic_repository_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor."
                "SQLiteDynamicMediaCurrentStateRepository",
                return_value=dynamic_repository,
            )
        )

        application_class = stack.enter_context(
            patch(
                "app.dashboard.live_monitor.DashboardApplication",
                return_value=application,
            )
        )

        monkeypatch.setattr(
            live_monitor,
            "NodeMediaProfileLoader",
            loader_class,
            raising=False,
        )

        monkeypatch.setattr(
            live_monitor,
            "NodeIncomingOriginLoader",
            Mock(),
            raising=False,
        )

        monkeypatch.setattr(
            live_monitor,
            "SQLiteSignalHealthCurrentStateRepository",
            signal_repository_class,
            raising=False,
        )

        result = live_monitor.build_dashboard_application()

    assert result is application

    dynamic_argument = application_class.call_args.kwargs[
        "dynamic_media_current_state_repository"
    ]

    if dynamic_enabled:
        dynamic_repository_class.assert_called_once_with(
            database_path=Path(
                settings.dynamic_media_database_path
            )
        )
        assert dynamic_argument is dynamic_repository
    else:
        dynamic_repository_class.assert_not_called()
        assert dynamic_argument is None

    history_database_class.assert_called_once_with(
        settings.noc_history_database_path
    )

    loader_class.assert_called_once_with()

    loader_instance.load.assert_called_once_with(
        settings.node_network_policy_path
    )

    signal_repository_class.assert_called_once_with(
        history_database
    )

    call_kwargs = application_class.call_args.kwargs

    assert call_kwargs["media_profiles"] is media_profiles
    assert (
        call_kwargs["signal_health_current_state_repository"]
        is signal_repository
    )


def test_build_dashboard_application_wires_expected_incoming_origins(
    monkeypatch,
) -> None:
    from pathlib import Path

    import app.dashboard.live_monitor as live_monitor

    loader_instance = Mock()
    loader_instance.load.return_value = {
        "future-service": "192.0.2.10:5000",
    }

    loader_class = Mock(
        name="NodeIncomingOriginLoader",
        return_value=loader_instance,
    )

    monkeypatch.setattr(
        live_monitor,
        "NodeIncomingOriginLoader",
        loader_class,
        raising=False,
    )

    captured_kwargs = {}

    original_application_class = live_monitor.DashboardApplication

    class CapturingDashboardApplication(original_application_class):
        def __init__(self, *args, **kwargs):
            captured_kwargs.update(kwargs)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(
        live_monitor,
        "DashboardApplication",
        CapturingDashboardApplication,
    )

    application = live_monitor.build_dashboard_application()

    loader_class.assert_called_once_with()
    loader_instance.load.assert_called_once_with(
        Path(live_monitor.get_settings().node_network_policy_path)
    )

    assert (
        captured_kwargs["expected_incoming_origins"]
        is loader_instance.load.return_value
    )

    assert (
        application._expected_incoming_origins
        is loader_instance.load.return_value
    )
