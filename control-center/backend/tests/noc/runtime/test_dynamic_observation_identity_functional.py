"""Functional observation identity propagation tests.

All dependencies are synthetic.
No streams, persistence or production services are accessed.
"""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntime,
)


NOW = datetime(
    2026, 11, 4, 14, 0,
    tzinfo=timezone.utc,
)


def make_runtime(*, dual=True):
    runtime = object.__new__(MediaObservationRuntime)

    profile = SimpleNamespace(
        profile_id="enlace-main",
        service_id="enlace",
        path_name="enlace",
    )

    runtime._profiles = (profile,)

    runtime._source_resolver = Mock()
    runtime._source_resolver.resolve.return_value = (
        "synthetic://enlace"
    )

    runtime._observer = Mock()
    runtime._observer.observe.return_value = (
        SimpleNamespace(service_id="enlace")
    )

    runtime._media_evaluator = Mock()
    runtime._media_evaluator.evaluate.return_value = (
        "synthetic-evaluation"
    )

    runtime._health_evaluator = Mock()
    runtime._health_evaluator.evaluate.return_value = (
        "synthetic-health"
    )

    runtime._stabilizer = Mock()
    runtime._stabilizer.stabilize.return_value = (
        "synthetic-stabilized-health"
    )

    runtime._operational_cycle_runtime = Mock()

    if dual:
        counter = {"value": 0}

        def observe(**kwargs):
            counter["value"] += 1

            return SimpleNamespace(
                observation=SimpleNamespace(
                    service_id="enlace"
                ),
                inventory=SimpleNamespace(
                    service_id="enlace"
                ),
                observation_id=(
                    f"synthetic-capture-{counter['value']}"
                ),
            )

        runtime._dual_observer = Mock()
        runtime._dual_observer.observe.side_effect = observe
    else:
        runtime._dual_observer = None

    return runtime


def execute(runtime):
    return runtime.run_once(
        node_id="synthetic-node",
        instance_id="synthetic-instance",
        observed_at=NOW,
    )


def test_dual_capture_identity_reaches_profile_result():
    runtime = make_runtime()

    result = execute(runtime)

    assert len(result.profiles) == 1

    profile_result = result.profiles[0]

    assert (
        profile_result.dynamic_observation_id
        == "synthetic-capture-1"
    )

    assert profile_result.dynamic_inventory is not None

    runtime._dual_observer.observe.assert_called_once()
    runtime._observer.observe.assert_not_called()


def test_consecutive_captures_keep_distinct_identities():
    runtime = make_runtime()

    first = execute(runtime)
    second = execute(runtime)

    first_id = first.profiles[0].dynamic_observation_id
    second_id = second.profiles[0].dynamic_observation_id

    assert first_id == "synthetic-capture-1"
    assert second_id == "synthetic-capture-2"
    assert first_id != second_id

    assert runtime._dual_observer.observe.call_count == 2
    runtime._observer.observe.assert_not_called()


def test_legacy_observer_has_no_dynamic_identity():
    runtime = make_runtime(dual=False)

    result = execute(runtime)

    assert len(result.profiles) == 1

    profile_result = result.profiles[0]

    assert profile_result.dynamic_observation_id is None
    assert profile_result.dynamic_inventory is None

    runtime._observer.observe.assert_called_once()


def test_operational_processor_receives_same_identity():
    runtime = make_runtime()

    result = execute(runtime)

    runtime._operational_cycle_runtime.process_cycle.assert_called_once()

    kwargs = (
        runtime._operational_cycle_runtime
        .process_cycle.call_args.kwargs
    )

    delivered = kwargs["observation_result"]

    assert delivered is result

    assert (
        delivered.profiles[0].dynamic_observation_id
        == "synthetic-capture-1"
    )

    assert (
        delivered.profiles[0].dynamic_inventory
        is result.profiles[0].dynamic_inventory
    )
