"""Produce legacy and multitrack views from one FFprobe payload.

The probe callable is invoked exactly once per observe call.

The existing FFprobeMediaObserver is reused with an injected
in-memory payload provider. It does not execute a second probe.

This module does not alter the production observation runtime.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4
from datetime import datetime
from typing import Any, Callable

from app.adapters.media.ffprobe_media_observer import (
    FFprobeMediaObserver,
)

from app.adapters.media.ffprobe_track_inventory_adapter import (
    FFprobeTrackInventoryAdapter,
)

from app.domain.streaming.media_observation import (
    InputMediaObservation,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)

from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


Probe = Callable[[str], dict[str, Any]]


@dataclass(frozen=True)
class DualMediaObservationResult:
    """Two normalized views of the same probe result."""

    observation: InputMediaObservation
    inventory: ObservedMediaInventory
    observation_id: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.observation_id, str):
            raise TypeError(
                "observation_id must be a string"
            )

        normalized = self.observation_id.strip()

        if not normalized:
            raise ValueError(
                "observation_id must not be blank"
            )

        object.__setattr__(
            self,
            "observation_id",
            normalized,
        )


class FFprobeDualObservation:
    """Normalize one probe payload into two compatible views."""

    def __init__(self, *, probe: Probe) -> None:
        if not callable(probe):
            raise TypeError("probe must be callable")

        self._probe = probe
        self._inventory_adapter = (
            FFprobeTrackInventoryAdapter()
        )

    def observe(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        service_id: str,
        source: str,
        observed_at: datetime,
        path_name: str | None = None,
    ) -> DualMediaObservationResult:
        """Invoke probe once and build both observation views."""

        payload = self._probe(source)

        # Validate the complete multitrack representation first.
        # Invalid payloads must never be interpreted as confirmed
        # absence of media components.
        inventory = self._inventory_adapter.convert(
            payload,
            service_id=service_id,
            path_name=path_name,
        )

        # Reuse the existing observer's normalization logic.
        # Its injected provider returns the already obtained JSON.
        # No additional FFprobe execution or stream connection.
        legacy_observer = FFprobeMediaObserver(
            probe=lambda _source: payload,
        )

        observation = legacy_observer.observe(
            node_id=node_id,
            instance_id=instance_id,
            service_id=service_id,
            source=source,
            observed_at=observed_at,
            path_name=path_name,
        )

        return DualMediaObservationResult(
            observation=observation,
            inventory=inventory,
            observation_id=str(uuid4()),
        )
