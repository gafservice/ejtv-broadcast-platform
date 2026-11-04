"""Compatibility bridge for dual FFprobe media observations.

The existing NOC receives InputMediaObservation unchanged.
The dynamic inventory is exposed separately without a second probe.

This adapter is not connected to the production runtime.
"""

from __future__ import annotations

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)


class FFprobeDualCompatibilityAdapter:
    """Preserve the legacy observer interface."""

    def __init__(self, *, dual_observer: FFprobeDualObservation):
        if not isinstance(
            dual_observer,
            FFprobeDualObservation,
        ):
            raise TypeError(
                "dual_observer must be FFprobeDualObservation"
            )

        self._dual_observer = dual_observer
        self._last_inventory: ObservedMediaInventory | None = None

    @property
    def last_inventory(self) -> ObservedMediaInventory | None:
        """Most recent successful inventory, without persistence."""
        return self._last_inventory

    def observe(
        self,
        *,
        node_id,
        instance_id,
        service_id: str,
        source: str,
        observed_at,
        path_name: str | None = None,
    ):
        """Return the legacy observation from one dual probe."""

        # Never expose stale inventory after a failed observation.
        self._last_inventory = None

        result = self._dual_observer.observe(
            node_id=node_id,
            instance_id=instance_id,
            service_id=service_id,
            source=source,
            observed_at=observed_at,
            path_name=path_name,
        )

        self._last_inventory = result.inventory

        return result.observation
