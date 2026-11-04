"""RED contract for optional dynamic media persistence."""

import inspect
from unittest.mock import Mock

from app.noc.current_state.dynamic_media_current_state_repository import (
    DynamicMediaCurrentStateRepository,
)
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentStateRepository,
)
from app.noc.runtime.media_operational_runtime import (
    MediaOperationalRuntime,
)
from app.noc.runtime.media_operational_cycle_runtime import (
    MediaOperationalCycleRuntime,
)


def make_valid_dependencies():
    # Constructor compatibility only:
    # create an instance of the required concrete type
    # without invoking operational processing dependencies.
    operational = object.__new__(MediaOperationalRuntime)

    repository = Mock(
        spec=MediaHealthCurrentStateRepository
    )

    return operational, repository


def test_cycle_accepts_optional_dynamic_repository():
    signature = inspect.signature(
        MediaOperationalCycleRuntime
    )

    assert "dynamic_media_repository" in signature.parameters

    parameter = signature.parameters[
        "dynamic_media_repository"
    ]

    assert parameter.default is None


def test_cycle_preserves_legacy_constructor():
    operational, repository = make_valid_dependencies()

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=repository,
        media_observation_repository=Mock(),
    )

    assert runtime is not None


def test_cycle_accepts_dynamic_repository_injection():
    operational, repository = make_valid_dependencies()
    dynamic_repository = Mock(
        spec=DynamicMediaCurrentStateRepository
    )

    runtime = MediaOperationalCycleRuntime(
        operational_runtime=operational,
        current_state_repository=repository,
        media_observation_repository=Mock(),
        dynamic_media_repository=dynamic_repository,
    )

    assert runtime is not None
