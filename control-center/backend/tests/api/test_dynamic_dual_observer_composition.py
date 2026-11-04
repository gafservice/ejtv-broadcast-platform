"""Verify conditional dual observation composition.

No physical FFprobe invocation, stream connection, or SQLite writes.
"""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.api.dependencies as dependencies


@pytest.mark.parametrize("enabled", [False, True])
def test_dual_observer_composition_shares_one_runner(
    monkeypatch,
    enabled,
):
    runners = []
    legacy_observers = []
    dual_observers = []
    captured = {}

    class FakeRunner:
        def __init__(self, **kwargs):
            self.calls = 0
            runners.append(self)

        def __call__(self, source):
            self.calls += 1
            return {"streams": []}

    class FakeLegacyObserver:
        def __init__(self, *, probe):
            self.probe = probe
            legacy_observers.append(self)

    class FakeDualObserver:
        def __init__(self, *, probe):
            self.probe = probe
            dual_observers.append(self)

    class FakeRuntime:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    settings = SimpleNamespace(
        dynamic_media_enabled=enabled,
        node_network_policy_path="synthetic-policy.yaml",
        media_health_degradation_seconds=10.0,
        media_health_recovery_seconds=5.0,
    )

    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: settings,
    )

    monkeypatch.setattr(
        dependencies,
        "FFprobeRunner",
        FakeRunner,
    )

    monkeypatch.setattr(
        dependencies,
        "FFprobeMediaObserver",
        FakeLegacyObserver,
    )

    monkeypatch.setattr(
        dependencies,
        "FFprobeDualObservation",
        FakeDualObserver,
    )

    monkeypatch.setattr(
        dependencies,
        "NodeMediaProfileLoader",
        lambda: SimpleNamespace(
            load=lambda path: ()
        ),
    )

    monkeypatch.setattr(
        dependencies,
        "MediaHealthStabilizer",
        lambda **kwargs: object(),
    )

    monkeypatch.setattr(
        dependencies,
        "MediaObservationRuntime",
        FakeRuntime,
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_observation_source_resolver",
        lambda: object(),
    )

    monkeypatch.setattr(
        dependencies,
        "get_media_operational_cycle_runtime",
        lambda: object(),
    )

    builder = dependencies.get_media_observation_runtime
    builder.cache_clear()

    try:
        builder()
    finally:
        builder.cache_clear()

    assert len(runners) == 1
    assert len(legacy_observers) == 1

    runner = runners[0]
    legacy = legacy_observers[0]

    assert legacy.probe is runner

    if enabled:
        assert len(dual_observers) == 1

        dual = dual_observers[0]

        assert dual.probe is runner
        assert captured["dual_observer"] is dual

        # Composition itself must not invoke FFprobe.
        assert runner.calls == 0

        # A single explicit synthetic invocation.
        runner("synthetic://service")

        assert runner.calls == 1

    else:
        assert dual_observers == []
        assert captured["dual_observer"] is None
        assert runner.calls == 0


def test_default_configuration_disables_dynamic_media():
    from app.core.config import Settings

    assert (
        Settings.model_fields[
            "dynamic_media_enabled"
        ].default
        is False
    )
