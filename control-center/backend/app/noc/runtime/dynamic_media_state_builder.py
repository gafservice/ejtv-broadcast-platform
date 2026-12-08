"""Build dynamic media states from explicit multipista inventories.

No probe execution, persistence, or production runtime wiring.
"""

from __future__ import annotations

from datetime import datetime

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaComponent,
    OperationalMediaHealthEvaluator,
)
from app.noc.current_state.dynamic_media_current_state import (
    DynamicMediaCurrentState,
)


class DynamicMediaStateBuilder:
    """Convert one complete inventory into a validated state."""

    def __init__(self) -> None:
        self._evaluator = OperationalMediaHealthEvaluator()

    def build(
        self,
        *,
        profile_id: str,
        service_id: str,
        path_name: str,
        observed_at: datetime,
        inventory: ObservedMediaInventory,
        observation_id: str | None = None,
    ) -> DynamicMediaCurrentState:
        if not isinstance(inventory, ObservedMediaInventory):
            raise TypeError(
                "inventory must be ObservedMediaInventory"
            )

        if inventory.service_id != service_id:
            raise ValueError(
                "inventory service identity mismatch"
            )

        if inventory.path_name != path_name:
            raise ValueError(
                "inventory path identity mismatch"
            )

        components = tuple(
            OperationalMediaComponent(
                component_id=f"stream-{track.stream_index}",
                component_type=track.component_type,
                availability=track.availability,
            )
            for track in inventory.tracks
        )

        health = self._evaluator.evaluate_components(
            service_id=service_id,
            path_name=path_name,
            components=components,
        )

        return DynamicMediaCurrentState(
            profile_id=profile_id,
            service_id=service_id,
            path_name=path_name,
            observed_at=observed_at,
            inventory=inventory,
            availability_health=health,
            observation_id=observation_id,
        )
