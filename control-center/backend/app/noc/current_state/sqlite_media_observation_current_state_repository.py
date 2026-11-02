"""SQLite repository for normalized media observation current state.

ENG-013C — Media Observation Current State

Stores the latest known audiovisual observation for each configured
profile/service/path identity.

This is a current-state projection, not immutable operational history.

Media observations remain independent of stabilized Media Health.
"""

from __future__ import annotations

from datetime import datetime

from app.noc.current_state.media_observation_codec import (
    MediaObservationCodec,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
    MediaObservationCurrentStateRepository,
)
from app.noc.history.sqlite_database import (
    SQLiteHistoryDatabase,
)


class SQLiteMediaObservationCurrentStateRepository(
    MediaObservationCurrentStateRepository
):
    """Persist the latest normalized media observation in SQLite."""

    def __init__(
        self,
        database: SQLiteHistoryDatabase,
    ) -> None:
        if not isinstance(
            database,
            SQLiteHistoryDatabase,
        ):
            raise TypeError(
                "database must be a SQLiteHistoryDatabase"
            )

        self._database = database
        self._database.initialize()

    def save(
        self,
        *,
        state: MediaObservationCurrentState,
    ) -> None:
        if not isinstance(
            state,
            MediaObservationCurrentState,
        ):
            raise TypeError(
                "state must be a MediaObservationCurrentState"
            )

        observed_at = state.observed_at.isoformat(
            timespec="microseconds"
        )

        payload = MediaObservationCodec.encode(
            state.observation
        )

        with self._database.connect() as connection:
            connection.execute(
                """
                INSERT INTO media_observation_current_state (
                    profile_id,
                    service_id,
                    path_name,
                    observed_at,
                    observation_json
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(
                    profile_id,
                    service_id,
                    path_name
                )
                DO UPDATE SET
                    observed_at = excluded.observed_at,
                    observation_json = excluded.observation_json
                WHERE
                    excluded.observed_at
                    >= media_observation_current_state.observed_at
                """,
                (
                    state.profile_id,
                    state.service_id,
                    state.path_name,
                    observed_at,
                    payload,
                ),
            )

    def latest(
        self,
        *,
        profile_id: str,
        service_id: str,
        path_name: str,
    ) -> MediaObservationCurrentState | None:
        profile_id = self._normalize_identity(
            profile_id,
            "profile_id",
        )

        service_id = self._normalize_identity(
            service_id,
            "service_id",
        )

        path_name = self._normalize_identity(
            path_name,
            "path_name",
        )

        with self._database.connect() as connection:
            row = connection.execute(
                """
                SELECT
                    observed_at,
                    observation_json
                FROM media_observation_current_state
                WHERE profile_id = ?
                  AND service_id = ?
                  AND path_name = ?
                """,
                (
                    profile_id,
                    service_id,
                    path_name,
                ),
            ).fetchone()

        if row is None:
            return None

        observation = MediaObservationCodec.decode(
            row["observation_json"]
        )

        return MediaObservationCurrentState(
            profile_id=profile_id,
            service_id=service_id,
            path_name=path_name,
            observed_at=self._decode_datetime(
                row["observed_at"]
            ),
            observation=observation,
        )

    @staticmethod
    def _normalize_identity(
        value: str,
        field_name: str,
    ) -> str:
        if not isinstance(value, str):
            raise TypeError(
                f"{field_name} must be a string"
            )

        normalized = value.strip()

        if not normalized:
            raise ValueError(
                f"{field_name} must not be blank"
            )

        return normalized

    @staticmethod
    def _decode_datetime(
        value: object,
    ) -> datetime:
        if not isinstance(value, str):
            raise ValueError(
                "observed_at must be a string"
            )

        return datetime.fromisoformat(value)
