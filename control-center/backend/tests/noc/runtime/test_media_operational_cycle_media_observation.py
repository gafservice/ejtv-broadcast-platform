"""Media Observation persistence at the operational cycle boundary.

ENG-013C — ENC-015C

No physical observers, streaming connections or operational SQLite DB.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import Mock, call

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import MediaHealth
from app.domain.streaming.media_observation import (
    InputMediaObservation,
)
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentStateRepository,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
    MediaObservationCurrentStateRepository,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntimeProfileResult,
    MediaObservationRuntimeResult,
)
from app.noc.runtime.media_operational_cycle_runtime import (
    MediaOperationalCycleRuntime,
)
from app.noc.runtime.media_operational_runtime import (
    MediaOperationalRuntime,
)
from app.services.media_health_transition_detector import (
    MediaHealthTransitionDetector,
)


NOW = datetime(
    2026, 10, 30, 12, 0, tzinfo=timezone.utc
)


def _node():
    return NodeId.create(
        id="streaming-core",
        name="streaming",
        display_name="Streaming Core",
    )


def _operational_runtime():
    runtime = MediaOperationalRuntime(
        transition_detector=MediaHealthTransitionDetector(),
        transition_event_service=Mock(),
    )
    runtime.process_health = Mock()
    return runtime


def _cycle():
    node_id = _node()
    instance_id = NodeInstanceId("streaming-primary")

    observation = InputMediaObservation(
        node_id=node_id,
        instance_id=instance_id,
        service_id="impact",
        path_name="impact",
        observed_at=NOW,
    )

    health = MediaHealth(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        status=HealthStatus.HEALTHY,
        container=None,
        video=None,
        audio=None,
    )

    profile = Mock(spec=MediaObservationRuntimeProfileResult)
    profile.profile = Mock()
    profile.profile.profile_id = "impact-main"
    profile.observation = observation
    profile.stabilized_health = health

    return (
        node_id,
        instance_id,
        observation,
        MediaObservationRuntimeResult(
            observed_at=NOW,
            profiles=(profile,),
        ),
    )


def _repositories():
    return (
        Mock(spec=MediaHealthCurrentStateRepository),
        Mock(spec=MediaObservationCurrentStateRepository),
    )


def test_cycle_persists_existing_observation_without_reobserving():
    node_id, instance_id, observation, cycle = _cycle()

    health_repo, observation_repo = _repositories()
    operational = _operational_runtime()

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=health_repo,
        media_observation_repository=observation_repo,
    )

    runtime.process_cycle(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=cycle,
    )

    observation_repo.save.assert_called_once()

    state = observation_repo.save.call_args.kwargs["state"]

    assert isinstance(state, MediaObservationCurrentState)
    assert state.profile_id == "impact-main"
    assert state.service_id == "impact"
    assert state.path_name == "impact"
    assert state.observed_at == NOW
    assert state.observation is observation

    health_repo.save.assert_called_once()
    operational.process_health.assert_called_once()


def test_observation_persistence_precedes_health_processing():
    node_id, instance_id, _, cycle = _cycle()

    health_repo, observation_repo = _repositories()
    operational = _operational_runtime()

    calls = Mock()
    observation_repo.save.side_effect = calls.observation
    health_repo.save.side_effect = calls.health
    operational.process_health.side_effect = calls.operational

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=health_repo,
        media_observation_repository=observation_repo,
    )

    runtime.process_cycle(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=cycle,
    )

    assert calls.mock_calls == [
        call.observation(state=observation_repo.save.call_args.kwargs["state"]),
        call.health(state=health_repo.save.call_args.kwargs["state"]),
        call.operational(
            **operational.process_health.call_args.kwargs
        ),
    ]


def test_observation_repository_failure_does_not_block_health(caplog):
    node_id, instance_id, _, cycle = _cycle()

    health_repo, observation_repo = _repositories()
    operational = _operational_runtime()

    observation_repo.save.side_effect = RuntimeError(
        "synthetic observation persistence failure"
    )

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=health_repo,
        media_observation_repository=observation_repo,
    )

    runtime.process_cycle(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=cycle,
    )

    observation_repo.save.assert_called_once()
    health_repo.save.assert_called_once()
    operational.process_health.assert_called_once()

    assert "synthetic observation persistence failure" in caplog.text


def test_legacy_constructor_remains_supported():
    node_id, instance_id, _, cycle = _cycle()

    health_repo, _ = _repositories()
    operational = _operational_runtime()

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=health_repo,
    )

    runtime.process_cycle(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=cycle,
    )

    health_repo.save.assert_called_once()
    operational.process_health.assert_called_once()
