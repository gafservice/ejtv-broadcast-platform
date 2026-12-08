"""INCOMING Signal Health identity collision contract."""

from datetime import datetime, timezone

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
    2026, 11, 28, 18, 0, tzinfo=timezone.utc
)


def make_state(profile, service, status):
    return SignalHealthCurrentState(
        profile_id=profile,
        service_id=service,
        path_name="impact",
        observed_at=REFERENCE_AT,
        health_since=REFERENCE_AT,
        health=SignalHealth(
            profile_id=profile,
            service_id=service,
            path_name="impact",
            media_status=status,
            transport_status=status,
            status=status,
        ),
    )


def build_row(states):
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


@pytest.mark.parametrize("reverse_order", [False, True])
def test_different_identities_on_same_path_are_ambiguous(
    reverse_order,
):
    primary = make_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    backup = make_state(
        "impact-backup",
        "impact-backup",
        HealthStatus.DEGRADED,
    )

    states = (primary, backup)

    if reverse_order:
        states = tuple(reversed(states))

    row = build_row(states)

    assert row.health_status is HealthStatus.UNKNOWN
    assert (
        row.health_reason
        == "SIGNAL_HEALTH_IDENTITY_AMBIGUOUS"
    )
    assert row.health_since is None


def test_single_canonical_identity_remains_healthy():
    state = make_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    row = build_row((state,))

    assert row.health_status is HealthStatus.HEALTHY
    assert row.health_reason is None
    assert row.health_since == REFERENCE_AT


def test_absent_identity_remains_not_available():
    row = build_row(())

    assert row.health_status is None
    assert row.health_reason is None
    assert row.health_since is None
