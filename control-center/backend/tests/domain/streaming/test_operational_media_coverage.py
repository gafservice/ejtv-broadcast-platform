"""Coverage and applicability contract for operational media evidence."""

import pytest

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.operational_media_evidence_composer import (
    OperationalMediaEvidence,
)

from app.domain.streaming.operational_media_coverage import (
    OperationalMediaCoverageRequirement,
    OperationalMediaCoverageEvaluator,
)


def requirement(
    dimension,
    *,
    required=True,
    applicable=True,
    supported=True,
):
    return OperationalMediaCoverageRequirement(
        dimension=dimension,
        required=required,
        applicable=applicable,
        supported=supported,
    )


def evidence(dimension, status):
    return OperationalMediaEvidence(
        dimension=dimension,
        status=status,
    )


def test_required_healthy_measurements_are_healthy():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=(
            requirement("track_availability"),
            requirement("continuity"),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.HEALTHY),
            evidence("continuity", HealthStatus.HEALTHY),
        ),
    )

    assert result.status is HealthStatus.HEALTHY


def test_missing_required_measurement_is_unknown():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="ejtv",
        requirements=(
            requirement("track_availability"),
            requirement("continuity"),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.HEALTHY),
        ),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_unsupported_required_measurement_is_unknown():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="enlace",
        requirements=(
            requirement("track_availability"),
            requirement(
                "freeze_detection",
                supported=False,
            ),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.HEALTHY),
        ),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_non_applicable_measurement_is_excluded():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=(
            requirement("track_availability"),
            requirement(
                "audio_silence",
                applicable=False,
            ),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.HEALTHY),
        ),
    )

    assert result.status is HealthStatus.HEALTHY


def test_optional_unknown_does_not_degrade_required_health():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=(
            requirement("track_availability"),
            requirement(
                "experimental_metric",
                required=False,
            ),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.HEALTHY),
            evidence("experimental_metric", HealthStatus.UNKNOWN),
        ),
    )

    assert result.status is HealthStatus.HEALTHY


def test_required_degraded_overrides_missing_measurement():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="ejtv",
        requirements=(
            requirement("track_availability"),
            requirement("continuity"),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.DEGRADED),
        ),
    )

    assert result.status is HealthStatus.DEGRADED


def test_critical_evidence_takes_priority():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=(
            requirement("track_availability"),
            requirement("continuity"),
        ),
        evidence=(
            evidence("track_availability", HealthStatus.CRITICAL),
            evidence("continuity", HealthStatus.UNKNOWN),
        ),
    )

    assert result.status is HealthStatus.CRITICAL


def test_no_requirements_cannot_be_certified_healthy():
    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=(),
        evidence=(),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_duplicate_requirements_rejected():
    with pytest.raises(ValueError):
        OperationalMediaCoverageEvaluator().evaluate(
            service_id="impact",
            requirements=(
                requirement("continuity"),
                requirement("continuity"),
            ),
            evidence=(),
        )


def test_unrecognized_evidence_rejected():
    with pytest.raises(ValueError):
        OperationalMediaCoverageEvaluator().evaluate(
            service_id="impact",
            requirements=(
                requirement("track_availability"),
            ),
            evidence=(
                evidence("unknown_metric", HealthStatus.HEALTHY),
            ),
        )


def test_result_preserves_requirements_and_evidence():
    requirements = (
        requirement("track_availability"),
    )
    observations = (
        evidence("track_availability", HealthStatus.HEALTHY),
    )

    result = OperationalMediaCoverageEvaluator().evaluate(
        service_id="impact",
        requirements=requirements,
        evidence=observations,
    )

    assert result.requirements == requirements
    assert result.evidence == observations
