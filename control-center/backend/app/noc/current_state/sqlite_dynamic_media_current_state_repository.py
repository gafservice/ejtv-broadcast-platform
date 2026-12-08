"""Isolated SQLite repository for dynamic media current state.

Development contract only. This repository is not wired into
the production NOC or its existing SQLite database.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    FrameRateObservation,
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
from app.noc.current_state.dynamic_media_current_state_repository import (
    DynamicMediaCurrentStateRepository,
)


class SQLiteDynamicMediaCurrentStateRepository(DynamicMediaCurrentStateRepository):
    """Persist the latest validated dynamic observation per identity."""

    VERSION = 1

    def __init__(self, *, database_path: Path) -> None:
        if not isinstance(database_path, Path):
            raise TypeError("database_path must be a Path")

        self.database_path = database_path

        if not database_path.parent.is_dir():
            raise ValueError(
                "database parent directory must already exist"
            )

        if database_path.exists() and not database_path.is_file():
            raise ValueError(
                "database_path must reference a regular file"
            )

        database_exists = database_path.exists()

        with sqlite3.connect(self.database_path) as connection:
            if database_exists:
                row = connection.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                      AND name = 'dynamic_media_current_state'
                    """
                ).fetchone()

                if row is None:
                    raise ValueError(
                        "existing database lacks dynamic media schema"
                    )

                columns = {
                    item[1]
                    for item in connection.execute(
                        "PRAGMA table_info(dynamic_media_current_state)"
                    ).fetchall()
                }

                required_columns = {
                    "profile_id",
                    "service_id",
                    "path_name",
                    "observed_at",
                    "state_json",
                }

                if not required_columns.issubset(columns):
                    raise ValueError(
                        "existing dynamic media schema is incompatible"
                    )

            else:
                connection.execute(
                    """
                    CREATE TABLE dynamic_media_current_state (
                        profile_id TEXT NOT NULL,
                        service_id TEXT NOT NULL,
                        path_name TEXT NOT NULL,
                        observed_at TEXT NOT NULL,
                        state_json TEXT NOT NULL,
                        PRIMARY KEY (
                            profile_id,
                            service_id,
                            path_name
                        )
                    )
                    """
                )

    @staticmethod
    def _normalize_identity(value: str, name: str) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string")

        normalized = value.strip()

        if not normalized:
            raise ValueError(f"{name} must not be blank")

        return normalized

    @classmethod
    def _encode(cls, state: DynamicMediaCurrentState) -> str:
        payload = {
            "version": cls.VERSION,
            "profile_id": state.profile_id,
            "service_id": state.service_id,
            "path_name": state.path_name,
            "observed_at": state.observed_at.isoformat(),
            "observation_id": state.observation_id,
            "inventory": {
                "observation_complete": (
                    state.inventory.observation_complete
                ),
                "tracks": [
                    {
                        "stream_index": track.stream_index,
                        "component_type": track.component_type,
                        "codec": track.codec,
                        "availability": track.availability.value,
                        "profile": track.profile,
                        "level": track.level,
                        "width": track.width,
                        "height": track.height,
                        "frame_rate": (
                            {
                                "numerator": track.frame_rate.numerator,
                                "denominator": track.frame_rate.denominator,
                            }
                            if track.frame_rate is not None
                            else None
                        ),
                        "sample_rate": track.sample_rate,
                        "channels": track.channels,
                        "channel_layout": track.channel_layout,
                        "bit_rate": track.bit_rate,
                        "pixel_format": track.pixel_format,
                    }
                    for track in state.inventory.tracks
                ],
            },
            "availability_health": {
                "status": state.availability_health.status.value,
                "components": [
                    {
                        "component_id": component.component_id,
                        "component_type": component.component_type,
                        "status": component.status.value,
                    }
                    for component
                    in state.availability_health.components
                ],
            },
        }

        return json.dumps(
            payload,
            separators=(",", ":"),
            sort_keys=True,
        )

    @classmethod
    def _decode(cls, raw: str) -> DynamicMediaCurrentState:
        payload = json.loads(raw)

        if payload["version"] != cls.VERSION:
            raise ValueError("unsupported dynamic media version")

        tracks = tuple(
            ObservedMediaTrack(
                stream_index=item["stream_index"],
                component_type=item["component_type"],
                codec=item["codec"],
                availability=EvidenceAvailability(
                    item["availability"]
                ),
                profile=item.get("profile"),
                level=item.get("level"),
                width=item.get("width"),
                height=item.get("height"),
                frame_rate=(
                    FrameRateObservation(
                        numerator=item["frame_rate"]["numerator"],
                        denominator=item["frame_rate"]["denominator"],
                    )
                    if item.get("frame_rate") is not None
                    else None
                ),
                sample_rate=item.get("sample_rate"),
                channels=item.get("channels"),
                channel_layout=item.get("channel_layout"),
                bit_rate=item.get("bit_rate"),
                pixel_format=item.get("pixel_format"),
            )
            for item in payload["inventory"]["tracks"]
        )

        inventory = ObservedMediaInventory(
            service_id=payload["service_id"],
            path_name=payload["path_name"],
            observation_complete=payload[
                "inventory"
            ]["observation_complete"],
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
            service_id=payload["service_id"],
            path_name=payload["path_name"],
            components=components,
        )

        stored_health = payload["availability_health"]

        if health.status.value != stored_health["status"]:
            raise ValueError(
                "stored aggregate availability is inconsistent"
            )

        actual_components = [
            {
                "component_id": component.component_id,
                "component_type": component.component_type,
                "status": component.status.value,
            }
            for component in health.components
        ]

        if actual_components != stored_health["components"]:
            raise ValueError(
                "stored component availability is inconsistent"
            )

        observed_at = datetime.fromisoformat(
            payload["observed_at"]
        )

        return DynamicMediaCurrentState(
            profile_id=payload["profile_id"],
            service_id=payload["service_id"],
            path_name=payload["path_name"],
            observed_at=observed_at,
            inventory=inventory,
            availability_health=health,
            observation_id=payload.get("observation_id"),
        )

    def save(self, *, state: DynamicMediaCurrentState) -> None:
        if not isinstance(state, DynamicMediaCurrentState):
            raise TypeError(
                "state must be DynamicMediaCurrentState"
            )

        payload = self._encode(state)

        with sqlite3.connect(self.database_path) as connection:
            connection.execute(
                """
                INSERT INTO dynamic_media_current_state (
                    profile_id,
                    service_id,
                    path_name,
                    observed_at,
                    state_json
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (
                    profile_id,
                    service_id,
                    path_name
                )
                DO UPDATE SET
                    observed_at = excluded.observed_at,
                    state_json = excluded.state_json
                WHERE
                    excluded.observed_at
                    >= dynamic_media_current_state.observed_at
                """,
                (
                    state.profile_id,
                    state.service_id,
                    state.path_name,
                    state.observed_at.astimezone(
                        timezone.utc
                    ).isoformat(timespec="microseconds"),
                    payload,
                ),
            )

    def latest(
        self,
        *,
        profile_id: str,
        service_id: str,
        path_name: str,
    ) -> DynamicMediaCurrentState | None:
        profile_id = self._normalize_identity(
            profile_id, "profile_id"
        )
        service_id = self._normalize_identity(
            service_id, "service_id"
        )
        path_name = self._normalize_identity(
            path_name, "path_name"
        )

        with sqlite3.connect(self.database_path) as connection:
            row = connection.execute(
                """
                SELECT state_json
                FROM dynamic_media_current_state
                WHERE profile_id = ?
                  AND service_id = ?
                  AND path_name = ?
                """,
                (profile_id, service_id, path_name),
            ).fetchone()

        if row is None:
            return None

        state = self._decode(row[0])

        if (
            state.profile_id != profile_id
            or state.service_id != service_id
            or state.path_name != path_name
        ):
            raise ValueError(
                "stored dynamic media identity mismatch"
            )

        return state
