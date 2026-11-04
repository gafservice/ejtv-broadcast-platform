"""SQLite persistence contract for dynamic media current state."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import sqlite3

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
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
)


def make_state(
    *,
    observed_at=None,
    service_id="ejtv",
    profile_id="ejtv-main",
    availability=EvidenceAvailability.AVAILABLE,
):
    if observed_at is None:
        observed_at = datetime.now(timezone.utc)

    tracks = (
        ObservedMediaTrack(
            stream_index=0,
            component_type="video",
            codec="h264",
            availability=availability,
        ),
        ObservedMediaTrack(
            stream_index=1,
            component_type="audio",
            codec="aac",
            availability=EvidenceAvailability.AVAILABLE,
        ),
    )

    inventory = ObservedMediaInventory(
        service_id=service_id,
        path_name=service_id,
        observation_complete=True,
        tracks=tracks,
    )

    components = tuple(
        OperationalMediaComponent(
            component_id=f"stream-{track.stream_index}",
            component_type=track.component_type,
            availability=track.availability,
        )
        for track in tracks
    )

    health = OperationalMediaHealthEvaluator().evaluate_components(
        service_id=service_id,
        path_name=service_id,
        components=components,
    )

    return DynamicMediaCurrentState(
        profile_id=profile_id,
        service_id=service_id,
        path_name=service_id,
        observed_at=observed_at,
        inventory=inventory,
        availability_health=health,
    )


@pytest.fixture
def repository(tmp_path):
    database_path = tmp_path / "dynamic-media-test.db"

    repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    return repository


def test_missing_state_returns_none(repository):
    assert repository.latest(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
    ) is None


def test_save_and_retrieve_state(repository):
    state = make_state()

    repository.save(state=state)

    restored = repository.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert restored == state


def test_preserves_multiple_tracks(repository):
    state = make_state()

    repository.save(state=state)

    restored = repository.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert len(restored.inventory.tracks) == 2
    assert restored.inventory.tracks[0].codec == "h264"
    assert restored.inventory.tracks[1].codec == "aac"


def test_newer_state_replaces_older(repository):
    earlier = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)

    older = make_state(
        observed_at=earlier,
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    newer = make_state(
        observed_at=earlier + timedelta(seconds=5),
        availability=EvidenceAvailability.AVAILABLE,
    )

    repository.save(state=older)
    repository.save(state=newer)

    restored = repository.latest(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
    )

    assert restored == newer


def test_older_state_cannot_replace_newer(repository):
    earlier = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)

    older = make_state(
        observed_at=earlier,
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    newer = make_state(
        observed_at=earlier + timedelta(seconds=5),
        availability=EvidenceAvailability.AVAILABLE,
    )

    repository.save(state=newer)
    repository.save(state=older)

    restored = repository.latest(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
    )

    assert restored == newer


def test_service_identity_isolation(repository):
    ejtv = make_state(service_id="ejtv")
    impact = make_state(
        service_id="impact",
        profile_id="impact-main",
    )

    repository.save(state=ejtv)
    repository.save(state=impact)

    assert repository.latest(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
    ) == ejtv

    assert repository.latest(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    ) == impact


def test_sqlite_table_exists_in_temporary_database(repository):
    with sqlite3.connect(repository.database_path) as connection:
        row = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'dynamic_media_current_state'
            """
        ).fetchone()

    assert row is not None



def test_repository_reopens_existing_database(tmp_path):
    database_path = tmp_path / "restart-test.db"

    first = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    state = make_state()
    first.save(state=state)

    second = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    restored = second.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert restored == state


def test_multitrack_inventory_survives_reopen(tmp_path):
    database_path = tmp_path / "multitrack-restart.db"

    first = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    state = make_state()
    first.save(state=state)

    second = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    restored = second.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert len(restored.inventory.tracks) == 2
    assert restored.inventory.tracks == state.inventory.tracks


def test_corrupt_json_is_rejected(repository):
    state = make_state()
    repository.save(state=state)

    with sqlite3.connect(repository.database_path) as connection:
        connection.execute(
            """
            UPDATE dynamic_media_current_state
            SET state_json = ?
            WHERE profile_id = ?
              AND service_id = ?
              AND path_name = ?
            """,
            (
                "{invalid-json",
                state.profile_id,
                state.service_id,
                state.path_name,
            ),
        )

    with pytest.raises(ValueError):
        repository.latest(
            profile_id=state.profile_id,
            service_id=state.service_id,
            path_name=state.path_name,
        )


def test_unsupported_version_is_rejected(repository):
    import json

    state = make_state()
    repository.save(state=state)

    with sqlite3.connect(repository.database_path) as connection:
        row = connection.execute(
            """
            SELECT state_json
            FROM dynamic_media_current_state
            WHERE profile_id = ?
              AND service_id = ?
              AND path_name = ?
            """,
            (
                state.profile_id,
                state.service_id,
                state.path_name,
            ),
        ).fetchone()

        payload = json.loads(row[0])
        payload["version"] = 999

        connection.execute(
            """
            UPDATE dynamic_media_current_state
            SET state_json = ?
            WHERE profile_id = ?
              AND service_id = ?
              AND path_name = ?
            """,
            (
                json.dumps(payload),
                state.profile_id,
                state.service_id,
                state.path_name,
            ),
        )

    with pytest.raises(ValueError):
        repository.latest(
            profile_id=state.profile_id,
            service_id=state.service_id,
            path_name=state.path_name,
        )


def test_older_observation_cannot_replace_after_reopen(tmp_path):
    database_path = tmp_path / "ordering-restart.db"

    first = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    baseline = datetime(
        2026, 11, 2, 12, 0, tzinfo=timezone.utc
    )

    newer = make_state(
        observed_at=baseline + timedelta(seconds=10),
    )

    older = make_state(
        observed_at=baseline,
        availability=EvidenceAvailability.UNAVAILABLE,
    )

    first.save(state=newer)

    second = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    second.save(state=older)

    restored = second.latest(
        profile_id=newer.profile_id,
        service_id=newer.service_id,
        path_name=newer.path_name,
    )

    assert restored == newer
