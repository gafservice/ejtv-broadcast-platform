"""RED contract for complete operational media health composition.

Availability and measured audiovisual quality are independent
operational conclusions.

Expected codec/profile conformance is not an input.

No capture, persistence, transport evaluation, or production wiring.
"""

import pytest

from app.domain.streaming.health import HealthStatus


@pytest.mark.parametrize(
    ("availability", "quality", "expected"),
    [
        (
            HealthStatus.HEALTHY,
            HealthStatus.HEALTHY,
            HealthStatus.HEALTHY,
        ),
        (
            HealthStatus.HEALTHY,
            HealthStatus.UNKNOWN,
            HealthStatus.UNKNOWN,
        ),
        (
            HealthStatus.DEGRADED,
            HealthStatus.UNKNOWN,
            HealthStatus.DEGRADED,
        ),
        (
            HealthStatus.HEALTHY,
            HealthStatus.DEGRADED,
            HealthStatus.DEGRADED,
        ),
        (
            HealthStatus.UNKNOWN,
            HealthStatus.HEALTHY,
            HealthStatus.UNKNOWN,
        ),
        (
            HealthStatus.UNKNOWN,
            HealthStatus.UNKNOWN,
            HealthStatus.UNKNOWN,
        ),
        (
            HealthStatus.CRITICAL,
            HealthStatus.UNKNOWN,
            HealthStatus.CRITICAL,
        ),
    ],
)
def test_operational_media_health_composition(
    availability,
    quality,
    expected,
):
    from app.domain.streaming.operational_media_health import (
        OperationalMediaHealthEvaluator,
    )

    result = OperationalMediaHealthEvaluator().evaluate_operational_status(
        availability_status=availability,
        quality_status=quality,
    )

    assert result is expected
