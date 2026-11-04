"""RED contract for observation-based operational media health.

Operational availability must not depend on expected media profiles.
This contract evaluates track availability only, not audiovisual quality.
"""

import pytest

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability
from app.domain.streaming.operational_media_health import (
    OperationalMediaHealthEvaluator,
)


@pytest.mark.parametrize(
    ("availability", "expected_status"),
    [
        (EvidenceAvailability.AVAILABLE, HealthStatus.HEALTHY),
        (EvidenceAvailability.UNAVAILABLE, HealthStatus.DEGRADED),
        (EvidenceAvailability.INSUFFICIENT, HealthStatus.UNKNOWN),
        (EvidenceAvailability.NOT_APPLICABLE, HealthStatus.UNKNOWN),
    ],
)
def test_operational_track_availability(
    availability,
    expected_status,
):
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_track_availability(
        availability=availability,
    )

    assert result is expected_status


def test_operational_evaluator_does_not_require_expected_profile():
    evaluator = OperationalMediaHealthEvaluator()

    result = evaluator.evaluate_track_availability(
        availability=EvidenceAvailability.AVAILABLE,
    )

    assert result is HealthStatus.HEALTHY
