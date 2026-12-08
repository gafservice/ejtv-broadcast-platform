"""Operational cycle to temporary SQLite dynamic-media integration."""

from datetime import datetime, timezone
from unittest.mock import Mock

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_health import MediaHealth
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentStateRepository,
)
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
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


def test_operational_cycle_persists_three_independent_audio_inventories(
    tmp_path,
):
    observed_at = datetime(
        2026, 11, 4, 12, 0, tzinfo=timezone.utc
    )

    database_path = tmp_path / "dynamic-media-integration.db"

    dynamic_repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path
    )

    health_repository = Mock(
        spec=MediaHealthCurrentStateRepository
    )

    operational_runtime = object.__new__(
        MediaOperationalRuntime
    )
    operational_runtime.process_health = Mock()

    services = {
        "impact": ("aac", "mp2", "aac"),
        "ejtv": ("aac", "aac"),
        "enlace": ("mp2",),
    }

    profile_results = []

    for service_id, codecs in services.items():
        profile_id = f"{service_id}-main"

        health = MediaHealth(
            profile_id=profile_id,
            service_id=service_id,
            path_name=service_id,
            status=HealthStatus.HEALTHY,
            container=None,
            video=None,
            audio=None,
        )

        inventory = ObservedMediaInventory(
            service_id=service_id,
            path_name=service_id,
            observation_complete=True,
            tracks=tuple(
                ObservedMediaTrack(
                    stream_index=index,
                    component_type="audio",
                    codec=codec,
                    availability=EvidenceAvailability.AVAILABLE,
                )
                for index, codec in enumerate(
                    codecs, start=1
                )
            ),
        )

        profile_result = Mock(
            spec=MediaObservationRuntimeProfileResult
        )

        profile_result.stabilized_health = health
        profile_result.dynamic_inventory = inventory
        profile_result.dynamic_observation_id = (
            f'synthetic-capture-{service_id}'
        )

        profile_results.append(profile_result)

    observation_result = MediaObservationRuntimeResult(
        observed_at=observed_at,
        profiles=tuple(profile_results),
    )

    cycle = MediaOperationalCycleRuntime(
        operational_runtime=operational_runtime,
        current_state_repository=health_repository,
        dynamic_media_repository=dynamic_repository,
    )

    node_id = NodeId.create(
        id="synthetic-node",
        name="synthetic",
        display_name="Synthetic Node",
    )

    instance_id = NodeInstanceId(
        "synthetic-instance"
    )

    cycle.process_cycle(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=observation_result,
    )

    assert database_path.exists()

    reopened_repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path
    )

    for service_id, codecs in services.items():
        state = reopened_repository.latest(
            profile_id=f"{service_id}-main",
            service_id=service_id,
            path_name=service_id,
        )

        assert state is not None
        assert state.service_id == service_id
        assert state.profile_id == f"{service_id}-main"
        assert state.path_name == service_id
        assert state.observed_at == observed_at
        assert state.observation_id == (
            f'synthetic-capture-{service_id}'
        )

        audio_tracks = [
            track
            for track in state.inventory.tracks
            if track.component_type == "audio"
        ]

        assert len(audio_tracks) == len(codecs)

        assert tuple(
            track.codec for track in audio_tracks
        ) == codecs

    assert health_repository.save.call_count == 3
    assert operational_runtime.process_health.call_count == 3
