from datetime import datetime, timezone

import pytest

from app.domain.streaming.media_observation import InputMediaObservation
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)


def test_media_observation_current_state_preserves_identity_and_evidence():
    observed_at = datetime(
        2026, 10, 30, 12, 0, tzinfo=timezone.utc
    )

    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=observed_at,
        ),
        instance_id=NodeInstanceId("instance-01"),
        service_id="ejtv",
        path_name="ejtv",
        observed_at=observed_at,
    )

    state = MediaObservationCurrentState(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        observed_at=observed_at,
        observation=observation,
    )

    assert state.profile_id == "ejtv-main"
    assert state.service_id == "ejtv"
    assert state.path_name == "ejtv"
    assert state.observed_at == observed_at
    assert state.observation is observation


def test_media_observation_current_state_rejects_service_mismatch():
    observed_at = datetime(
        2026, 10, 30, 12, 0, tzinfo=timezone.utc
    )

    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=observed_at,
        ),
        instance_id=NodeInstanceId("instance-01"),
        service_id="ejtv",
        path_name="ejtv",
        observed_at=observed_at,
    )

    with pytest.raises(ValueError):
        MediaObservationCurrentState(
            profile_id="ejtv-main",
            service_id="enlace",
            path_name="ejtv",
            observed_at=observed_at,
            observation=observation,
        )
