"""Aplicación que coordina la ejecución del dashboard NOC."""

from __future__ import annotations

from app.dashboard.services.incoming_path_stability_tracker import (
    IncomingPathStabilityTracker,
)

from copy import deepcopy
from contextlib import ExitStack
from datetime import datetime
from time import monotonic, sleep


from rich.layout import Layout
from rich.live import Live

from app.adapters.mediamtx.adapter import MediaMTXAdapter
from app.adapters.mediamtx.metrics_client import MediaMTXMetricsClient
from app.adapters.mediamtx.metrics_acquisition import (
    MediaMTXMetricsAcquisition,
)
from app.adapters.mediamtx.metrics_parser import MediaMTXMetricsParser
from app.services.mediamtx_metrics_acquisition_service import (
    MediaMTXMetricsAcquisitionService,
)
from app.services.transport_quality_producer import (
    TransportQualityProducer,
)
from app.adapters.mediamtx.session_adapter import MediaMTXSessionAdapter
from app.dashboard.renderers.dashboard_renderer import DashboardRenderer
from app.dashboard.models.dashboard_navigation_action import (
    DashboardNavigationAction,
)
from app.dashboard.models.dashboard_navigation_state import (
    DashboardNavigationState,
)
from app.dashboard.models.dashboard_navigation_totals import (
    DashboardNavigationTotals,
)
from app.dashboard.models.incoming_detail_tab_state import (
    IncomingDetailTab,
    IncomingDetailTabState,
)
from app.dashboard.models.incoming_selection_state import (
    IncomingSelectionState,
)
from app.dashboard.models.panel_viewport import PanelViewport
from app.dashboard.models.terminal_navigation_state import (
    TerminalNavigationState,
    TerminalView,
)
from app.dashboard.models import DashboardData
from app.dashboard.services.dashboard_navigation_controller import (
    DashboardNavigationController,
)
from app.dashboard.services.dashboard_key_parser import (
    DashboardKeyParser,
)
from app.dashboard.services.posix_keyboard_input import (
    PosixKeyboardInput,
)
from app.dashboard.services.dashboard_service import DashboardService
from app.dashboard.services.dashboard_snapshot_service import (
    DashboardSnapshotInput,
    DashboardSnapshotService,
)
from app.domain.sessions import SessionSnapshot
from app.domain.streaming import MediaMTXSnapshot, StreamingHealth, MeasurementQuality
from app.domain.streaming.expected_media_profile import (
    ExpectedMediaProfile,
)
from app.domain.streaming.aggregation import (
    PlatformHealth,
    StreamingHealthAggregator,
)
from app.domain.system import SystemResources
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.current_state.signal_health_current_state import (
    SignalHealthCurrentStateRepository,
)
from app.noc.current_state.media_observation_current_state import MediaObservationCurrentStateRepository
from app.noc.current_state.dynamic_media_current_state_repository import DynamicMediaCurrentStateRepository
from app.noc.current_state.repository import (
    NodeHealthDiagnosticRepository,
)
from app.noc.services.alarm_service import AlarmService
from app.noc.services.event_service import EventService
from app.noc.services.history_query_service import HistoryQueryService
from app.noc.services.session_operational_projector import SessionOperationalProjector
from app.services.network_telemetry_service import (
    NetworkTelemetryService,
)
from app.services.session_service import SessionService
from app.services.rtmp_connection_health_service import RTMPConnectionHealthService
from app.services.rtmp_connection_health_window import (
    RTMPConnectionHealthWindow,
)
from app.services.rtsp_session_health_service import (
    RTSPSessionHealthService,
)
from app.services.hls_session_health_service import (
    HLSSessionHealthService,
)
from app.services.webrtc_session_health_service import (
    WebRTCSessionHealthService,
)
from app.services.streaming_health_service import StreamingHealthService
from app.services.streaming_health_stabilizer import StreamingHealthStabilizer
from app.services.streaming_health_transition_detector import (
    StreamingHealthTransition,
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
from app.dashboard.services.incoming_transport_bitrate_window import IncomingTransportBitrateWindow


class NocCapacityInitializer:
    """Publish canonical NOC capacity once from an existing system capture."""

    def __init__(
        self,
        *,
        capacity_provider,
        capacity_service,
        node_id,
        instance_id,
    ) -> None:
        self._capacity_provider = capacity_provider
        self._capacity_service = capacity_service
        self._node_id = node_id
        self._instance_id = instance_id
        self._initialized = False

    def initialize_from_capture(
        self,
        *,
        resources,
    ):
        """Initialize capacity once without performing another system capture."""

        if self._initialized:
            return None

        capacity = self._capacity_provider.collect(
            resources
        )

        result = self._capacity_service.publish(
            node_id=self._node_id,
            instance_id=self._instance_id,
            capacity=capacity,
        )

        self._initialized = True

        return result


class NocSnapshotProjection:
    """Project an existing system capture into canonical NOC state."""

    def __init__(
        self,
        *,
        telemetry_refresh_service,
        snapshot_service,
        node_id,
        instance_id,
    ) -> None:
        self._telemetry_refresh_service = telemetry_refresh_service
        self._snapshot_service = snapshot_service
        self._node_id = node_id
        self._instance_id = instance_id

    def project_from_capture(
        self,
        *,
        resources,
        interface_infos,
    ):
        """Publish one existing capture and return its NodeSnapshot."""

        self._telemetry_refresh_service.refresh_from_capture(
            node_id=self._node_id,
            instance_id=self._instance_id,
            resources=resources,
            interface_infos=interface_infos,
        )

        return self._snapshot_service.build(
            self._node_id,
            self._instance_id,
            timestamp=resources.captured_at,
        )


class DashboardApplication:
    """Coordina adquisición, medición, salud y renderizado."""

    def __init__(
        self,
        *,
        noc_capacity_initializer: NocCapacityInitializer | None = None,
        noc_snapshot_projection: NocSnapshotProjection | None = None,
        mediamtx_adapter: MediaMTXAdapter,
        session_adapter: MediaMTXSessionAdapter,
        streaming_service: StreamingService,
        session_service: SessionService,
        dashboard_service: DashboardService,
        dashboard_renderer: DashboardRenderer,
        system_service: SystemService,
        metrics_client: MediaMTXMetricsClient | None = None,
        metrics_parser: MediaMTXMetricsParser | None = None,
        metrics_acquisition_service: (
            MediaMTXMetricsAcquisitionService | None
        ) = None,
        transport_quality_producer: (
            TransportQualityProducer | None
        ) = None,
        streaming_health_service: StreamingHealthService | None = None,
        streaming_health_stabilizer: StreamingHealthStabilizer | None = None,
        streaming_health_aggregator: StreamingHealthAggregator | None = None,
        rtmp_connection_health_service: RTMPConnectionHealthService | None = None,
        rtmp_connection_health_window: RTMPConnectionHealthWindow | None = None,
        rtsp_session_health_service: RTSPSessionHealthService | None = None,
        hls_session_health_service: HLSSessionHealthService | None = None,
        webrtc_session_health_service: WebRTCSessionHealthService | None = None,
        streaming_health_transition_detector: (
            StreamingHealthTransitionDetector | None
        ) = None,
        dashboard_snapshot_service: DashboardSnapshotService | None = None,
        network_telemetry_service: NetworkTelemetryService | None = None,
        health_diagnostic_repository: NodeHealthDiagnosticRepository | None = None,
        event_service: EventService | None = None,
        alarm_service: AlarmService | None = None,
        streaming_health_transition_event_service: (
            StreamingHealthTransitionEventService | None
        ) = None,
        streaming_health_transition_alarm_service: (
            StreamingHealthTransitionAlarmService | None
        ) = None,
        history_query_service: HistoryQueryService | None = None,
        node_id: NodeId | None = None,
        instance_id: NodeInstanceId | None = None,
        navigation_state: DashboardNavigationState | None = None,
        navigation_controller: DashboardNavigationController | None = None,
        key_parser: DashboardKeyParser | None = None,
        keyboard_input: PosixKeyboardInput | None = None,
        operational_projector: SessionOperationalProjector | None = None,
        media_profiles: tuple[ExpectedMediaProfile, ...] = (),
        expected_incoming_origins: dict[str, str] | None = None,
        signal_health_current_state_repository: (
            SignalHealthCurrentStateRepository | None
        ) = None,
        media_observation_current_state_repository: MediaObservationCurrentStateRepository | None = None,
        dynamic_media_current_state_repository: DynamicMediaCurrentStateRepository | None = None,
        incoming_transport_bitrate_window: IncomingTransportBitrateWindow | None = None,
    ) -> None:
        self._noc_capacity_initializer = noc_capacity_initializer
        self._noc_snapshot_projection = noc_snapshot_projection
        self._mediamtx_adapter = mediamtx_adapter
        self._session_adapter = session_adapter

        self._streaming_service = streaming_service
        self._session_service = session_service

        self._dashboard_service = dashboard_service
        self._dashboard_snapshot_service = (
            dashboard_snapshot_service
            if dashboard_snapshot_service is not None
            else DashboardSnapshotService(dashboard_service)
        )
        self._dashboard_renderer = dashboard_renderer
        self._system_service = system_service
        self._network_telemetry_service = (
            network_telemetry_service
            if network_telemetry_service is not None
            else NetworkTelemetryService()
        )

        self._metrics_client = metrics_client
        self._metrics_parser = metrics_parser
        self._metrics_acquisition_service = metrics_acquisition_service
        self._transport_quality_producer = transport_quality_producer
        self._streaming_health_service = streaming_health_service
        self._streaming_health_stabilizer = streaming_health_stabilizer
        self._streaming_health_aggregator = streaming_health_aggregator
        self._rtmp_connection_health_service = rtmp_connection_health_service
        self._rtmp_connection_health_window = rtmp_connection_health_window
        self._rtsp_session_health_service = rtsp_session_health_service
        self._hls_session_health_service = hls_session_health_service
        self._webrtc_session_health_service = webrtc_session_health_service
        self._streaming_health_transition_detector = (
            streaming_health_transition_detector
        )

        self._health_diagnostic_repository = (
            health_diagnostic_repository
        )
        self._event_service = event_service
        self._alarm_service = alarm_service
        self._streaming_health_transition_event_service = (
            streaming_health_transition_event_service
        )
        self._streaming_health_transition_alarm_service = (
            streaming_health_transition_alarm_service
        )
        self._history_query_service = history_query_service
        self._node_id = node_id
        self._instance_id = instance_id

        self._navigation_state = (
            navigation_state
            if navigation_state is not None
            else DashboardNavigationState()
        )
        self._terminal_navigation_state = TerminalNavigationState()
        self._incoming_selection_state = IncomingSelectionState()
        self._incoming_detail_tab_state = IncomingDetailTabState()
        self._incoming_path_names: tuple[str, ...] = ()
        self._incoming_viewport = PanelViewport(page_size=5)

        self._navigation_totals = DashboardNavigationTotals()

        self._navigation_controller = (
            navigation_controller
            if navigation_controller is not None
            else DashboardNavigationController()
        )

        self._key_parser = (
            key_parser
            if key_parser is not None
            else DashboardKeyParser()
        )

        self._keyboard_input = (
            keyboard_input
            if keyboard_input is not None
            else PosixKeyboardInput()
        )

        self._operational_projector = operational_projector
        self._media_profiles = media_profiles
        self._expected_incoming_origins = expected_incoming_origins
        self._signal_health_current_state_repository = (
            signal_health_current_state_repository
        )
        self._media_observation_current_state_repository = (
            media_observation_current_state_repository
        )
        self._dynamic_media_current_state_repository = (
            dynamic_media_current_state_repository
        )

        self._incoming_transport_bitrate_window = (
            incoming_transport_bitrate_window
            if incoming_transport_bitrate_window is not None
            else IncomingTransportBitrateWindow(window_seconds=60)
        )

        self._incoming_path_stability_tracker = (
            IncomingPathStabilityTracker()
        )

        self._previous_snapshot: MediaMTXSnapshot | None = None
        self._previous_session_snapshot: SessionSnapshot | None = None
        self._previous_system_resources: SystemResources | None = None
        self._latest_health: StreamingHealth | None = None
        self._latest_platform_health: PlatformHealth | None = None
        self._latest_health_transition: StreamingHealthTransition | None = None

        self._validate_health_dependencies()
        self._validate_noc_dependencies()

    @property
    def navigation_state(self) -> DashboardNavigationState:
        """Estado interactivo actual del dashboard."""

        return self._navigation_state

    @property
    def terminal_navigation_state(self) -> TerminalNavigationState:
        """Estado actual de navegación entre vistas operacionales."""

        return self._terminal_navigation_state

    @property
    def incoming_selection_state(self) -> IncomingSelectionState:
        """Current INCOMING selection."""
        return getattr(
            self,
            '_incoming_selection_state',
            IncomingSelectionState(),
        )

    def reconcile_incoming_selection(
        self,
        path_names: tuple[str, ...],
    ) -> None:
        """Reconcile against the latest incoming paths."""
        current = self.incoming_selection_state
        updated = current.reconcile(path_names)
        self._incoming_path_names = path_names
        self._incoming_selection_state = updated
        self.synchronize_incoming_viewport()

    @property
    def incoming_viewport(self) -> PanelViewport:
        """Persistent presentation viewport for INCOMING signals."""
        return getattr(
            self,
            "_incoming_viewport",
            PanelViewport(page_size=5),
        )

    def synchronize_incoming_viewport(self) -> None:
        """Keep the selected incoming identity visible."""
        self._incoming_viewport = (
            self.incoming_selection_state.ensure_visible(
                self.incoming_viewport,
                getattr(self, "_incoming_path_names", ()),
            )
        )

    @property
    def navigation_totals(self) -> DashboardNavigationTotals:
        """Totales navegables de la última captura."""

        return self._navigation_totals

    def set_navigation_state(
        self,
        state: DashboardNavigationState,
    ) -> None:
        """Reemplaza el estado interactivo del dashboard."""

        if not isinstance(
            state,
            DashboardNavigationState,
        ):
            raise TypeError(
                "state must be a DashboardNavigationState"
            )

        self._navigation_state = state

    @property
    def incoming_detail_tab_state(self) -> IncomingDetailTabState:
        """Current contextual tab selection within INCOMING."""

        state = getattr(
            self,
            "_incoming_detail_tab_state",
            None,
        )

        if state is None:
            state = IncomingDetailTabState()
            self._incoming_detail_tab_state = state

        return state

    def apply_navigation_action(
        self,
        action: DashboardNavigationAction,
    ) -> None:
        """Aplica una acción sobre el panel actualmente seleccionado."""

        if not isinstance(
            action,
            DashboardNavigationAction,
        ):
            raise TypeError(
                "action must be a DashboardNavigationAction"
            )

        if action is DashboardNavigationAction.NEXT_VIEW:
            self._terminal_navigation_state = (
                self._terminal_navigation_state.select_next()
            )
            return

        if action is DashboardNavigationAction.PREVIOUS_VIEW:
            self._terminal_navigation_state = (
                self._terminal_navigation_state.select_previous()
            )
            return

        if (
            self._terminal_navigation_state.active_view
            is TerminalView.INCOMING
        ):
            tab_actions = {
                DashboardNavigationAction.SELECT_SIGNAL_TAB:
                    IncomingDetailTab.SIGNAL,
                DashboardNavigationAction.SELECT_TRANSPORT_TAB:
                    IncomingDetailTab.TRANSPORT,
                DashboardNavigationAction.SELECT_VIDEO_TAB:
                    IncomingDetailTab.VIDEO,
                DashboardNavigationAction.SELECT_AUDIO_TAB:
                    IncomingDetailTab.AUDIO,
                DashboardNavigationAction.SELECT_EVENTS_TAB:
                    IncomingDetailTab.EVENTS,
                DashboardNavigationAction.SELECT_STATISTICS_TAB:
                    IncomingDetailTab.STATISTICS,
            }

            selected_tab = tab_actions.get(action)

            if selected_tab is not None:
                self._incoming_detail_tab_state = (
                    self.incoming_detail_tab_state.select(
                        selected_tab
                    )
                )
                return

            paths = getattr(self, '_incoming_path_names', ())
            selection = self.incoming_selection_state

            if action is DashboardNavigationAction.SCROLL_UP:
                self._incoming_selection_state = selection.move(-1, paths)
                self.synchronize_incoming_viewport()
                return

            if action is DashboardNavigationAction.SCROLL_DOWN:
                self._incoming_selection_state = selection.move(1, paths)
                self.synchronize_incoming_viewport()
                return

            if action is DashboardNavigationAction.HOME:
                self._incoming_selection_state = selection.home(paths)
                self.synchronize_incoming_viewport()
                return

            if action is DashboardNavigationAction.END:
                self._incoming_selection_state = selection.end(paths)
                self.synchronize_incoming_viewport()
                return

        if action in (
            DashboardNavigationAction.SELECT_SIGNAL_TAB,
            DashboardNavigationAction.SELECT_TRANSPORT_TAB,
            DashboardNavigationAction.SELECT_VIDEO_TAB,
            DashboardNavigationAction.SELECT_AUDIO_TAB,
            DashboardNavigationAction.SELECT_EVENTS_TAB,
            DashboardNavigationAction.SELECT_STATISTICS_TAB,
        ):
            return

        total_items = self._navigation_totals.for_panel(
            self._navigation_state.active_panel
        )

        self._navigation_state = self._navigation_controller.apply(
            self._navigation_state,
            action,
            total_items=total_items,
        )

    @property
    def latest_health(self) -> StreamingHealth | None:
        """Último estado de salud calculado por la aplicación."""

        return self._latest_health

    @property
    def latest_platform_health(self) -> PlatformHealth | None:
        """Última salud agregada multiprotocolo de la plataforma."""

        return self._latest_platform_health

    @property
    def latest_health_transition(
        self,
    ) -> StreamingHealthTransition | None:
        """Última transición semántica detectada del Stream Health."""

        return self._latest_health_transition

    def build_dashboard(self) -> DashboardData:
        """Construye el estado completo del dashboard sin renderizar."""

        api_online = self._mediamtx_adapter.health()

        snapshot = self._mediamtx_adapter.get_snapshot()
        source_configurations = self._mediamtx_adapter.get_source_configurations()

        session_snapshot = self._session_adapter.get_snapshot()

        if self._operational_projector is not None:
            session_snapshot, snapshot = (
                self._operational_projector.project(
                    session_snapshot=session_snapshot,
                    media_snapshot=snapshot,
                )
            )

        measurement = self._streaming_service.compare(
            self._previous_snapshot,
            snapshot,
        )

        stability_candidate = deepcopy(
            self._incoming_path_stability_tracker
        )

        # Build a transaction candidate without mutating committed history.
        incoming_window_candidate = deepcopy(
            self._incoming_transport_bitrate_window
        )

        incoming_paths = tuple(
            path
            for path in snapshot.paths
            if path.source is not None
        )

        incoming_window_candidate.reconcile_paths(
            tuple(path.name for path in incoming_paths)
        )

        incoming_path_stability = {}
        for path in incoming_paths:
            incoming_path_stability[path.name] = (
                stability_candidate.observe(
                    path_name=path.name,
                    available=path.available,
                )
            )

        previous_paths = (
            {
                path.name: path
                for path in self._previous_snapshot.paths
            }
            if self._previous_snapshot is not None
            else {}
        )

        for path in incoming_paths:
            previous_path = previous_paths.get(path.name)

            if previous_path is None:
                continue

            source_changed = (
                previous_path.source != path.source
            )

            session_changed = (
                previous_path.ready_time is not None
                and path.ready_time is not None
                and previous_path.ready_time != path.ready_time
            )

            if source_changed or session_changed:
                incoming_window_candidate.reset(path.name)

        measurements_by_name = (
            {
                path.name: path
                for path in measurement.paths
            }
            if incoming_paths
            else {}
        )

        incoming_transport_bitrate_statistics = (
            {} if incoming_paths else None
        )

        for path in incoming_paths:
            path_measurement = measurements_by_name.get(path.name)

            if (
                path_measurement is not None
                and path_measurement.quality
                is MeasurementQuality.AVAILABLE
                and path_measurement.inbound_bitrate_bps is not None
            ):
                incoming_window_candidate.observe(
                    path.name,
                    observed_at=snapshot.captured_at,
                    bitrate_mbps=(
                        path_measurement.inbound_bitrate_bps
                        / 1_000_000
                    ),
                )

            incoming_transport_bitrate_statistics[path.name] = (
                incoming_window_candidate.get(
                    path.name,
                    observed_at=snapshot.captured_at,
                )
            )

        session_measurement = self._session_service.measure(
            session_snapshot,
        )

        transport_quality_observations = ()
        shared_acquisition = None

        if self._transport_quality_producer is not None:
            if self._metrics_acquisition_service is None:
                raise ValueError(
                    'Transport Quality requires shared metrics acquisition.'
                )

            shared_acquisition = self._metrics_acquisition_service.acquire()

            paths_by_name = {
                path.name: path
                for path in snapshot.paths
            }

            observations = []
            observed_identities = set()

            for profile in self._media_profiles:
                if profile.path_name is None:
                    continue

                identity = (
                    profile.service_id,
                    profile.path_name,
                )

                if identity in observed_identities:
                    continue

                observed_identities.add(identity)

                path = paths_by_name.get(profile.path_name)

                if path is None or path.source is None:
                    continue

                observations.append(
                    self._transport_quality_producer.build(
                        snapshot=shared_acquisition.snapshot,
                        observed_at=snapshot.captured_at,
                        service_id=profile.service_id,
                        path_name=profile.path_name,
                        source_type=path.source.source_type,
                        source_id=path.source.source_id,
                        session_snapshot=session_snapshot,
                        acquisition_interval=shared_acquisition.interval,
                    )
                )

            transport_quality_observations = tuple(observations)

        streaming_health = self._build_streaming_health(
            captured_at=snapshot.captured_at,
            session_snapshot=session_snapshot,
            acquisition=shared_acquisition,
        )

        rtmp_connections = ()

        if self._rtmp_connection_health_service is not None:
            rtmp_connections = self._rtmp_connection_health_service.build(
                previous_snapshot=self._previous_session_snapshot,
                current_snapshot=session_snapshot,
            )

            if self._rtmp_connection_health_window is not None:
                rtmp_connections = tuple(
                    self._rtmp_connection_health_window.stabilize(
                        connection,
                        observed_at=session_snapshot.captured_at,
                    )
                    for connection in rtmp_connections
                )

        rtsp_sessions = ()

        if self._rtsp_session_health_service is not None:
            rtsp_sessions = self._rtsp_session_health_service.build(
                previous_snapshot=self._previous_session_snapshot,
                current_snapshot=session_snapshot,
            )

        hls_sessions = ()

        if self._hls_session_health_service is not None:
            hls_sessions = self._hls_session_health_service.build(
                previous_snapshot=self._previous_session_snapshot,
                current_snapshot=session_snapshot,
            )

        webrtc_sessions = ()

        if self._webrtc_session_health_service is not None:
            webrtc_sessions = self._webrtc_session_health_service.build(
                previous_snapshot=self._previous_session_snapshot,
                current_snapshot=session_snapshot,
            )

        self._latest_platform_health = None

        if self._streaming_health_aggregator is not None:
            aggregate_kwargs = {
                "session_snapshot": session_snapshot,
                "streaming_health": streaming_health,
            }

            if self._rtmp_connection_health_service is not None:
                aggregate_kwargs["rtmp_connections"] = rtmp_connections

            if self._rtsp_session_health_service is not None:
                aggregate_kwargs["rtsp_sessions"] = rtsp_sessions

            if self._hls_session_health_service is not None:
                aggregate_kwargs["hls_sessions"] = hls_sessions

            if self._webrtc_session_health_service is not None:
                aggregate_kwargs["webrtc_sessions"] = webrtc_sessions

            self._latest_platform_health = (
                self._streaming_health_aggregator.build(
                    **aggregate_kwargs
                )
            )

        system_info = self._system_service.get_system_info()
        system_resources = self._system_service.get_system_resources()

        interface_infos = (
            self._system_service.get_network_interface_infos()
        )

        if self._noc_capacity_initializer is not None:
            self._noc_capacity_initializer.initialize_from_capture(
                resources=system_resources,
            )

        noc_snapshot = None

        if self._noc_snapshot_projection is not None:
            noc_snapshot = (
                self._noc_snapshot_projection.project_from_capture(
                    resources=system_resources,
                    interface_infos=interface_infos,
                )
            )

        network_telemetry = (
            self._network_telemetry_service.build(
                previous=self._previous_system_resources,
                current=system_resources,
                interface_infos=interface_infos,
            )
        )

        network_interfaces = (
            self._dashboard_service.build_network_interfaces_panel(
                telemetry=network_telemetry,
            )
        )

        node_health = None
        recent_events = None
        active_alarms = None
        alarm_records = ()

        if self._health_diagnostic_repository is not None:
            health_diagnostic = (
                self._health_diagnostic_repository.latest(
                    node_id=self._node_id,
                    instance_id=self._instance_id,
                )
            )

            if health_diagnostic is not None:
                node_health = (
                    self._dashboard_service.build_node_health_panel(
                        diagnostic=health_diagnostic,
                    )
                )

        if self._history_query_service is not None:
            recent_viewport = self._navigation_state.recent_events

            event_history_page = (
                self._history_query_service.recent_events_page(
                    node_id=self._node_id,
                    instance_id=self._instance_id,
                    offset=recent_viewport.offset,
                    page_size=recent_viewport.page_size,
                )
            )

            event_records = tuple(
                record.event
                for record in event_history_page.events
            )

            recent_events = (
                self._dashboard_service.build_recent_events_page_panel(
                    events=event_records,
                    total_items=event_history_page.total_items,
                )
            )

            alarm_records = (
                self._history_query_service.active_alarms(
                    node_id=self._node_id,
                    instance_id=self._instance_id,
                )
            )

            active_alarms = (
                self._dashboard_service.build_active_alarms_panel(
                    alarms=alarm_records,
                    viewport=self._navigation_state.active_alarms,
                )
            )

        signal_health_current_states = ()

        if (
            self._signal_health_current_state_repository
            is not None
        ):
            states = []

            for profile in self._media_profiles:
                if profile.path_name is None:
                    continue

                state = (
                    self._signal_health_current_state_repository.latest(
                        profile_id=profile.profile_id,
                        service_id=profile.service_id,
                        path_name=profile.path_name,
                    )
                )

                if state is not None:
                    states.append(state)

            signal_health_current_states = tuple(states)

        media_observation_current_states = ()

        if self._media_observation_current_state_repository is not None:
            states = []

            for profile in self._media_profiles:
                if profile.path_name is None:
                    continue

                try:
                    state = (
                        self._media_observation_current_state_repository.latest(
                            profile_id=profile.profile_id,
                            service_id=profile.service_id,
                            path_name=profile.path_name,
                        )
                    )
                except Exception:
                    continue

                if state is not None:
                    states.append(state)

            media_observation_current_states = tuple(states)


        dynamic_media_current_states = ()

        if self._dynamic_media_current_state_repository is not None:
            dynamic_states = []

            for profile in self._media_profiles:
                if profile.path_name is None:
                    continue

                try:
                    state = (
                        self._dynamic_media_current_state_repository.latest(
                            profile_id=profile.profile_id,
                            service_id=profile.service_id,
                            path_name=profile.path_name,
                        )
                    )
                except Exception:
                    continue

                if state is not None:
                    dynamic_states.append(state)

            dynamic_media_current_states = tuple(dynamic_states)

        snapshot_kwargs = {
            "hostname": system_info.hostname,
            "mediamtx_online": api_online,
            "api_online": api_online,
            "snapshot": snapshot,
            "measurement": measurement,
            "session_measurement": session_measurement,
            "session_snapshot": session_snapshot,
            "rtmp_connections": rtmp_connections,
            "rtsp_sessions": rtsp_sessions,
            "hls_sessions": hls_sessions,
            "webrtc_sessions": webrtc_sessions,
            "active_connections_viewport": (
                self._navigation_state.active_connections
            ),
            "system_resources": system_resources,
            "previous_system_resources": self._previous_system_resources,
            "network_interfaces": network_interfaces,
            "noc_snapshot": noc_snapshot,
            "signal_health_current_states": (
                signal_health_current_states
            ),
            "media_observation_current_states": (
                media_observation_current_states
            ),
            "dynamic_media_current_states": (
                dynamic_media_current_states
            ),
            "alarm_records": alarm_records,
            "source_configurations": source_configurations,
            "expected_incoming_origins": (
                self._expected_incoming_origins
            ),
        }

        if streaming_health is not None:
            snapshot_kwargs["health"] = streaming_health

        if self._latest_platform_health is not None:
            snapshot_kwargs["platform_health"] = (
                self._latest_platform_health
            )

        if node_health is not None:
            snapshot_kwargs["node_health"] = node_health

        if recent_events is not None:
            snapshot_kwargs["recent_events"] = recent_events

        if active_alarms is not None:
            snapshot_kwargs["active_alarms"] = active_alarms

        snapshot_kwargs[
            "incoming_transport_bitrate_statistics"
        ] = incoming_transport_bitrate_statistics

        snapshot_kwargs[
            'transport_quality_observations'
        ] = transport_quality_observations

        snapshot_kwargs[
            'incoming_path_stability'
        ] = incoming_path_stability

        snapshot_input = DashboardSnapshotInput(**snapshot_kwargs)

        dashboard_data = self._dashboard_snapshot_service.build_snapshot(
            snapshot_input
        )

        incoming = dashboard_data.incoming
        path_names = (
            tuple(row.path_name for row in incoming.rows)
            if incoming is not None
            else ()
        )
        self.reconcile_incoming_selection(path_names)

        self._navigation_totals = DashboardNavigationTotals(
            active_connections=self._panel_total(
                dashboard_data.active_connections
            ),
            active_alarms=self._panel_total(
                dashboard_data.active_alarms
            ),
            recent_events=self._panel_total(
                dashboard_data.recent_events
            ),
        )

        self._previous_snapshot = snapshot
        self._previous_session_snapshot = session_snapshot
        self._previous_system_resources = system_resources
        self._latest_health_transition = (
            self._detect_streaming_health_transition(
                streaming_health
            )
        )

        if (
            self._streaming_health_transition_event_service
            is not None
            and self._node_id is not None
            and self._instance_id is not None
            and streaming_health is not None
        ):
            self._streaming_health_transition_event_service.process_transition(
                node_id=self._node_id,
                instance_id=self._instance_id,
                transition=self._latest_health_transition,
                timestamp=streaming_health.captured_at,
            )

        if (
            self._streaming_health_transition_alarm_service
            is not None
            and self._node_id is not None
            and self._instance_id is not None
            and streaming_health is not None
        ):
            self._streaming_health_transition_alarm_service.process_transition(
                node_id=self._node_id,
                instance_id=self._instance_id,
                transition=self._latest_health_transition,
                timestamp=streaming_health.captured_at,
            )

        self._latest_health = streaming_health

        self._incoming_transport_bitrate_window = (
            incoming_window_candidate
        )

        self._incoming_path_stability_tracker = (
            stability_candidate
        )

        return dashboard_data


    def run_once(
        self,
        *,
        terminal_width: int | None = None,
        incoming_height: int | None = None,
        terminal_height: int | None = None,
    ) -> Layout:
        """Capture and render one dashboard iteration."""

        if (terminal_width is None) != (incoming_height is None):
            raise ValueError(
                "terminal_width and incoming_height must be provided together"
            )

        if terminal_height is not None:
            if (
                isinstance(terminal_height, bool)
                or not isinstance(terminal_height, int)
                or terminal_height <= 0
            ):
                raise ValueError(
                    "terminal_height must be a positive integer"
                )

            if terminal_width is None:
                raise ValueError(
                    "terminal_height requires terminal_width and incoming_height"
                )

        incoming_presentation_mode = "full"
        incoming_visible_capacity = None

        if terminal_width is not None:
            from app.dashboard.services.incoming_presentation_policy import (
                IncomingPresentationPolicy,
            )

            presentation = IncomingPresentationPolicy().calculate(
                terminal_width=terminal_width,
                incoming_height=incoming_height,
            )

            incoming_presentation_mode = presentation.mode
            incoming_visible_capacity = presentation.page_size

            if terminal_height is None and presentation.page_size > 0:
                self._incoming_viewport = PanelViewport(
                    offset=self.incoming_viewport.offset,
                    page_size=presentation.page_size,
                )
                self.synchronize_incoming_viewport()

        dashboard_data = self.build_dashboard()

        renderer_kwargs = {
            "navigation_state": self._navigation_state,
            "terminal_navigation_state": self._terminal_navigation_state,
            "incoming_selection_state": self.incoming_selection_state,
            "incoming_detail_tab_state": self.incoming_detail_tab_state,
            "incoming_viewport": self.incoming_viewport,
            "incoming_presentation_mode": incoming_presentation_mode,
            "incoming_visible_capacity": incoming_visible_capacity,
            "terminal_width": terminal_width,
        }

        if terminal_height is not None:
            from app.dashboard.services.incoming_vertical_geometry_policy import (
                IncomingVerticalGeometryPolicy,
            )

            incoming_data = dashboard_data.incoming

            signal_count = (
                len(incoming_data.rows)
                if incoming_data is not None
                else 0
            )

            geometry = IncomingVerticalGeometryPolicy().calculate(
                terminal_height=terminal_height,
                signal_count=signal_count,
                maximum_visible_rows=8,
            )

            incoming_visible_capacity = geometry.visible_rows

            if geometry.visible_rows > 0:
                self._incoming_viewport = PanelViewport(
                    offset=self.incoming_viewport.offset,
                    page_size=geometry.visible_rows,
                )
                self.synchronize_incoming_viewport()

            renderer_kwargs.update(
                incoming_selection_state=self.incoming_selection_state,
                incoming_viewport=self.incoming_viewport,
                incoming_visible_capacity=incoming_visible_capacity,
                incoming_vertical_geometry=geometry,
            )

        return self._dashboard_renderer.render(
            dashboard_data,
            **renderer_kwargs,
        )

    def run(
        self,
        *,
        refresh_interval_seconds: float = 1.0,
        max_iterations: int | None = None,
    ) -> None:
        """Ejecuta continuamente el dashboard utilizando Rich Live."""

        iteration = 0

        keyboard_input = getattr(
            self,
            "_keyboard_input",
            None,
        )
        key_parser = getattr(
            self,
            "_key_parser",
            None,
        )

        with ExitStack() as stack:
            live = stack.enter_context(
                Live(
                    screen=True,
                    auto_refresh=False,
                )
            )

            if keyboard_input is not None:
                keyboard_input = stack.enter_context(
                    keyboard_input
                )

            while (
                max_iterations is None
                or iteration < max_iterations
            ):
                terminal_size = live.console.size
                incoming_height = max(
                    1,
                    terminal_size.height - 23,
                )

                run_once_kwargs = {
                    "terminal_width": terminal_size.width,
                    "incoming_height": incoming_height,
                }

                terminal_navigation_state = getattr(
                    self,
                    "_terminal_navigation_state",
                    None,
                )

                if (
                    isinstance(
                        terminal_navigation_state,
                        TerminalNavigationState,
                    )
                    and terminal_navigation_state.active_view
                    is TerminalView.INCOMING
                ):
                    run_once_kwargs["terminal_height"] = (
                        terminal_size.height
                    )

                rendered_dashboard = self.run_once(
                    **run_once_kwargs,
                )

                live.update(
                    rendered_dashboard,
                    refresh=True,
                )

                iteration += 1

                if (
                    max_iterations is not None
                    and iteration >= max_iterations
                ):
                    break

                should_quit = DashboardApplication._wait_for_navigation_input(
                    self,
                    refresh_interval_seconds=(
                        refresh_interval_seconds
                    ),
                    keyboard_input=keyboard_input,
                    key_parser=key_parser,
                )

                if should_quit:
                    break

    def _wait_for_navigation_input(
        self,
        *,
        refresh_interval_seconds: float,
        keyboard_input: PosixKeyboardInput | None,
        key_parser: DashboardKeyParser | None,
    ) -> bool:
        """Espera el próximo refresh procesando navegación sin recapturar."""

        if (
            keyboard_input is None
            or key_parser is None
            or not keyboard_input.active
        ):
            sleep(refresh_interval_seconds)
            return False

        deadline = monotonic() + refresh_interval_seconds

        while True:
            remaining = deadline - monotonic()

            if remaining <= 0:
                return False

            sequence = keyboard_input.read_available(
                timeout_seconds=remaining,
            )

            if sequence is None:
                return False

            action = key_parser.parse(sequence)

            if action is None:
                continue

            if action is DashboardNavigationAction.QUIT:
                return True

            self.apply_navigation_action(action)

    @staticmethod
    def _panel_total(panel: object | None) -> int:
        """Obtiene un total navegable válido informado por un panel."""

        if panel is None:
            return 0

        total_items = getattr(
            panel,
            "total_items",
            None,
        )

        if (
            isinstance(total_items, bool)
            or not isinstance(total_items, int)
        ):
            return 0

        if total_items < 0:
            return 0

        return total_items

    def _detect_streaming_health_transition(
        self,
        current: StreamingHealth | None,
    ) -> StreamingHealthTransition | None:
        """Detecta un cambio semántico del Stream Health efectivo."""

        if current is None:
            return None

        detector = getattr(
            self,
            "_streaming_health_transition_detector",
            None,
        )

        if detector is None:
            return None

        return detector.detect(
            self._latest_health,
            current,
        )

    def _build_streaming_health(
        self,
        *,
        captured_at: datetime,
        session_snapshot: SessionSnapshot,
        acquisition: MediaMTXMetricsAcquisition | None = None,
    ) -> StreamingHealth | None:
        """Obtiene y transforma las métricas Prometheus disponibles."""

        if self._metrics_client is None:
            return None

        if self._metrics_parser is None:
            return None

        if self._streaming_health_service is None:
            return None

        if acquisition is not None:
            metrics_snapshot = acquisition.snapshot
        elif self._metrics_acquisition_service is not None:
            acquired = self._metrics_acquisition_service.acquire()
            metrics_snapshot = acquired.snapshot
        else:
            metrics_text = self._metrics_client.get_metrics_text()

            metrics_snapshot = self._metrics_parser.parse(
                metrics_text
            )

        instantaneous_health = self._streaming_health_service.build(
            snapshot=metrics_snapshot,
            captured_at=captured_at,
            session_snapshot=session_snapshot,
            previous_session_snapshot=self._previous_session_snapshot,
        )

        if self._streaming_health_stabilizer is None:
            return instantaneous_health

        return self._streaming_health_stabilizer.stabilize(
            instantaneous_health
        )

    def _validate_noc_dependencies(self) -> None:
        """Valida dependencias de lectura y legado operacional NOC."""

        identity_dependencies = (
            self._node_id,
            self._instance_id,
        )

        identity_count = sum(
            dependency is not None
            for dependency in identity_dependencies
        )

        if identity_count not in (
            0,
            len(identity_dependencies),
        ):
            raise ValueError(
                "node_id e instance_id deben configurarse juntos."
            )

        has_reader = (
            self._history_query_service is not None
            or self._health_diagnostic_repository is not None
        )

        if has_reader and not identity_count:
            raise ValueError(
                "las dependencias de lectura NOC requieren "
                "node_id e instance_id."
            )

        operational_dependencies = (
            self._event_service,
            self._alarm_service,
        )

        operational_count = sum(
            dependency is not None
            for dependency in operational_dependencies
        )

        if operational_count not in (
            0,
            len(operational_dependencies),
        ):
            raise ValueError(
                "event_service y alarm_service deben "
                "configurarse juntos."
            )

        if operational_count and not identity_count:
            raise ValueError(
                "las dependencias operacionales NOC requieren "
                "node_id e instance_id."
            )

    def _validate_health_dependencies(self) -> None:
        """Evita una configuración parcial del motor de salud."""

        dependencies = (
            self._metrics_client,
            self._metrics_parser,
            self._streaming_health_service,
        )

        configured_count = sum(
            dependency is not None
            for dependency in dependencies
        )

        if configured_count not in (0, len(dependencies)):
            raise ValueError(
                "metrics_client, metrics_parser y "
                "streaming_health_service deben configurarse juntos."
            )
