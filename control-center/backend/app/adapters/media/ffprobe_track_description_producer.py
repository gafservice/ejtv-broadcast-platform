"""Descriptive media tracks from one completed dual observation.

This module:
- preserves observed track identities and metadata;
- preserves the acquisition identity;
- validates service and path consistency.

It does not:
- execute FFprobe;
- connect to media sources;
- generate operational health evidence;
- evaluate media health;
- access persistence or production services.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.adapters.media.ffprobe_dual_observation import (
    DualMediaObservationResult,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaTrack,
)


@dataclass(frozen=True)
class TrackDescriptionBatch:
    """Descriptive tracks associated with one acquisition."""

    observation_id: str
    service_id: str
    path_name: str | None
    observed_at: datetime
    tracks: tuple[ObservedMediaTrack, ...]


class FFprobeTrackDescriptionProducer:
    """Preserve track descriptions without inferring health."""

    def produce(
        self,
        capture: DualMediaObservationResult,
    ) -> TrackDescriptionBatch:
        if not isinstance(
            capture,
            DualMediaObservationResult,
        ):
            raise TypeError(
                "capture must be DualMediaObservationResult"
            )

        observation = capture.observation
        inventory = capture.inventory

        if observation.service_id != inventory.service_id:
            raise ValueError(
                "observation and inventory service_id mismatch"
            )

        if observation.path_name != inventory.path_name:
            raise ValueError(
                "observation and inventory path_name mismatch"
            )

        return TrackDescriptionBatch(
            observation_id=capture.observation_id,
            service_id=inventory.service_id,
            path_name=inventory.path_name,
            observed_at=observation.observed_at,
            tracks=inventory.tracks,
        )
