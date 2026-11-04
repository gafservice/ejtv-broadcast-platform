"""Convert FFprobe stream metadata to a normalized track inventory.

This adapter processes an already obtained FFprobe JSON payload.

It does not execute FFprobe, open media connections, or modify
the legacy InputMediaObservation contract.

A successful conversion means that all entries in the supplied
streams array were represented. It does not prove that FFprobe
discovered every track present in the underlying source.
"""

from __future__ import annotations

from typing import Any

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)


class FFprobeTrackInventoryAdapter:
    """Preserve individually identified FFprobe streams."""

    def convert(
        self,
        payload: dict[str, Any],
        *,
        service_id: str,
        path_name: str | None = None,
    ) -> ObservedMediaInventory:
        """Normalize every stream in a completed FFprobe payload."""

        if not isinstance(payload, dict):
            raise TypeError(
                "ffprobe payload must be a dictionary"
            )

        if "streams" not in payload:
            raise ValueError(
                "ffprobe payload must contain streams"
            )

        streams = payload["streams"]

        if not isinstance(streams, list):
            raise TypeError(
                "ffprobe streams must be a list"
            )

        tracks: list[ObservedMediaTrack] = []

        for stream in streams:
            if not isinstance(stream, dict):
                raise TypeError(
                    "each ffprobe stream must be a dictionary"
                )

            if "index" not in stream:
                raise ValueError(
                    "ffprobe stream must contain index"
                )

            index = stream["index"]

            if type(index) is not int or index < 0:
                raise ValueError(
                    "ffprobe stream index must be "
                    "a non-negative integer"
                )

            component_type = stream.get("codec_type")

            if (
                not isinstance(component_type, str)
                or not component_type.strip()
            ):
                raise ValueError(
                    "ffprobe stream must contain "
                    "a non-empty codec_type"
                )

            codec = stream.get("codec_name")

            if codec is not None and not isinstance(
                codec,
                str,
            ):
                raise TypeError(
                    "ffprobe codec_name must be "
                    "a string or None"
                )

            tracks.append(
                ObservedMediaTrack(
                    stream_index=index,
                    component_type=component_type,
                    codec=codec,
                    availability=(
                        EvidenceAvailability.AVAILABLE
                    ),
                )
            )

        return ObservedMediaInventory(
            service_id=service_id,
            path_name=path_name,
            observation_complete=True,
            tracks=tuple(tracks),
        )
