"""Punto de entrada del monitor NOC."""

from __future__ import annotations

from app.services.mediamtx_metrics_acquisition_service import MediaMTXMetricsAcquisitionService
from app.services.transport_quality_producer import TransportQualityProducer

from pathlib import Path

from app.adapters.linux.linux_system_adapter import LinuxSystemAdapter
from app.adapters.mediamtx.adapter import MediaMTXAdapter
from app.adapters.mediamtx.client import MediaMTXClient
from app.adapters.mediamtx.metrics_client import MediaMTXMetricsClient
from app.adapters.mediamtx.metrics_parser import MediaMTXMetricsParser
from app.adapters.mediamtx.session_adapter import MediaMTXSessionAdapter
from app.adapters.mediamtx.session_client import MediaMTXSessionClient
from app.core.config import get_settings
from app.core.http import HttpClient
from app.dashboard.application import (
    DashboardApplication,
    NocCapacityInitializer,
    NocSnapshotProjection,
)
from app.domain.streaming.aggregation import StreamingHealthAggregator
from app.dashboard.renderers.dashboard_renderer import DashboardRenderer
from app.dashboard.services.dashboard_service import DashboardService
from app.dashboard.services.dashboard_snapshot_service import (
    DashboardSnapshotService,
)
from app.services.network_telemetry_service import (
    NetworkTelemetryService,
)
from app.services.session_service import SessionService
from app.services.rtmp_connection_health_service import RTMPConnectionHealthService
from app.services.rtmp_connection_health_window import (
    RTMPConnectionHealthWindow,
)
from app.services.rtsp_session_health_service import RTSPSessionHealthService
from app.services.hls_session_health_service import HLSSessionHealthService
from app.services.webrtc_session_health_service import WebRTCSessionHealthService
from app.services.streaming_health_service import StreamingHealthService
from app.services.srt_connection_health_stabilizer import (
    SRTConnectionHealthStabilizer,
)
from app.services.streaming_health_stabilizer import (
    StreamingHealthStabilizer,
)
from app.services.streaming_health_transition_detector import (
    StreamingHealthTransitionDetector,
)
from app.services.streaming_health_transition_event_service import (
    StreamingHealthTransitionEventService,
)
from app.services.streaming_health_transition_alarm_service import (
    StreamingHealthTransitionAlarmService,
)
from app.services.streaming_service import StreamingService
from app.services.system_service import SystemService
from app.services.geoip_service import GeoIPService

from app.noc.bootstrap import (
    DEFAULT_INSTANCE_ID,
    DEFAULT_NODE_DISPLAY_NAME,
    DEFAULT_NODE_ID,
    DEFAULT_NODE_NAME,
    bootstrap_noc_runtime,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.infrastructure.memory_repository import (
    InMemoryNodeRepository,
)
from app.noc.registry.registry import NodeRegistry
from app.noc.history.jsonl_evidence_writer import (
    JsonlEvidenceWriter,
)
from app.noc.services.event_service import EventService
from app.noc.services.alarm_service import AlarmService
from app.noc.history.sqlite_alarm_repository import (
    SQLiteAlarmHistoryRepository,
)
from app.noc.current_state.sqlite_media_observation_current_state_repository import SQLiteMediaObservationCurrentStateRepository
from app.noc.current_state.sqlite_signal_health_current_state_repository import (
    SQLiteSignalHealthCurrentStateRepository,
)
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
)
from app.noc.history.sqlite_database import (
    SQLiteHistoryDatabase,
)
from app.noc.infrastructure.node_media_profile_loader import (
    NodeMediaProfileLoader,
)
from app.noc.infrastructure.node_incoming_origin_loader import (
    NodeIncomingOriginLoader,
)
from app.noc.history.sqlite_event_repository import (
    SQLiteEventHistoryRepository,
)
from app.noc.current_state.sqlite_node_health_diagnostic_repository import (
    SQLiteNodeHealthDiagnosticRepository,
)
from app.noc.services.history_query_service import (
    HistoryQueryService,
)
from app.noc.services.capacity_service import CapacityService
from app.noc.services.metric_service import MetricService
from app.noc.services.health_service import HealthService
from app.noc.services.snapshot_service import SnapshotService
from app.noc.runtime.telemetry_refresh import TelemetryRefreshService
from app.noc.infrastructure.system_capacity_provider import SystemCapacityProvider
from app.noc.services.session_operational_projector import (
    INTERNAL_MEDIA_OBSERVER_USER_AGENT,
    SessionOperationalProjector,
)


def build_dashboard_application() -> DashboardApplication:
    """Construye el runtime completo del monitor NOC."""

    settings = get_settings()

    api_http_client = HttpClient(
        base_url=settings.mediamtx_api_url,
        timeout=settings.mediamtx_api_timeout_seconds,
    )

    #
    # Streaming
    #
    mediamtx_client = MediaMTXClient(api_http_client)
    mediamtx_adapter = MediaMTXAdapter(mediamtx_client)

    #
    # Active Sessions
    #
    geoip_service = GeoIPService(
        settings.geoip_database_path
    )

    session_client = MediaMTXSessionClient(api_http_client)
    session_adapter = MediaMTXSessionAdapter(
        session_client,
        geoip_service,
    )
    session_service = SessionService()

    operational_projector = SessionOperationalProjector(
        internal_observer_user_agent=INTERNAL_MEDIA_OBSERVER_USER_AGENT,
    )

    #
    # Prometheus Metrics
    #
    metrics_http_client = HttpClient(
        base_url=settings.mediamtx_metrics_url,
        timeout=settings.mediamtx_metrics_timeout_seconds,
        default_headers={
            "Accept": "text/plain",
        },
    )

    metrics_client = MediaMTXMetricsClient(
        metrics_http_client
    )

    metrics_parser = MediaMTXMetricsParser()

    metrics_acquisition_service = (
        MediaMTXMetricsAcquisitionService(
            metrics_client,
            metrics_parser,
        )
    )

    transport_quality_producer = TransportQualityProducer()
    streaming_health_service = StreamingHealthService()
    streaming_health_aggregator = StreamingHealthAggregator()
    rtmp_connection_health_service = RTMPConnectionHealthService()
    rtmp_connection_health_window = RTMPConnectionHealthWindow(
        window_seconds=5.0
    )
    rtsp_session_health_service = RTSPSessionHealthService()
    hls_session_health_service = HLSSessionHealthService()
    webrtc_session_health_service = WebRTCSessionHealthService()
    streaming_health_transition_detector = (
        StreamingHealthTransitionDetector()
    )

    streaming_health_stabilizer = None

    if (
        settings.stream_health_srt_degradation_seconds
        is not None
        and settings.stream_health_srt_recovery_seconds
        is not None
    ):
        srt_connection_health_stabilizer = (
            SRTConnectionHealthStabilizer(
                degradation_seconds=(
                    settings.stream_health_srt_degradation_seconds
                ),
                recovery_seconds=(
                    settings.stream_health_srt_recovery_seconds
                ),
            )
        )

        streaming_health_stabilizer = StreamingHealthStabilizer(
            connection_stabilizer=(
                srt_connection_health_stabilizer
            ),
        )

    #
    # System
    #
    system_adapter = LinuxSystemAdapter()
    system_service = SystemService(system_adapter)
    network_telemetry_service = NetworkTelemetryService()

    #
    # Shared NOC Read Model
    #

    node_id = NodeId.create(
        id=DEFAULT_NODE_ID,
        name=DEFAULT_NODE_NAME,
        display_name=DEFAULT_NODE_DISPLAY_NAME,
    )

    node_instance_id = NodeInstanceId(
        DEFAULT_INSTANCE_ID
    )

    node_repository = InMemoryNodeRepository()
    node_registry = NodeRegistry(
        node_repository
    )

    bootstrap_noc_runtime(
        node_registry
    )

    history_database = SQLiteHistoryDatabase(
        settings.noc_history_database_path
    )

    media_profiles = NodeMediaProfileLoader().load(
        settings.node_network_policy_path
    )
    expected_incoming_origins = NodeIncomingOriginLoader().load(
        Path(settings.node_network_policy_path)
    )
    signal_health_current_state_repository = (
        SQLiteSignalHealthCurrentStateRepository(
            history_database
        )
    )

    media_observation_current_state_repository = (
        SQLiteMediaObservationCurrentStateRepository(
            history_database
        )
    )

    event_history_repository = (
        SQLiteEventHistoryRepository(
            history_database
        )
    )

    evidence_writer = JsonlEvidenceWriter(
        settings.noc_evidence_path
    )

    event_service = EventService(
        node_registry,
        history_repository=event_history_repository,
        evidence_writer=evidence_writer,
    )

    streaming_health_transition_event_service = (
        StreamingHealthTransitionEventService(
            event_service=event_service
        )
    )

    alarm_history_repository = (
        SQLiteAlarmHistoryRepository(
            history_database
        )
    )

    alarm_service = AlarmService(
        node_registry,
        history_repository=alarm_history_repository,
        evidence_writer=evidence_writer,
    )

    streaming_health_transition_alarm_service = (
        StreamingHealthTransitionAlarmService(
            alarm_service=alarm_service
        )
    )

    history_query_service = HistoryQueryService(
        event_repository=event_history_repository,
        alarm_repository=alarm_history_repository,
    )

    health_diagnostic_repository = (
        SQLiteNodeHealthDiagnosticRepository(
            history_database
        )
    )

    #
    # Dashboard
    #
    streaming_service = StreamingService()
    dashboard_service = DashboardService(
        signal_health_freshness_max_age_seconds=(
            settings.signal_health_freshness_max_age_seconds
        ),
    )
    dashboard_snapshot_service = DashboardSnapshotService(
        dashboard_service
    )
    dashboard_renderer = DashboardRenderer()

    capacity_service = CapacityService(
        node_registry
    )

    capacity_provider = SystemCapacityProvider()

    metric_service = MetricService(
        node_registry
    )

    health_service = HealthService(
        node_registry
    )

    snapshot_service = SnapshotService(
        node_registry
    )

    telemetry_refresh_service = TelemetryRefreshService(
        system_service=system_service,
        metric_service=metric_service,
        health_service=health_service,
    )

    noc_capacity_initializer = NocCapacityInitializer(
        capacity_provider=capacity_provider,
        capacity_service=capacity_service,
        node_id=node_id,
        instance_id=node_instance_id,
    )

    noc_snapshot_projection = NocSnapshotProjection(
        telemetry_refresh_service=telemetry_refresh_service,
        snapshot_service=snapshot_service,
        node_id=node_id,
        instance_id=node_instance_id,
    )

    dynamic_media_current_state_repository = (
        SQLiteDynamicMediaCurrentStateRepository(
            database_path=Path(
                settings.dynamic_media_database_path
            )
        )
        if settings.dynamic_media_enabled is True
        else None
    )

    return DashboardApplication(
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
        metrics_acquisition_service=metrics_acquisition_service,
        transport_quality_producer=transport_quality_producer,
        streaming_health_service=streaming_health_service,
        streaming_health_aggregator=streaming_health_aggregator,
        rtmp_connection_health_service=rtmp_connection_health_service,
        rtmp_connection_health_window=rtmp_connection_health_window,
        rtsp_session_health_service=rtsp_session_health_service,
        hls_session_health_service=hls_session_health_service,
        webrtc_session_health_service=webrtc_session_health_service,
        streaming_health_stabilizer=streaming_health_stabilizer,
        streaming_health_transition_detector=(
            streaming_health_transition_detector
        ),
        dashboard_snapshot_service=dashboard_snapshot_service,
        health_diagnostic_repository=health_diagnostic_repository,
        streaming_health_transition_event_service=(
            streaming_health_transition_event_service
        ),
        streaming_health_transition_alarm_service=(
            streaming_health_transition_alarm_service
        ),
        history_query_service=history_query_service,
        node_id=node_id,
        instance_id=node_instance_id,
        media_profiles=media_profiles,
        expected_incoming_origins=expected_incoming_origins,
        signal_health_current_state_repository=(
            signal_health_current_state_repository
        ),
        media_observation_current_state_repository=(
            media_observation_current_state_repository
        ),
        dynamic_media_current_state_repository=(
            dynamic_media_current_state_repository
        ),
    )


def main() -> None:
    """Inicia el monitor NOC conectado a MediaMTX."""

    application = build_dashboard_application()

    try:
        application.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
