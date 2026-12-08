"""RED contract for safe operational media projection.

Dynamic availability is not proof of complete audiovisual quality.
Conformance is not an operational quality substitute.
"""

import pytest

from app.domain.streaming.health import HealthStatus


@pytest.mark.parametrize(
    ("availability", "expected"),
    [
        (HealthStatus.HEALTHY, HealthStatus.UNKNOWN),
        (HealthStatus.DEGRADED, HealthStatus.DEGRADED),
        (HealthStatus.UNKNOWN, HealthStatus.UNKNOWN),
        (HealthStatus.CRITICAL, HealthStatus.CRITICAL),
    ],
)
def test_operational_projection_without_quality_evidence(
    availability,
    expected,
):
    from app.domain.streaming.operational_media_health import (
        OperationalMediaHealthEvaluator,
    )

    result = (
        OperationalMediaHealthEvaluator()
        .evaluate_operational_status(
            availability_status=availability,
            quality_status=HealthStatus.UNKNOWN,
        )
    )

    assert result is expected
