"""Current-state contract for normalized media observations.

ENG-013C — Media Observation Current State

This module defines the latest known audiovisual observation
for one configured media profile.

Media observation is descriptive evidence and remains
independent of stabilized Media Health.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from app.domain.streaming.media_observation import (
    InputMediaObservation,
)


@dataclass(frozen=True, slots=True)
class MediaObservationCurrentState:
    """Latest normalized observation for one media identity."""

    profile_id: str
    service_id: str
    path_name: str
    observed_at: datetime
    observation: InputMediaObservation

    def __post_init__(self) -> None:
        for field_name in (
            "profile_id",
            "service_id",
            "path_name",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(
                    f"{field_name} must be a string"
                )

            normalized = value.strip()

            if not normalized:
                raise ValueError(
                    f"{field_name} must not be blank"
                )

            object.__setattr__(
                self,
                field_name,
                normalized,
            )

        if not isinstance(self.observed_at, datetime):
            raise TypeError(
                "observed_at must be a datetime"
            )

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() is None
        ):
            raise ValueError(
                "observed_at must be timezone-aware"
            )

        if not isinstance(
            self.observation,
            InputMediaObservation,
        ):
            raise TypeError(
                "observation must be an InputMediaObservation"
            )

        if (
            self.service_id != self.observation.service_id
            or self.path_name != self.observation.path_name
        ):
            raise ValueError(
                "current-state identity must match "
                "media observation identity"
            )

        if self.observed_at != self.observation.observed_at:
            raise ValueError(
                "current-state timestamp must match "
                "media observation timestamp"
            )


@runtime_checkable
class MediaObservationCurrentStateRepository(Protocol):
    """Storage-independent port for latest media observation."""

    def save(
        self,
        *,
        state: MediaObservationCurrentState,
    ) -> None:
        """Create or replace the latest observation."""
        ...

    def latest(
        self,
        *,
        profile_id: str,
        service_id: str,
        path_name: str,
    ) -> MediaObservationCurrentState | None:
        """Return the latest observation for one identity."""
        ...
