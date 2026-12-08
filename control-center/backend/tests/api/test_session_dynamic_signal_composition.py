"""Dynamic Signal Health production composition contract.

No application startup, FFprobe, network or production SQLite.
"""

from types import SimpleNamespace

import pytest

import app.api.dependencies as dependencies


@pytest.mark.parametrize("enabled", [False, True])
def test_session_signal_repository_selection(
    monkeypatch,
    enabled,
):
    captured = {}
    calls = {
        "legacy": 0,
        "dynamic": 0,
    }

    legacy_repository = object()
    dynamic_repository = object()

    settings = SimpleNamespace(
        dynamic_media_enabled=enabled,
        node_network_policy_path="synthetic-policy.yaml",
        media_health_freshness_max_age_seconds=30.0,
    )

    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: settings,
    )

    monkeypatch.setattr(
        dependencies,
        "NodeMediaProfileLoader",
        lambda: SimpleNamespace(
            load=lambda path: (),
        ),
    )

    def legacy_factory():
        calls["legacy"] += 1
        return legacy_repository

    def dynamic_factory():
        calls["dynamic"] += 1
        return dynamic_repository

    monkeypatch.setattr(
        dependencies,
        "get_media_health_current_state_repository",
        legacy_factory,
    )

    monkeypatch.setattr(
        dependencies,
        "get_dynamic_media_current_state_repository",
        dynamic_factory,
    )

    factory_names = (
        "get_mediamtx_adapter",
        "get_mediamtx_session_adapter",
        "get_streaming_service",
        "get_session_operational_runtime",
        "get_signal_health_operational_runtime",
        "get_signal_health_current_state_repository",
        "get_signal_health_transition_detector",
        "get_signal_health_transition_event_service",
        "get_signal_health_transition_alarm_service",
    )

    for name in factory_names:
        monkeypatch.setattr(
            dependencies,
            name,
            lambda: object(),
        )

    sentinel = object()

    def fake_runtime(**kwargs):
        captured.update(kwargs)
        return sentinel

    monkeypatch.setattr(
        dependencies,
        "SessionObservationRuntime",
        fake_runtime,
    )

    builder = dependencies.get_session_observation_runtime
    builder.cache_clear()

    try:
        result = builder()
    finally:
        builder.cache_clear()

    assert result is sentinel

    if enabled:
        assert captured["signal_media_mode"] == "dynamic"
        assert (
            captured["dynamic_media_current_state_repository"]
            is dynamic_repository
        )
        assert calls["dynamic"] == 1
        assert calls["legacy"] == 0

        assert (
            captured["signal_media_max_age_seconds"]
            == 30.0
        )
    else:
        assert (
            captured.get("signal_media_mode", "legacy")
            == "legacy"
        )
        assert (
            captured.get(
                "dynamic_media_current_state_repository"
            )
            is None
        )
        assert calls["dynamic"] == 0
        assert calls["legacy"] == 1
        assert (
            captured["media_health_current_state_repository"]
            is legacy_repository
        )
