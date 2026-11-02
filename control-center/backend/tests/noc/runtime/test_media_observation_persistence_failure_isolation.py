"""Media Observation persistence must not block Media Health.

ENG-013C — ENC-016F.2

No physical observers, network streams or operational database.
"""

from datetime import datetime, timezone
from unittest.mock import Mock

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import MediaHealth
from app.domain.streaming.media_observation import (
    InputMediaObservation,
)
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentStateRepository,
)
from app.noc.current_state.media_observation_current_state import (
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


def test_observation_storage_failure_does_not_block_media_health(caplog):
    now = datetime(2026, 10, 30, 12, 0, tzinfo=timezone.utc)

    node = NodeId(
        id="ejtv-01",
        name="ejtv-01",
        display_name="EJTV 01",
        created_at=now,
    )
    instance = NodeInstanceId("instance-01")

    observation = InputMediaObservation(
        node_id=node,
        instance_id=instance,
        service_id="impact",
        path_name="impact",
        observed_at=now,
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

    cycle_result = MediaObservationRuntimeResult(
        observed_at=now,
        profiles=(profile,),
    )

    health_repository = Mock(
        spec=MediaHealthCurrentStateRepository
    )
    observation_repository = Mock(
        spec=MediaObservationCurrentStateRepository
    )

    observation_repository.save.side_effect = OSError(
        "synthetic audiovisual storage failure"
    )

    operational = MediaOperationalRuntime(
        transition_detector=MediaHealthTransitionDetector(),
        transition_event_service=Mock(),
    )
    operational.process_health = Mock()

    cycle = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=health_repository,
        media_observation_repository=observation_repository,
    )

    cycle.process_cycle(
        node_id=node,
        instance_id=instance,
        observation_result=cycle_result,
    )

    observation_repository.save.assert_called_once()
    health_repository.save.assert_called_once()
    operational.process_health.assert_called_once()

    assert (
        "synthetic audiovisual storage failure"
        in caplog.text
    )
