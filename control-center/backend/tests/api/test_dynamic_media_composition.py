"""Dynamic Media composition contracts.

These tests never start the application, execute FFprobe,
connect to streams, or access production SQLite.
"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.api.dependencies as dependencies

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
)


def _settings(*, enabled: bool, database_path: Path):
    return SimpleNamespace(
        dynamic_media_enabled=enabled,
        dynamic_media_database_path=str(database_path),
    )


def test_disabled_mode_does_not_build_dynamic_repository(
    monkeypatch,
    tmp_path,
):
    settings = _settings(
        enabled=False,
        database_path=tmp_path / "dynamic.db",
    )

    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: settings,
    )

    def forbidden_repository():
        raise AssertionError(
            "Disabled mode must not build dynamic repository"
        )

    monkeypatch.setattr(
        dependencies,
        "get_dynamic_media_current_state_repository",
        forbidden_repository,
        raising=False,
    )

    cycle = Mock()

    monkeypatch.setattr(
        dependencies,
        "MediaOperationalCycleRuntime",
        lambda **kwargs: cycle,
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_operational_runtime",
        Mock(),
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_health_current_state_repository",
        Mock(),
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_observation_current_state_repository",
        Mock(),
    )

    builder = dependencies.get_media_operational_cycle_runtime
    builder.cache_clear()

    try:
        result = builder()
    finally:
        builder.cache_clear()

    assert result is cycle
    assert not (tmp_path / "dynamic.db").exists()


def test_enabled_mode_injects_dynamic_repository(
    monkeypatch,
    tmp_path,
):
    settings = _settings(
        enabled=True,
        database_path=tmp_path / "dynamic.db",
    )

    repository = object()
    captured = {}

    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: settings,
    )

    monkeypatch.setattr(
        dependencies,
        "get_dynamic_media_current_state_repository",
        lambda: repository,
        raising=False,
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_operational_runtime",
        Mock(),
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_health_current_state_repository",
        Mock(),
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_observation_current_state_repository",
        Mock(),
    )

    def fake_cycle(**kwargs):
        captured.update(kwargs)
        return Mock()

    monkeypatch.setattr(
        dependencies,
        "MediaOperationalCycleRuntime",
        fake_cycle,
    )

    builder = dependencies.get_media_operational_cycle_runtime
    builder.cache_clear()

    try:
        builder()
    finally:
        builder.cache_clear()

    assert (
        captured["dynamic_media_repository"]
        is repository
    )


def test_dynamic_repository_factory_uses_isolated_path(
    monkeypatch,
    tmp_path,
):
    database_path = tmp_path / "dynamic-media.db"

    settings = _settings(
        enabled=True,
        database_path=database_path,
    )

    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: settings,
    )

    builder = getattr(
        dependencies,
        "get_dynamic_media_current_state_repository",
        None,
    )

    assert builder is not None

    if hasattr(builder, "cache_clear"):
        builder.cache_clear()

    try:
        repository = builder()
    finally:
        if hasattr(builder, "cache_clear"):
            builder.cache_clear()

    assert isinstance(
        repository,
        SQLiteDynamicMediaCurrentStateRepository,
    )

    assert repository.database_path == database_path
    assert database_path.exists()


def test_dual_observer_available_for_composition():
    assert FFprobeDualObservation is not None
