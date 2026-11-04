"""RED contract for extensible observed media components.

This contract evaluates availability of explicitly supplied
components without assuming a fixed video/audio topology.

A HEALTHY aggregate describes availability only, not complete
audiovisual quality or observation coverage.
"""

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
    OperationalMediaComponent,
    OperationalMediaComponentHealth,
)


def component(
    component_id,
    component_type,
    availability,
):
    return OperationalMediaComponent(
        component_id=component_id,
        component_type=component_type,
        availability=availability,
    )


@pytest.mark.parametrize(
    ("components", "expected"),
    [
        (
            (
                component(
                    "audio-1",
                    "audio",
                    EvidenceAvailability.AVAILABLE,
                ),
            ),
            HealthStatus.HEALTHY,
        ),
        (
            (
                component(
                    "video-1",
                    "video",
                    EvidenceAvailability.AVAILABLE,
                ),
            ),
            HealthStatus.HEALTHY,
        ),
        (
            (
                component(
                    "video-1",
                    "video",
                    EvidenceAvailability.AVAILABLE,
                ),
                component(
                    "audio-1",
                    "audio",
                    EvidenceAvailability.AVAILABLE,
                ),
                component(
                    "audio-2",
                    "audio",
                    EvidenceAvailability.AVAILABLE,
                ),
            ),
            HealthStatus.HEALTHY,
        ),
        (
            (
                component(
                    "video-1",
                    "video",
                    EvidenceAvailability.AVAILABLE,
                ),
                component(
                    "audio-1",
                    "audio",
                    EvidenceAvailability.UNAVAILABLE,
                ),
            ),
            HealthStatus.DEGRADED,
        ),
        (
            (
                component(
                    "video-1",
                    "video",
                    EvidenceAvailability.AVAILABLE,
                ),
                component(
                    "data-1",
                    "data",
                    EvidenceAvailability.INSUFFICIENT,
                ),
            ),
            HealthStatus.UNKNOWN,
        ),
        (
            (),
            HealthStatus.UNKNOWN,
        ),
    ],
)
def test_dynamic_component_aggregation(
    components,
    expected,
):
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_components(
        service_id="test-service",
        path_name="test",
        components=components,
    )

    assert result.status is expected
    assert result.service_id == "test-service"
    assert result.path_name == "test"
    assert len(result.components) == len(components)


def test_multiple_tracks_preserve_individual_identity():
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_components(
        service_id="multiaudio",
        path_name="multiaudio",
        components=(
            component(
                "audio-es",
                "audio",
                EvidenceAvailability.AVAILABLE,
            ),
            component(
                "audio-en",
                "audio",
                EvidenceAvailability.UNAVAILABLE,
            ),
        ),
    )

    assert len(result.components) == 2

    assert isinstance(
        result.components[0],
        OperationalMediaComponentHealth,
    )

    assert result.components[0].component_id == "audio-es"
    assert result.components[1].component_id == "audio-en"

    assert result.components[0].status is HealthStatus.HEALTHY
    assert result.components[1].status is HealthStatus.DEGRADED

    assert result.status is HealthStatus.DEGRADED


def test_future_component_type_is_not_hardcoded():
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_components(
        service_id="future",
        path_name="future",
        components=(
            component(
                "metadata-1",
                "timed_metadata",
                EvidenceAvailability.AVAILABLE,
            ),
        ),
    )

    assert result.status is HealthStatus.HEALTHY
    assert result.components[0].component_type == "timed_metadata"


def test_duplicate_component_ids_are_rejected():
    evaluator = OperationalMediaHealthEvaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate_components(
            service_id="duplicate",
            path_name="duplicate",
            components=(
                component(
                    "audio-1",
                    "audio",
                    EvidenceAvailability.AVAILABLE,
                ),
                component(
                    "audio-1",
                    "audio",
                    EvidenceAvailability.AVAILABLE,
                ),
            ),
        )


def test_component_requires_valid_identity():
    with pytest.raises(ValueError):
        component(
            "",
            "audio",
            EvidenceAvailability.AVAILABLE,
        )
