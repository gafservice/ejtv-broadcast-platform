"""
Servicio coordinador para construir snapshots completos del dashboard.

Este módulo centraliza la creación de DashboardData y mantiene fuera de
los endpoints HTTP la lógica de coordinación entre mediciones, recursos
del sistema y modelos de presentación.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.dashboard.models import (
    ActiveAlarmsPanelData,
    DashboardData,
    NetworkInterfacesPanelData,
    NodeHealthPanelData,
    RecentEventsPanelData,
)
from app.dashboard.models.panel_viewport import PanelViewport
from app.dashboard.services.dashboard_service import DashboardService
from app.dashboard.services.incoming_transport_bitrate_window import IncomingTransportBitrateStatistics
from app.dashboard.services.incoming_path_stability_tracker import IncomingPathStability
from app.domain.sessions import SessionSnapshot
from app.domain.sessions.measurement import SessionMeasurement
from app.domain.streaming import (
    HLSSessionHealth,
    MediaMTXSnapshot,
    RTMPConnectionHealth,
    RTSPSessionHealth,
    WebRTCSessionHealth,
    StreamingHealth,
    StreamingMeasurement,
)
from app.domain.streaming.aggregation import PlatformHealth
from app.noc.domain.node_snapshot import NodeSnapshot
from app.noc.domain.node_alarm import AlarmRecord
from app.noc.current_state.signal_health_current_state import SignalHealthCurrentState
from app.noc.current_state.media_observation_current_state import MediaObservationCurrentState
from app.noc.current_state.dynamic_media_current_state import DynamicMediaCurrentState
from app.domain.system import SystemResources
from app.domain.streaming.transport_quality_observation import TransportQualityObservation


@dataclass(frozen=True, slots=True)
class DashboardSnapshotInput:
    """
    Datos necesarios para construir un snapshot completo del dashboard.

    Todos los valores representan una única captura lógica del estado
    de la plataforma.
    """

    hostname: str
    mediamtx_online: bool
    api_online: bool

    snapshot: MediaMTXSnapshot
    measurement: StreamingMeasurement

    session_measurement: SessionMeasurement | None = None
    session_snapshot: SessionSnapshot | None = None
    rtmp_connections: tuple[RTMPConnectionHealth, ...] = ()
    rtsp_sessions: tuple[RTSPSessionHealth, ...] = ()
    hls_sessions: tuple[HLSSessionHealth, ...] = ()
    webrtc_sessions: tuple[WebRTCSessionHealth, ...] = ()
    system_resources: SystemResources | None = None
    previous_system_resources: SystemResources | None = None
    health: StreamingHealth | None = None
    network_interfaces: NetworkInterfacesPanelData | None = None
    node_health: NodeHealthPanelData | None = None
    recent_events: RecentEventsPanelData | None = None
    active_alarms: ActiveAlarmsPanelData | None = None
    alarm_records: tuple[AlarmRecord, ...] = ()
    platform_health: PlatformHealth | None = None
    noc_snapshot: NodeSnapshot | None = None
    active_connections_viewport: PanelViewport | None = None
    signal_health_current_states: tuple[SignalHealthCurrentState, ...] = ()
    source_configurations: dict[str, str] | None = None
    expected_incoming_origins: dict[str, str] | None = None
    incoming_transport_bitrate_statistics: dict[str, IncomingTransportBitrateStatistics] | None = None
    transport_quality_observations: tuple[TransportQualityObservation, ...] = ()
    media_observation_current_states: tuple[MediaObservationCurrentState, ...] = ()
    dynamic_media_current_states: tuple[DynamicMediaCurrentState, ...] = ()
    incoming_path_stability: dict[str, IncomingPathStability] | None = None


class DashboardSnapshotService:
    """
    Coordina la construcción del snapshot completo del dashboard.

    La obtención de datos permanece en los servicios y adaptadores
    especializados. Esta clase se encarga únicamente de reunir esos
    resultados mediante DashboardService.
    """

    def __init__(
        self,
        dashboard_service: DashboardService | None = None,
    ) -> None:
        """
        Inicializa el coordinador.

        Args:
            dashboard_service:
                Servicio encargado de transformar mediciones del dominio
                en modelos de presentación para el dashboard.
        """

        self._dashboard_service = (
            dashboard_service
            if dashboard_service is not None
            else DashboardService()
        )

    def build_snapshot(
        self,
        snapshot_input: DashboardSnapshotInput,
    ) -> DashboardData:
        """
        Construye un snapshot completo del dashboard.

        Args:
            snapshot_input:
                Conjunto de mediciones y estados correspondientes a la
                captura actual.

        Returns:
            DashboardData listo para ser utilizado por el dashboard Rich,
            la API HTTP u otro consumidor.

        Raises:
            ValueError:
                Cuando las mediciones no corresponden al mismo instante
                o contienen información inconsistente. La validación se
                delega a DashboardService.
        """

        return self._dashboard_service.build_dashboard_from_measurement(
            hostname=snapshot_input.hostname,
            mediamtx_online=snapshot_input.mediamtx_online,
            api_online=snapshot_input.api_online,
            snapshot=snapshot_input.snapshot,
            measurement=snapshot_input.measurement,
            session_measurement=snapshot_input.session_measurement,
            session_snapshot=snapshot_input.session_snapshot,
            rtmp_connections=snapshot_input.rtmp_connections,
            rtsp_sessions=snapshot_input.rtsp_sessions,
            hls_sessions=snapshot_input.hls_sessions,
            webrtc_sessions=snapshot_input.webrtc_sessions,
            system_resources=snapshot_input.system_resources,
            previous_system_resources=(
                snapshot_input.previous_system_resources
            ),
            health=snapshot_input.health,
            network_interfaces=(
                snapshot_input.network_interfaces
            ),
            node_health=snapshot_input.node_health,
            recent_events=snapshot_input.recent_events,
            active_alarms=snapshot_input.active_alarms,
            alarm_records=snapshot_input.alarm_records,
            platform_health=snapshot_input.platform_health,
            noc_snapshot=snapshot_input.noc_snapshot,
            active_connections_viewport=(
                snapshot_input.active_connections_viewport
            ),
            signal_health_current_states=(
                snapshot_input.signal_health_current_states
            ),
            source_configurations=(
                snapshot_input.source_configurations
            ),
            expected_incoming_origins=(
                snapshot_input.expected_incoming_origins
            ),
            incoming_transport_bitrate_statistics=(
                snapshot_input.incoming_transport_bitrate_statistics
            ),
            transport_quality_observations=(
                snapshot_input.transport_quality_observations
            ),
            media_observation_current_states=(
                snapshot_input.media_observation_current_states
            ),
            dynamic_media_current_states=(
                snapshot_input.dynamic_media_current_states
            ),
            incoming_path_stability=(
                snapshot_input.incoming_path_stability
            ),
        )
