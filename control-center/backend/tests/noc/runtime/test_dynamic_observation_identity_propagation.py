"""Contract for propagating FFprobe capture identity into runtime.

No streaming connections, database operations or production activation.
"""

import inspect
from dataclasses import fields

from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntime,
    MediaObservationRuntimeProfileResult,
)


def test_profile_result_exposes_optional_observation_identity():
    declared = {
        field.name: field
        for field in fields(MediaObservationRuntimeProfileResult)
    }

    assert "dynamic_observation_id" in declared

    field = declared["dynamic_observation_id"]

    assert field.default is None


def test_runtime_reads_identity_from_dual_capture():
    source = inspect.getsource(MediaObservationRuntime.run_once)

    assert "dual_result.observation_id" in source


def test_runtime_propagates_identity_into_profile_result():
    source = inspect.getsource(MediaObservationRuntime.run_once)

    assert "dynamic_observation_id=dynamic_observation_id" in source


def test_runtime_preserves_legacy_optional_path():
    source = inspect.getsource(MediaObservationRuntime.run_once)

    assert "dynamic_observation_id = None" in source
