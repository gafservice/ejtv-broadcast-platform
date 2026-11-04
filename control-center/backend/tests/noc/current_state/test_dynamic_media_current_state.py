"""Consistency tests for dynamic media current state."""

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaComponent,
    OperationalMediaHealthEvaluator,
)
from app.noc.current_state.dynamic_media_current_state import (
    DynamicMediaCurrentState,
)


def make_state(
    *,
    availability=EvidenceAvailability.AVAILABLE,
):
    inventory = ObservedMediaInventory(
        service_id="ejtv",
        path_name="ejtv",
        observation_complete=True,
        tracks=(
            ObservedMediaTrack(
                stream_index=0,
                component_type="video",
                codec="h264",
                availability=availability,
            ),
        ),
    )

    health = OperationalMediaHealthEvaluator().evaluate_components(
        service_id="ejtv",
        path_name="ejtv",
        components=(
            OperationalMediaComponent(
                component_id="stream-0",
                component_type="video",
                availability=availability,
            ),
        ),
    )

    return DynamicMediaCurrentState(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        observed_at=datetime.now(timezone.utc),
        inventory=inventory,
        availability_health=health,
    )


def test_valid_available_component():
    state = make_state()

    assert len(state.inventory.tracks) == 1
    assert len(state.availability_health.components) == 1


def test_valid_unavailable_component():
    state = make_state(
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    assert len(state.inventory.tracks) == 1


def test_rejects_mismatched_component_identity():
    state = make_state()

    wrong_component = replace(
        state.availability_health.components[0],
        component_id="stream-99",
    )

    wrong_health = replace(
        state.availability_health,
        components=(wrong_component,),
    )

    with pytest.raises(ValueError):
        replace(
            state,
            availability_health=wrong_health,
        )


def test_rejects_missing_component():
    state = make_state()

    wrong_health = replace(
        state.availability_health,
        components=(),
    )

    with pytest.raises(ValueError):
        replace(
            state,
            availability_health=wrong_health,
        )


def test_rejects_inconsistent_component_status():
    state = make_state(
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    healthy_component = replace(
        state.availability_health.components[0],
        status=OperationalMediaHealthEvaluator.evaluate_track_availability(
            availability=EvidenceAvailability.AVAILABLE,
        ),
    )

    wrong_health = replace(
        state.availability_health,
        components=(healthy_component,),
    )

    with pytest.raises(ValueError):
        replace(
            state,
            availability_health=wrong_health,
        )


def test_rejects_inconsistent_aggregate_status():
    state = make_state(
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    healthy_status = (
        OperationalMediaHealthEvaluator.evaluate_track_availability(
            availability=EvidenceAvailability.AVAILABLE,
        )
    )

    wrong_health = replace(
        state.availability_health,
        status=healthy_status,
    )

    with pytest.raises(ValueError):
        replace(
            state,
            availability_health=wrong_health,
        )


def test_rejects_naive_timestamp():
    state = make_state()

    with pytest.raises(ValueError):
        replace(
            state,
            observed_at=datetime.now(),
        )


def test_rejects_wrong_service_identity():
    state = make_state()

    with pytest.raises(ValueError):
        replace(
            state,
            service_id="wrong-service",
        )
