"""Compose operational media evidence without static expectations.

This module does not:
- inspect or capture streams;
- compare expected codecs or profiles;
- determine required measurement coverage;
- certify audiovisual quality;
- access databases;
- generate events or alarms.

HEALTHY applies only to the supplied applicable evidence.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.health import HealthStatus


@dataclass(frozen=True)
class OperationalMediaEvidence:
    """One operational measurement and its applicability."""

    dimension: str
    status: HealthStatus
    applicable: bool = True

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

        if not isinstance(self.status, HealthStatus):
            raise TypeError("status must be HealthStatus")

        if not isinstance(self.applicable, bool):
            raise TypeError("applicable must be bool")


@dataclass(frozen=True)
class OperationalMediaEvidenceResult:
    """Aggregate status within the supplied evidence scope."""

    service_id: str
    status: HealthStatus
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

        if not isinstance(self.evidence, tuple):
            raise TypeError("evidence must be a tuple")


class OperationalMediaEvidenceComposer:
    """Aggregate applicable operational measurements."""

    _PRIORITY = (
        HealthStatus.CRITICAL,
        HealthStatus.DEGRADED,
        HealthStatus.UNKNOWN,
        HealthStatus.HEALTHY,
    )

    def compose(
        self,
        *,
        service_id: str,
        evidence: tuple[OperationalMediaEvidence, ...],
    ) -> OperationalMediaEvidenceResult:

        if not isinstance(service_id, str):
            raise TypeError("service_id must be a string")

        normalized_service_id = service_id.strip()

        if not normalized_service_id:
            raise ValueError(
                "service_id must not be blank"
            )

        if not isinstance(evidence, tuple):
            raise TypeError(
                "evidence must be a tuple"
            )

        seen_dimensions: set[str] = set()

        for item in evidence:
            if not isinstance(
                item,
                OperationalMediaEvidence,
            ):
                raise TypeError(
                    "all evidence items must be "
                    "OperationalMediaEvidence"
                )

            if item.dimension in seen_dimensions:
                raise ValueError(
                    "duplicate evidence dimension: "
                    f"{item.dimension}"
                )

            seen_dimensions.add(item.dimension)

        applicable_statuses = {
            item.status
            for item in evidence
            if item.applicable
        }

        aggregate_status = HealthStatus.UNKNOWN

        if applicable_statuses:
            for candidate in self._PRIORITY:
                if candidate in applicable_statuses:
                    aggregate_status = candidate
                    break

        return OperationalMediaEvidenceResult(
            service_id=normalized_service_id,
            status=aggregate_status,
            evidence=evidence,
        )
