"""Adapt normalized media observations to operational components.

The current InputMediaObservation contract exposes at most one
video observation and one audio observation.

This adapter preserves the available evidence without assuming
that the observation represents an exhaustive stream inventory.

Component identifiers are logical placeholders, not transport
track identifiers.

No expected media profile is used.
"""

from __future__ import annotations

from typing import Protocol

from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    VideoTrackObservation,
)

from app.domain.streaming.operational_media_health import (
    OperationalMediaComponent,
)


class _MediaObservationLike(Protocol):
    """Minimum observation shape required by this adapter."""

    video: VideoTrackObservation | None
    audio: AudioTrackObservation | None


class OperationalMediaObservationAdapter:
    """Convert normalized observations into operational components."""

    def to_components(
        self,
        observation: _MediaObservationLike,
    ) -> tuple[OperationalMediaComponent, ...]:
        """Preserve observed video/audio availability.

        A missing observation field is not treated as evidence
        that the corresponding track is absent.
        """

        if observation is None:
            raise TypeError("observation must not be None")

        components: list[OperationalMediaComponent] = []

        video = observation.video

        if video is not None:
            if not isinstance(video, VideoTrackObservation):
                raise TypeError(
                    "video must be VideoTrackObservation or None"
                )

            components.append(
                OperationalMediaComponent(
                    component_id="video-1",
                    component_type="video",
                    availability=video.availability,
                )
            )

        audio = observation.audio

        if audio is not None:
            if not isinstance(audio, AudioTrackObservation):
                raise TypeError(
                    "audio must be AudioTrackObservation or None"
                )

            components.append(
                OperationalMediaComponent(
                    component_id="audio-1",
                    component_type="audio",
                    availability=audio.availability,
                )
            )

        return tuple(components)
