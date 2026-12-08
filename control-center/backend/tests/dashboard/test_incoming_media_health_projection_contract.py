"""Contract tests for independent MEDIA HEALTH in INCOMING."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import runpy

import pytest

from app.domain.streaming import HealthStatus


TEST_ROOT = Path(__file__).resolve().parent

IDENTITY_HELPERS = runpy.run_path(
    str(
        TEST_ROOT
        / "test_incoming_signal_health_identity_contract.py"
    )
)

TRANSPORT_HELPERS = runpy.run_path(
    str(
        TEST_ROOT
        / "test_incoming_transport_health_projection.py"
    )
)

make_identity_state = IDENTITY_HELPERS["make_state"]
build_identity_row = IDENTITY_HELPERS["build_row"]
reference_at = IDENTITY_HELPERS["REFERENCE_AT"]

make_transport_state = TRANSPORT_HELPERS["make_state"]
build_transport_panel = TRANSPORT_HELPERS["build_panel"]


def test_fresh_media_health_uses_canonical_media_status():
    state = make_identity_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    row = build_identity_row((state,))

    assert row.media_health_status is HealthStatus.HEALTHY


def test_media_health_is_independent_from_signal_and_transport():
    state = make_transport_state(
        media_status=HealthStatus.UNKNOWN,
        transport_status=HealthStatus.HEALTHY,
        status=HealthStatus.DEGRADED,
    )

    panel = build_transport_panel((state,))
    row = panel.rows[0]

    assert row.health_status is HealthStatus.DEGRADED
    assert row.transport_health_status is HealthStatus.HEALTHY
    assert row.media_health_status is HealthStatus.UNKNOWN


@pytest.mark.parametrize("reverse_order", (False, True))
def test_ambiguous_identity_does_not_expose_media_health(
    reverse_order,
):
    primary = make_identity_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    secondary = make_identity_state(
        "impact-backup",
        "impact-backup",
        HealthStatus.DEGRADED,
    )

    states = (primary, secondary)

    if reverse_order:
        states = tuple(reversed(states))

    row = build_identity_row(states)

    assert row.health_status is HealthStatus.UNKNOWN
    assert row.media_health_status is HealthStatus.UNKNOWN


def test_stale_media_health_is_unknown():
    state = make_identity_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    stale_observed_at = reference_at - timedelta(days=1)

    stale_state = replace(
        state,
        observed_at=stale_observed_at,
        health_since=stale_observed_at,
    )

    row = build_identity_row((stale_state,))

    assert row.health_status is HealthStatus.UNKNOWN
    assert row.media_health_status is HealthStatus.UNKNOWN


def test_future_media_health_is_unknown():
    state = make_identity_state(
        "impact-main",
        "impact",
        HealthStatus.HEALTHY,
    )

    future_state = replace(
        state,
        observed_at=reference_at + timedelta(days=1),
    )

    row = build_identity_row((future_state,))

    assert row.health_status is HealthStatus.UNKNOWN
    assert row.media_health_status is HealthStatus.UNKNOWN


def test_absent_canonical_media_health_remains_absent():
    row = build_identity_row(())

    assert row.health_status is None
    assert row.media_health_status is None
