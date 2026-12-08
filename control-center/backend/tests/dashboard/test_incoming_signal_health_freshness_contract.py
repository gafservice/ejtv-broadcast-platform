"""Contract tests for SIGNAL HEALTH freshness in INCOMING."""

from datetime import datetime, timedelta, timezone

import pytest

from app.dashboard.services.dashboard_service import DashboardService
from app.domain.sessions import SessionSnapshot
from app.domain.streaming import (
    HealthStatus,
    MediaMTXSnapshot,
    MediaPath,
    MediaPathStatus,
    MediaSource,
    MeasurementQuality,
    StreamingMeasurement,
)
from app.domain.streaming.signal_health import SignalHealth
from app.noc.current_state.signal_health_current_state import (
    SignalHealthCurrentState,
)


REFERENCE_AT = datetime(
    2026, 11, 28, 18, 0, 0, tzinfo=timezone.utc
)


def build_panel(
    *,
    age_seconds: float | None,
    canonical_status: HealthStatus = HealthStatus.HEALTHY,
):
    """Build INCOMING with deterministic temporal evidence."""

    path = MediaPath(
        name="impact",
        configuration_name="impact",
        status=MediaPathStatus.ACTIVE,
        ready=True,
        available=True,
        online=True,
        source=MediaSource(
            source_type="srtSource",
            source_id="source-impact",
        ),
        readers=(),
        inbound_bytes=0,
        outbound_bytes=0,
    )

    snapshot = MediaMTXSnapshot(
        captured_at=REFERENCE_AT,
        paths=(path,),
        reported_item_count=1,
        reported_page_count=1,
    )

    measurement = StreamingMeasurement(
        captured_at=REFERENCE_AT,
        previous_captured_at=None,
        interval_seconds=None,
        paths=(),
        total_inbound_bitrate_bps=None,
        total_outbound_bitrate_bps=None,
        quality=MeasurementQuality.NOT_AVAILABLE,
    )

    states = ()

    if age_seconds is not None:
        observed_at = REFERENCE_AT - timedelta(
            seconds=age_seconds
        )

        health_since = observed_at - timedelta(
            seconds=5
        )

        state = SignalHealthCurrentState(
            profile_id="impact-main",
            service_id="impact",
            path_name="impact",
            observed_at=observed_at,
            health_since=health_since,
            health=SignalHealth(
                profile_id="impact-main",
                service_id="impact",
                path_name="impact",
                media_status=canonical_status,
                transport_status=canonical_status,
                status=canonical_status,
            ),
        )

        states = (state,)

    panel = DashboardService().build_incoming_panel(
        snapshot=snapshot,
        measurement=measurement,
        session_snapshot=SessionSnapshot(
            captured_at=REFERENCE_AT,
            sessions=(),
        ),
        health=None,
        signal_health_current_states=states,
    )

    assert len(panel.rows) == 1

    return panel.rows[0]


@pytest.mark.parametrize(
    "status",
    [
        HealthStatus.HEALTHY,
        HealthStatus.DEGRADED,
        HealthStatus.CRITICAL,
        HealthStatus.UNKNOWN,
    ],
)
def test_fresh_signal_health_preserves_canonical_status(
    status,
):
    row = build_panel(
        age_seconds=5,
        canonical_status=status,
    )

    assert row.health_status is status


def test_signal_health_at_freshness_boundary_is_valid():
    row = build_panel(age_seconds=20)

    assert row.health_status is HealthStatus.HEALTHY


@pytest.mark.parametrize(
    "age_seconds",
    [20.001, 21, 60, 3600],
)
def test_expired_signal_health_is_unknown(age_seconds):
    row = build_panel(age_seconds=age_seconds)

    assert row.health_status is HealthStatus.UNKNOWN
    assert row.health_reason == "SIGNAL_HEALTH_EVIDENCE_STALE"
    assert row.health_since is None


def test_future_signal_health_is_unknown():
    row = build_panel(age_seconds=-1)

    assert row.health_status is HealthStatus.UNKNOWN
    assert row.health_reason == "SIGNAL_HEALTH_EVIDENCE_FUTURE"
    assert row.health_since is None


def test_absent_canonical_signal_health_remains_absent():
    row = build_panel(age_seconds=None)

    assert row.health_status is None
    assert row.health_reason is None
    assert row.health_since is None


def test_fresh_signal_health_keeps_original_health_since():
    row = build_panel(age_seconds=5)

    assert row.health_since == (
        REFERENCE_AT - timedelta(seconds=10)
    )


def test_signal_health_freshness_limit_is_configurable():
    """A dedicated 20-second policy must be configurable."""

    service = DashboardService(
        signal_health_freshness_max_age_seconds=20.0
    )

    assert service is not None
