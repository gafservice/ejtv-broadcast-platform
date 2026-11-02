"""RED contract for INCOMING transport reason projection."""

from dataclasses import replace

from tests.dashboard.test_incoming_transport_health_projection import (
    build_panel,
    make_state,
)


def make_reason_state(
    *,
    profile_id="impact-main",
    transport_reason="no traffic",
):
    state = make_state(profile_id=profile_id)

    return replace(
        state,
        health=replace(
            state.health,
            reason="media critical",
            transport_reason=transport_reason,
        ),
    )


def test_projects_independent_transport_reason():
    state = make_reason_state()

    row = build_panel((state,)).rows[0]

    assert row.transport_health_reason == "no traffic"
    assert row.health_reason == "media critical"


def test_missing_transport_reason_does_not_fallback_to_signal_reason():
    state = make_reason_state(transport_reason=None)

    row = build_panel((state,)).rows[0]

    assert row.transport_health_reason is None


def test_ambiguous_states_do_not_project_transport_reason():
    first = make_reason_state(
        profile_id="impact-main",
        transport_reason="no traffic",
    )

    second = make_reason_state(
        profile_id="impact-secondary",
        transport_reason="telemetry unavailable",
    )

    row = build_panel((first, second)).rows[0]

    assert row.transport_health_reason is None
