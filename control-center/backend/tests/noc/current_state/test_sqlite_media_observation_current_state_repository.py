"""SQLite Media Observation current-state repository contract.

ENG-013C — ENC-014B

Tests use temporary SQLite databases only.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    EvidenceAvailability,
    InputMediaObservation,
    VideoTrackObservation,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
    MediaObservationCurrentStateRepository,
)
from app.noc.current_state.sqlite_media_observation_current_state_repository import (
    SQLiteMediaObservationCurrentStateRepository,
)
from app.noc.history.sqlite_database import SQLiteHistoryDatabase
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


BASE_TIME = datetime(
    2026, 10, 30, 12, 0, tzinfo=timezone.utc
)


def _repository(tmp_path):
    database = SQLiteHistoryDatabase(
        tmp_path / "noc-history.db"
    )

    database.initialize()

    return SQLiteMediaObservationCurrentStateRepository(
        database
    )


def _state(
    *,
    profile_id="impact-main",
    service_id="impact",
    path_name="impact",
    observed_at=BASE_TIME,
    video_codec="h264",
):
    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=BASE_TIME,
        ),
        instance_id=NodeInstanceId("instance-01"),
        service_id=service_id,
        path_name=path_name,
        observed_at=observed_at,
        container=None,
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec=video_codec,
        ),
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            sample_rate=48000,
            channels=2,
        ),
    )

    return MediaObservationCurrentState(
        profile_id=profile_id,
        service_id=service_id,
        path_name=path_name,
        observed_at=observed_at,
        observation=observation,
    )


def _latest(repository, state):
    return repository.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )


def test_repository_satisfies_current_state_port(tmp_path):
    repository = _repository(tmp_path)

    assert isinstance(
        repository,
        MediaObservationCurrentStateRepository,
    )


def test_latest_returns_none_for_unknown_identity(tmp_path):
    repository = _repository(tmp_path)

    assert repository.latest(
        profile_id="unknown-main",
        service_id="unknown",
        path_name="unknown",
    ) is None


def test_saved_observation_can_be_loaded(tmp_path):
    repository = _repository(tmp_path)
    state = _state()

    repository.save(state=state)

    assert _latest(repository, state) == state


def test_state_survives_repository_reconstruction(tmp_path):
    path = tmp_path / "noc-history.db"

    first_database = SQLiteHistoryDatabase(path)
    first_repository = (
        SQLiteMediaObservationCurrentStateRepository(
            first_database
        )
    )

    state = _state()
    first_repository.save(state=state)

    second_database = SQLiteHistoryDatabase(path)
    second_repository = (
        SQLiteMediaObservationCurrentStateRepository(
            second_database
        )
    )

    assert _latest(second_repository, state) == state


def test_newer_observation_replaces_older(tmp_path):
    repository = _repository(tmp_path)

    older = _state(
        observed_at=BASE_TIME,
        video_codec="h264",
    )

    newer = _state(
        observed_at=BASE_TIME + timedelta(seconds=5),
        video_codec="hevc",
    )

    repository.save(state=older)
    repository.save(state=newer)

    assert _latest(repository, newer) == newer


def test_older_observation_cannot_replace_newer(tmp_path):
    repository = _repository(tmp_path)

    newer = _state(
        observed_at=BASE_TIME + timedelta(seconds=5),
        video_codec="hevc",
    )

    older = _state(
        observed_at=BASE_TIME,
        video_codec="h264",
    )

    repository.save(state=newer)
    repository.save(state=older)

    assert _latest(repository, newer) == newer


def test_equal_timestamp_can_replace_current_observation(
    tmp_path,
):
    repository = _repository(tmp_path)

    first = _state(
        video_codec="h264",
    )

    replacement = _state(
        video_codec="hevc",
    )

    repository.save(state=first)
    repository.save(state=replacement)

    assert _latest(repository, replacement) == replacement


def test_observations_are_isolated_by_full_identity(tmp_path):
    repository = _repository(tmp_path)

    states = (
        _state(
            profile_id="impact-main",
            service_id="impact",
            path_name="impact",
        ),
        _state(
            profile_id="impact-backup",
            service_id="impact",
            path_name="impact",
        ),
        _state(
            profile_id="impact-main",
            service_id="impact-backup",
            path_name="impact",
        ),
        _state(
            profile_id="impact-main",
            service_id="impact",
            path_name="impact-backup",
        ),
    )

    for state in states:
        repository.save(state=state)

    for state in states:
        assert _latest(repository, state) == state



def test_repository_persists_utc_timestamp_without_temporal_rollback(
    tmp_path,
):
    """UTC timestamps remain canonical and older states cannot win."""

    repository = _repository(tmp_path)

    earlier = _state(
        observed_at=BASE_TIME,
        video_codec="h264",
    )

    later = _state(
        observed_at=BASE_TIME + timedelta(minutes=30),
        video_codec="hevc",
    )

    repository.save(state=earlier)
    repository.save(state=later)
    repository.save(state=earlier)

    loaded = _latest(repository, later)

    assert loaded == later
    assert loaded.observed_at.utcoffset() == timedelta(0)

    database = SQLiteHistoryDatabase(
        tmp_path / "noc-history.db"
    )

    with database.connect() as connection:
        row = connection.execute(
            """
            SELECT observed_at
            FROM media_observation_current_state
            WHERE profile_id = ?
              AND service_id = ?
              AND path_name = ?
            """,
            (
                later.profile_id,
                later.service_id,
                later.path_name,
            ),
        ).fetchone()

    assert row is not None

    stored = datetime.fromisoformat(
        row["observed_at"]
    )

    assert stored == later.observed_at
    assert stored.utcoffset() == timedelta(0)
