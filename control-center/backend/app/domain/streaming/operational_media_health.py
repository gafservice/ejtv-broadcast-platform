"""Observation-based operational media availability.

EBP — ENG-013C — Dynamic Operational Health.

This module evaluates observed track availability independently
of expected media profiles.

Scope:
    - AVAILABLE means the track was observed.
    - UNAVAILABLE means the track was not available.
    - INSUFFICIENT and NOT_APPLICABLE remain UNKNOWN.

This is an availability contract, not a complete audiovisual
quality assessment.

It does not:
    - compare expected codecs, profiles or levels;
    - measure frozen video, black frames or silent audio;
    - assess transport continuity;
    - stabilize temporal health;
    - emit alarms or events;
    - persist observations;
    - interact with MediaMTX.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.health import HealthStatus
from app.domain.streaming.media_observation import EvidenceAvailability


class OperationalMediaHealthEvaluator:
    """Evaluate observed track availability without static profiles."""

    @staticmethod
    def evaluate_operational_status(
        *,
        availability_status: HealthStatus,
        quality_status: HealthStatus,
    ) -> HealthStatus:
        """Compose independent operational media conclusions.

        Known negative evidence dominates. UNKNOWN prevents a
        complete HEALTHY conclusion when evidence is insufficient.

        This method does not evaluate expected media profiles,
        observe signals, or certify audiovisual quality.
        """

        for name, status in (
            ("availability_status", availability_status),
            ("quality_status", quality_status),
        ):
            if not isinstance(status, HealthStatus):
                raise TypeError(
                    f"{name} must be a HealthStatus"
                )

        statuses = (
            availability_status,
            quality_status,
        )

        if HealthStatus.CRITICAL in statuses:
            return HealthStatus.CRITICAL

        if HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED

        if HealthStatus.UNKNOWN in statuses:
            return HealthStatus.UNKNOWN

        return HealthStatus.HEALTHY

    @staticmethod
    def evaluate_track_availability(
        *,
        availability: EvidenceAvailability,
    ) -> HealthStatus:
        """Return operational availability status for one track."""

        if not isinstance(availability, EvidenceAvailability):
            raise TypeError(
                "availability must be an EvidenceAvailability"
            )

        if availability is EvidenceAvailability.AVAILABLE:
            return HealthStatus.HEALTHY

        if availability is EvidenceAvailability.UNAVAILABLE:
            return HealthStatus.DEGRADED

        if availability in (
            EvidenceAvailability.INSUFFICIENT,
            EvidenceAvailability.NOT_APPLICABLE,
        ):
            return HealthStatus.UNKNOWN

        raise RuntimeError(
            "Unsupported EvidenceAvailability state"
        )

    def evaluate_service_availability(
        self,
        *,
        service_id: str,
        path_name: str | None,
        video_availability: EvidenceAvailability,
        audio_availability: EvidenceAvailability,
    ) -> OperationalMediaServiceHealth:
        """Evaluate observed video/audio availability independently."""

        video_status = self.evaluate_track_availability(
            availability=video_availability,
        )

        audio_status = self.evaluate_track_availability(
            availability=audio_availability,
        )

        statuses = (video_status, audio_status)

        if HealthStatus.DEGRADED in statuses:
            aggregate = HealthStatus.DEGRADED
        elif HealthStatus.UNKNOWN in statuses:
            aggregate = HealthStatus.UNKNOWN
        else:
            aggregate = HealthStatus.HEALTHY

        return OperationalMediaServiceHealth(
            service_id=service_id,
            path_name=path_name,
            status=aggregate,
            video_status=video_status,
            audio_status=audio_status,
        )

    def evaluate_components(
        self,
        *,
        service_id: str,
        path_name: str | None,
        components: tuple[OperationalMediaComponent, ...],
    ) -> OperationalMediaComponentsHealth:
        """Evaluate availability of dynamically identified components."""

        if not isinstance(service_id, str):
            raise TypeError("service_id must be a str")

        service_id = service_id.strip()

        if not service_id:
            raise ValueError("service_id must not be blank")

        if path_name is not None:
            if not isinstance(path_name, str):
                raise TypeError("path_name must be str or None")

            path_name = path_name.strip()

            if not path_name:
                raise ValueError(
                    "path_name must not be blank when provided"
                )

        if not isinstance(components, tuple):
            raise TypeError("components must be a tuple")

        seen_ids: set[str] = set()
        results: list[OperationalMediaComponentHealth] = []

        for component in components:
            if not isinstance(
                component,
                OperationalMediaComponent,
            ):
                raise TypeError(
                    "components must contain OperationalMediaComponent"
                )

            if component.component_id in seen_ids:
                raise ValueError(
                    "duplicate component_id: "
                    f"{component.component_id}"
                )

            seen_ids.add(component.component_id)

            status = self.evaluate_track_availability(
                availability=component.availability,
            )

            results.append(
                OperationalMediaComponentHealth(
                    component_id=component.component_id,
                    component_type=component.component_type,
                    status=status,
                )
            )

        statuses = tuple(
            result.status for result in results
        )

        if not statuses:
            aggregate = HealthStatus.UNKNOWN
        elif HealthStatus.DEGRADED in statuses:
            aggregate = HealthStatus.DEGRADED
        elif HealthStatus.UNKNOWN in statuses:
            aggregate = HealthStatus.UNKNOWN
        else:
            aggregate = HealthStatus.HEALTHY

        return OperationalMediaComponentsHealth(
            service_id=service_id,
            path_name=path_name,
            status=aggregate,
            components=tuple(results),
        )


@dataclass(frozen=True, slots=True)
class OperationalMediaComponent:
    """Availability evidence for one identified media component."""

    component_id: str
    component_type: str
    availability: EvidenceAvailability

    def __post_init__(self) -> None:
        for name in ("component_id", "component_type"):
            value = getattr(self, name)

            if not isinstance(value, str):
                raise TypeError(f"{name} must be a str")

            value = value.strip()

            if not value:
                raise ValueError(f"{name} must not be blank")

            object.__setattr__(self, name, value)

        if not isinstance(
            self.availability,
            EvidenceAvailability,
        ):
            raise TypeError(
                "availability must be EvidenceAvailability"
            )


@dataclass(frozen=True, slots=True)
class OperationalMediaComponentHealth:
    """Operational availability result for one component."""

    component_id: str
    component_type: str
    status: HealthStatus


@dataclass(frozen=True, slots=True)
class OperationalMediaComponentsHealth:
    """Aggregated availability for observed service components."""

    service_id: str
    path_name: str | None
    status: HealthStatus
    components: tuple[OperationalMediaComponentHealth, ...]


@dataclass(frozen=True, slots=True)
class OperationalMediaServiceHealth:
    """Observed media availability for one service.

    This result represents component availability only.
    It does not certify audiovisual content quality.
    """

    service_id: str
    path_name: str | None
    status: HealthStatus
    video_status: HealthStatus
    audio_status: HealthStatus

    def __post_init__(self) -> None:
        if not isinstance(self.service_id, str):
            raise TypeError("service_id must be a str")

        service_id = self.service_id.strip()

        if not service_id:
            raise ValueError("service_id must not be blank")

        object.__setattr__(self, "service_id", service_id)

        if self.path_name is not None:
            if not isinstance(self.path_name, str):
                raise TypeError("path_name must be str or None")

            path_name = self.path_name.strip()

            if not path_name:
                raise ValueError(
                    "path_name must not be blank when provided"
                )

            object.__setattr__(self, "path_name", path_name)

        for name in (
            "status",
            "video_status",
            "audio_status",
        ):
            if not isinstance(getattr(self, name), HealthStatus):
                raise TypeError(
                    f"{name} must be a HealthStatus"
                )
