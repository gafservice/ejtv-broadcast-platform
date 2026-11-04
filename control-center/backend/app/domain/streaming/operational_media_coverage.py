"""Evaluate operational media measurement coverage.

This module does not:
- connect to streams;
- discover capabilities automatically;
- compare static codec expectations;
- access databases;
- generate alarms;
- certify dimensions outside the supplied requirements.

HEALTHY is scoped to required and applicable measurements.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.health import HealthStatus

from app.domain.streaming.operational_media_evidence_composer import (
    OperationalMediaEvidence,
    OperationalMediaEvidenceComposer,
)


@dataclass(frozen=True)
class OperationalMediaCoverageRequirement:
    """Declared applicability and support for one measurement."""

    dimension: str
    required: bool = True
    applicable: bool = True
    supported: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.dimension, str):
            raise TypeError("dimension must be a string")

        normalized = self.dimension.strip()

        if not normalized:
            raise ValueError("dimension must not be blank")

        object.__setattr__(
            self,
            "dimension",
            normalized,
        )

        for field_name in (
            "required",
            "applicable",
            "supported",
        ):
            if not isinstance(
                getattr(self, field_name),
                bool,
            ):
                raise TypeError(
                    f"{field_name} must be bool"
                )


@dataclass(frozen=True)
class OperationalMediaCoverageResult:
    """Operational status within declared measurement coverage."""

    service_id: str
    status: HealthStatus
    requirements: tuple[
        OperationalMediaCoverageRequirement,
        ...
    ]
    evidence: tuple[OperationalMediaEvidence, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.service_id, str):
            raise TypeError("service_id must be a string")

        normalized = self.service_id.strip()

        if not normalized:
            raise ValueError("service_id must not be blank")

        object.__setattr__(
            self,
            "service_id",
            normalized,
        )

        if not isinstance(self.status, HealthStatus):
            raise TypeError("status must be HealthStatus")


class OperationalMediaCoverageEvaluator:
    """Evaluate required, applicable and supported measurements."""

    def __init__(self) -> None:
        self._composer = OperationalMediaEvidenceComposer()

    def evaluate(
        self,
        *,
        service_id: str,
        requirements: tuple[
            OperationalMediaCoverageRequirement,
            ...
        ],
        evidence: tuple[OperationalMediaEvidence, ...],
    ) -> OperationalMediaCoverageResult:

        if not isinstance(requirements, tuple):
            raise TypeError("requirements must be a tuple")

        if not isinstance(evidence, tuple):
            raise TypeError("evidence must be a tuple")

        requirement_by_dimension: dict[
            str,
            OperationalMediaCoverageRequirement,
        ] = {}

        for requirement in requirements:
            if not isinstance(
                requirement,
                OperationalMediaCoverageRequirement,
            ):
                raise TypeError(
                    "invalid coverage requirement"
                )

            if requirement.dimension in requirement_by_dimension:
                raise ValueError(
                    "duplicate coverage requirement: "
                    f"{requirement.dimension}"
                )

            requirement_by_dimension[
                requirement.dimension
            ] = requirement

        evidence_by_dimension: dict[
            str,
            OperationalMediaEvidence,
        ] = {}

        for item in evidence:
            if not isinstance(
                item,
                OperationalMediaEvidence,
            ):
                raise TypeError("invalid operational evidence")

            if item.dimension not in requirement_by_dimension:
                raise ValueError(
                    "unrecognized evidence dimension: "
                    f"{item.dimension}"
                )

            if item.dimension in evidence_by_dimension:
                raise ValueError(
                    "duplicate evidence dimension: "
                    f"{item.dimension}"
                )

            evidence_by_dimension[item.dimension] = item

        required_evidence: list[
            OperationalMediaEvidence
        ] = []

        for requirement in requirements:

            if not requirement.applicable:
                continue

            if not requirement.required:
                continue

            if not requirement.supported:
                required_evidence.append(
                    OperationalMediaEvidence(
                        dimension=requirement.dimension,
                        status=HealthStatus.UNKNOWN,
                    )
                )
                continue

            observation = evidence_by_dimension.get(
                requirement.dimension
            )

            if observation is None:
                required_evidence.append(
                    OperationalMediaEvidence(
                        dimension=requirement.dimension,
                        status=HealthStatus.UNKNOWN,
                    )
                )
                continue

            if not observation.applicable:
                required_evidence.append(
                    OperationalMediaEvidence(
                        dimension=requirement.dimension,
                        status=HealthStatus.UNKNOWN,
                    )
                )
                continue

            required_evidence.append(observation)

        composed = self._composer.compose(
            service_id=service_id,
            evidence=tuple(required_evidence),
        )

        return OperationalMediaCoverageResult(
            service_id=composed.service_id,
            status=composed.status,
            requirements=requirements,
            evidence=evidence,
        )
