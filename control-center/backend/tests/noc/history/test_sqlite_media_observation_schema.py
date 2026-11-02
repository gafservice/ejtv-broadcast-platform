"""Schema contract for Media Observation current state.

ENG-013C — Media Observation Persistence

All databases created by these tests are temporary.
"""

from __future__ import annotations

import sqlite3

from app.noc.history.sqlite_database import (
    SCHEMA_VERSION,
    SQLiteHistoryDatabase,
)


TABLE = "media_observation_current_state"

EXPECTED_COLUMNS = {
    "profile_id",
    "service_id",
    "path_name",
    "observed_at",
    "observation_json",
}


def _schema_version(database_path):
    with sqlite3.connect(database_path) as connection:
        row = connection.execute(
            "SELECT version FROM schema_version LIMIT 1"
        ).fetchone()

    assert row is not None
    return int(row[0])


def _table_columns(database_path):
    with sqlite3.connect(database_path) as connection:
        return {
            row[1]
            for row in connection.execute(
                f"PRAGMA table_info({TABLE})"
            )
        }


def _primary_key(database_path):
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            f"PRAGMA table_info({TABLE})"
        ).fetchall()

    return [
        row[1]
        for row in sorted(rows, key=lambda item: item[5])
        if row[5] > 0
    ]


def test_schema_version_is_seven():
    assert SCHEMA_VERSION == 7


def test_new_database_contains_media_observation_table(tmp_path):
    path = tmp_path / "new.db"

    database = SQLiteHistoryDatabase(path)
    database.initialize()

    assert _schema_version(path) == 7
    assert _table_columns(path) == EXPECTED_COLUMNS


def test_media_observation_table_uses_full_identity_key(tmp_path):
    path = tmp_path / "identity.db"

    database = SQLiteHistoryDatabase(path)
    database.initialize()

    assert _primary_key(path) == [
        "profile_id",
        "service_id",
        "path_name",
    ]


def test_schema_initialization_is_idempotent(tmp_path):
    path = tmp_path / "repeat.db"

    database = SQLiteHistoryDatabase(path)

    database.initialize()
    database.initialize()

    assert _schema_version(path) == 7
    assert _table_columns(path) == EXPECTED_COLUMNS


def test_version_six_database_migrates_without_data_loss(tmp_path):
    path = tmp_path / "migration.db"

    database = SQLiteHistoryDatabase(path)

    with database.connect() as connection:
        database._create_schema_version_table(connection)

        for version in range(1, 7):
            getattr(
                database,
                f"_migrate_v{version}",
            )(connection)

        database._set_version(connection, 6)

        connection.execute(
            """
            INSERT INTO media_health_current_state (
                profile_id,
                service_id,
                path_name,
                observed_at,
                health_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "impact-main",
                "impact",
                "impact",
                "2026-10-30T12:00:00.000000+00:00",
                '{"existing":"preserved"}',
            ),
        )

        connection.commit()

    assert _schema_version(path) == 6

    database.initialize()

    assert _schema_version(path) == 7
    assert _table_columns(path) == EXPECTED_COLUMNS

    with sqlite3.connect(path) as connection:
        row = connection.execute(
            """
            SELECT health_json
            FROM media_health_current_state
            WHERE profile_id = ?
            """,
            ("impact-main",),
        ).fetchone()

    assert row == ('{"existing":"preserved"}',)
