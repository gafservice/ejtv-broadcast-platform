"""Normalized inventory of observed media tracks.

This domain contract preserves individual stream identities
without requiring a predefined codec or component type.

observation_complete means the inventory represents the
observer's completed response. It does not guarantee that
the source's entire media topology was discoverable.

No transport-specific assumptions are imposed here.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    FrameRateObservation,
)


@dataclass(frozen=True)
class ObservedMediaTrack:
    """One individually identified media component."""

    stream_index: int
    component_type: str
    codec: str | None = None
    availability: EvidenceAvailability = (
        EvidenceAvailability.INSUFFICIENT
    )
    profile: str | None = None
    level: str | None = None
    width: int | None = None
    height: int | None = None
    frame_rate: FrameRateObservation | None = None
    sample_rate: int | None = None
    channels: int | None = None
    channel_layout: str | None = None
    bit_rate: int | None = None
    pixel_format: str | None = None

    def __post_init__(self) -> None:
        if (
            type(self.stream_index) is not int
            or self.stream_index < 0
        ):
            raise ValueError(
                "stream_index must be a non-negative integer"
            )

        if (
            not isinstance(self.component_type, str)
            or not self.component_type.strip()
        ):
            raise ValueError(
                "component_type must be a non-empty string"
            )

        if (
            self.codec is not None
            and not isinstance(self.codec, str)
        ):
            raise TypeError(
                "codec must be a string or None"
            )

        if not isinstance(
            self.availability,
            EvidenceAvailability,
        ):
            raise TypeError(
                "availability must be EvidenceAvailability"
            )


@dataclass(frozen=True)
class ObservedMediaInventory:
    """Track inventory associated with one media service."""

    service_id: str
    path_name: str | None
    observation_complete: bool
    tracks: tuple[ObservedMediaTrack, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.service_id, str)
            or not self.service_id.strip()
        ):
            raise ValueError(
                "service_id must be a non-empty string"
            )

        if (
            self.path_name is not None
            and not isinstance(self.path_name, str)
        ):
            raise TypeError(
                "path_name must be a string or None"
            )

        if type(self.observation_complete) is not bool:
            raise TypeError(
                "observation_complete must be boolean"
            )

        if not isinstance(self.tracks, tuple):
            raise TypeError(
                "tracks must be a tuple"
            )

        seen_indices: set[int] = set()

        for track in self.tracks:
            if not isinstance(track, ObservedMediaTrack):
                raise TypeError(
                    "tracks must contain ObservedMediaTrack"
                )

            if track.stream_index in seen_indices:
                raise ValueError(
                    "duplicate stream_index"
                )

            seen_indices.add(track.stream_index)
