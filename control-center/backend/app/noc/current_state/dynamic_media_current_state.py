"""Current-state contract for dynamically observed media components.

This model does not replace legacy Media Health and does not
claim complete signal health from track availability alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaComponent,
    OperationalMediaComponentsHealth,
    OperationalMediaHealthEvaluator,
)


@dataclass(frozen=True)
class DynamicMediaCurrentState:
    """Observed track inventory and availability-only assessment."""

    profile_id: str
    service_id: str
    path_name: str
    observed_at: datetime
    inventory: ObservedMediaInventory
    availability_health: OperationalMediaComponentsHealth
    observation_id: str | None = None

    def __post_init__(self) -> None:
        if self.observation_id is not None:
            if not isinstance(self.observation_id, str):
                raise TypeError('observation_id must be a string')
            normalized_observation_id = self.observation_id.strip()
            if not normalized_observation_id:
                raise ValueError('observation_id must not be blank')
            object.__setattr__(
                self,
                'observation_id',
                normalized_observation_id,
            )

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
            self.inventory,
            ObservedMediaInventory,
        ):
            raise TypeError(
                "inventory must be ObservedMediaInventory"
            )

        if not isinstance(
            self.availability_health,
            OperationalMediaComponentsHealth,
        ):
            raise TypeError(
                "availability_health must be "
                "OperationalMediaComponentsHealth"
            )

        if (
            self.service_id != self.inventory.service_id
            or self.path_name != self.inventory.path_name
        ):
            raise ValueError(
                "current-state identity must match inventory"
            )

        if (
            self.service_id
            != self.availability_health.service_id
            or self.path_name
            != self.availability_health.path_name
        ):
            raise ValueError(
                "current-state identity must match "
                "availability health"
            )

        observed_components = {
            (
                f"stream-{track.stream_index}",
                track.component_type,
            )
            for track in self.inventory.tracks
        }

        assessed_components = {
            (
                component.component_id,
                component.component_type,
            )
            for component in self.availability_health.components
        }

        if observed_components != assessed_components:
            raise ValueError(
                "availability components must match "
                "observed inventory tracks"
            )

        if (
            len(self.inventory.tracks)
            != len(self.availability_health.components)
        ):
            raise ValueError(
                "availability components must preserve "
                "track cardinality"
            )

        # Recompute availability health from observed evidence.
        # This does not establish complete signal health.
        expected_components = tuple(
            OperationalMediaComponent(
                component_id=f"stream-{track.stream_index}",
                component_type=track.component_type,
                availability=track.availability,
            )
            for track in self.inventory.tracks
        )

        expected_health = (
            OperationalMediaHealthEvaluator().evaluate_components(
                service_id=self.service_id,
                path_name=self.path_name,
                components=expected_components,
            )
        )

        expected_by_id = {
            component.component_id: component
            for component in expected_health.components
        }

        actual_by_id = {
            component.component_id: component
            for component in self.availability_health.components
        }

        if expected_by_id != actual_by_id:
            raise ValueError(
                "availability component status must match "
                "observed track availability"
            )

        if self.availability_health.status != expected_health.status:
            raise ValueError(
                "aggregate availability status must match "
                "observed track availability"
            )
