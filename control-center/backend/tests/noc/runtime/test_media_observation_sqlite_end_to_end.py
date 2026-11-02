"""SQLite end-to-end persistence for Media Observation and Media Health.

ENG-013C — ENC-016E.2

Only a pytest temporary database is used.
No physical observation, streams, alarms or operational database.
"""

from datetime import datetime, timezone
from unittest.mock import Mock

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import MediaHealth
from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    EvidenceAvailability,
    InputMediaObservation,
    VideoTrackObservation,
)
from app.noc.current_state.sqlite_media_health_current_state_repository import (
    SQLiteMediaHealthCurrentStateRepository,
)
from app.noc.current_state.sqlite_media_observation_current_state_repository import (
    SQLiteMediaObservationCurrentStateRepository,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.history.sqlite_database import SQLiteHistoryDatabase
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


def test_cycle_persists_and_recovers_audiovisual_and_health(tmp_path):
    observed_at = datetime(
        2026, 10, 30, 12, 0, tzinfo=timezone.utc
    )

    database_path = tmp_path / "noc-history.db"
    database = SQLiteHistoryDatabase(database_path)

    observation_repository = (
        SQLiteMediaObservationCurrentStateRepository(database)
    )
    health_repository = (
        SQLiteMediaHealthCurrentStateRepository(database)
    )

    node_id = NodeId(
        id="ejtv-01",
        name="ejtv-01",
        display_name="EJTV 01",
        created_at=observed_at,
    )
    instance_id = NodeInstanceId("instance-01")

    observation = InputMediaObservation(
        node_id=node_id,
        instance_id=instance_id,
        service_id="impact",
        path_name="impact",
        observed_at=observed_at,
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="h264",
        ),
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            sample_rate=48000,
            channels=2,
        ),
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

    profile_result = Mock(
        spec=MediaObservationRuntimeProfileResult
    )
    profile_result.profile = Mock()
    profile_result.profile.profile_id = "impact-main"
    profile_result.observation = observation
    profile_result.stabilized_health = health

    result = MediaObservationRuntimeResult(
        observed_at=observed_at,
        profiles=(profile_result,),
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
        node_id=node_id,
        instance_id=instance_id,
        observation_result=result,
    )

    operational.process_health.assert_called_once()

    # Reconstruct repositories to verify durable SQLite reads.
    reopened_database = SQLiteHistoryDatabase(database_path)

    reopened_observation_repository = (
        SQLiteMediaObservationCurrentStateRepository(
            reopened_database
        )
    )
    reopened_health_repository = (
        SQLiteMediaHealthCurrentStateRepository(
            reopened_database
        )
    )

    identity = {
        "profile_id": "impact-main",
        "service_id": "impact",
        "path_name": "impact",
    }

    stored_observation = (
        reopened_observation_repository.latest(**identity)
    )
    stored_health = reopened_health_repository.latest(**identity)

    assert stored_observation is not None
    assert stored_health is not None

    assert stored_observation.observed_at == observed_at
    assert stored_health.observed_at == observed_at

    assert stored_observation.observation == observation
    assert stored_health.health == health

    assert stored_observation.observation.video.codec == "h264"
    assert stored_observation.observation.audio.codec == "aac"
    assert stored_observation.observation.audio.sample_rate == 48000
    assert stored_observation.observation.audio.channels == 2

    assert stored_health.health.status == HealthStatus.HEALTHY
