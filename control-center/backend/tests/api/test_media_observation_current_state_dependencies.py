"""Composition-root contract for Media Observation current state.

ENG-013C — ENC-016B.2

The productive dependency graph must expose one shared SQLite-backed
Media Observation repository and inject it into the operational cycle.

Tests do not start the application or use the operational database.
"""

from __future__ import annotations

from unittest.mock import Mock

import app.api.dependencies as dependencies

from app.noc.current_state.sqlite_media_observation_current_state_repository import (
    SQLiteMediaObservationCurrentStateRepository,
)
from app.noc.history.sqlite_database import SQLiteHistoryDatabase


def test_dependencies_exposes_media_observation_repository_builder():
    assert hasattr(
        dependencies,
        "get_media_observation_current_state_repository",
    )


def test_media_observation_repository_builder_is_cached():
    builder = (
        dependencies.get_media_observation_current_state_repository
    )

    assert hasattr(builder, "cache_info")
    assert hasattr(builder, "cache_clear")


def test_media_observation_repository_uses_shared_history_database(
    monkeypatch,
    tmp_path,
):
    database = SQLiteHistoryDatabase(
        tmp_path / "noc-history.db"
    )

    calls = []

    def fake_database():
        calls.append("database")
        return database

    monkeypatch.setattr(
        dependencies,
        "get_noc_history_database",
        fake_database,
    )

    builder = (
        dependencies.get_media_observation_current_state_repository
    )

    builder.cache_clear()

    try:
        repository = builder()
    finally:
        builder.cache_clear()

    assert isinstance(
        repository,
        SQLiteMediaObservationCurrentStateRepository,
    )

    assert repository._database is database
    assert calls == ["database"]


def test_media_operational_cycle_receives_shared_observation_repository(
    monkeypatch,
):
    observation_repository = object()
    health_repository = object()
    operational_runtime = object()

    monkeypatch.setattr(
        dependencies,
        "get_media_observation_current_state_repository",
        lambda: observation_repository,
        raising=False,
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_health_current_state_repository",
        lambda: health_repository,
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_operational_runtime",
        lambda: operational_runtime,
    )

    captured = {}

    class FakeCycleRuntime:
        def __init__(
            self,
            *,
            operational_runtime,
            current_state_repository,
            media_observation_repository,
            dynamic_media_repository=None,
        ):
            captured["operational_runtime"] = (
                operational_runtime
            )
            captured["current_state_repository"] = (
                current_state_repository
            )
            captured["media_observation_repository"] = (
                media_observation_repository
            )

    monkeypatch.setattr(
        dependencies,
        "MediaOperationalCycleRuntime",
        FakeCycleRuntime,
    )

    builder = dependencies.get_media_operational_cycle_runtime
    builder.cache_clear()

    try:
        runtime = builder()
    finally:
        builder.cache_clear()

    assert isinstance(runtime, FakeCycleRuntime)

    assert (
        captured["operational_runtime"]
        is operational_runtime
    )

    assert (
        captured["current_state_repository"]
        is health_repository
    )

    assert (
        captured["media_observation_repository"]
        is observation_repository
    )
