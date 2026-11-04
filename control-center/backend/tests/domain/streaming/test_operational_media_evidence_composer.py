"""Operational media evidence composition contract.

This contract combines operational measurements only.

It must not:
- compare expected codecs;
- infer unmeasured quality;
- inspect streams;
- write databases;
- generate alarms.
"""

import pytest

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.operational_media_evidence_composer import (
    OperationalMediaEvidence,
    OperationalMediaEvidenceComposer,
)


def evidence(
    name,
    status,
    *,
    applicable=True,
):
    return OperationalMediaEvidence(
        dimension=name,
        status=status,
        applicable=applicable,
    )


def test_all_required_evidence_healthy():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="impact",
        evidence=(
            evidence(
                "track_availability",
                HealthStatus.HEALTHY,
            ),
            evidence(
                "continuity",
                HealthStatus.HEALTHY,
            ),
            evidence(
                "audio_silence",
                HealthStatus.HEALTHY,
            ),
        ),
    )

    assert result.status is HealthStatus.HEALTHY
    assert result.service_id == "impact"


def test_unknown_prevents_false_healthy():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="ejtv",
        evidence=(
            evidence(
                "track_availability",
                HealthStatus.HEALTHY,
            ),
            evidence(
                "continuity",
                HealthStatus.UNKNOWN,
            ),
        ),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_degraded_takes_priority_over_unknown():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="enlace",
        evidence=(
            evidence(
                "track_availability",
                HealthStatus.DEGRADED,
            ),
            evidence(
                "continuity",
                HealthStatus.UNKNOWN,
            ),
        ),
    )

    assert result.status is HealthStatus.DEGRADED


def test_critical_takes_priority():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="impact",
        evidence=(
            evidence(
                "track_availability",
                HealthStatus.HEALTHY,
            ),
            evidence(
                "continuity",
                HealthStatus.CRITICAL,
            ),
            evidence(
                "audio_silence",
                HealthStatus.UNKNOWN,
            ),
        ),
    )

    assert result.status is HealthStatus.CRITICAL


def test_not_applicable_dimension_is_excluded():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="impact",
        evidence=(
            evidence(
                "track_availability",
                HealthStatus.HEALTHY,
            ),
            evidence(
                "audio_silence",
                HealthStatus.UNKNOWN,
                applicable=False,
            ),
        ),
    )

    assert result.status is HealthStatus.HEALTHY


def test_all_dimensions_not_applicable_is_unknown():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="impact",
        evidence=(
            evidence(
                "audio_silence",
                HealthStatus.UNKNOWN,
                applicable=False,
            ),
        ),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_no_evidence_is_unknown():
    result = OperationalMediaEvidenceComposer().compose(
        service_id="impact",
        evidence=(),
    )

    assert result.status is HealthStatus.UNKNOWN


def test_invalid_service_identity_rejected():
    with pytest.raises(ValueError):
        OperationalMediaEvidenceComposer().compose(
            service_id=" ",
            evidence=(),
        )


def test_duplicate_dimensions_rejected():
    with pytest.raises(ValueError):
        OperationalMediaEvidenceComposer().compose(
            service_id="impact",
            evidence=(
                evidence(
                    "continuity",
                    HealthStatus.HEALTHY,
                ),
                evidence(
                    "continuity",
                    HealthStatus.UNKNOWN,
                ),
            ),
        )


def test_invalid_health_status_rejected():
    with pytest.raises(TypeError):
        evidence(
            "continuity",
            "HEALTHY",
        )


def test_result_preserves_evidence():
    observations = (
        evidence(
            "track_availability",
            HealthStatus.HEALTHY,
        ),
        evidence(
            "continuity",
            HealthStatus.UNKNOWN,
        ),
    )

    result = OperationalMediaEvidenceComposer().compose(
        service_id="ejtv",
        evidence=observations,
    )

    assert result.evidence == observations
