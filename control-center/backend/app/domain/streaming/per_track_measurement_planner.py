"""Plan operational measurements for individual media tracks.

This module:
- preserves stream_index identity;
- supports multiple tracks of the same component type;
- matches declared measurement capabilities;
- excludes disabled or incompatible measurements.

It does not:
- connect to media sources;
- execute measurements;
- access databases;
- generate alarms;
- certify audiovisual quality.

Planning a measurement does not prove it was executed.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.dynamic_measurement_selector import (
    MeasurementCapability,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)


@dataclass(frozen=True)
class PerTrackMeasurementPlan:
    """Measurements selected for one observed media track."""

    stream_index: int
    component_type: str
    codec: str | None
    measurements: tuple[str, ...]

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

        if not isinstance(self.measurements, tuple):
            raise TypeError(
                "measurements must be a tuple"
            )

        seen: set[str] = set()

        for dimension in self.measurements:
            if (
                not isinstance(dimension, str)
                or not dimension.strip()
            ):
                raise ValueError(
                    "measurement dimension must be non-empty"
                )

            if dimension in seen:
                raise ValueError(
                    "duplicate measurement dimension"
                )

            seen.add(dimension)


@dataclass(frozen=True)
class PerTrackMeasurementPlanningResult:
    """Measurement plans for one observed media service."""

    service_id: str
    path_name: str | None
    tracks: tuple[PerTrackMeasurementPlan, ...]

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

        if not isinstance(self.tracks, tuple):
            raise TypeError(
                "tracks must be a tuple"
            )

        seen_indices: set[int] = set()

        for track in self.tracks:
            if not isinstance(
                track,
                PerTrackMeasurementPlan,
            ):
                raise TypeError(
                    "invalid per-track measurement plan"
                )

            if track.stream_index in seen_indices:
                raise ValueError(
                    "duplicate stream_index"
                )

            seen_indices.add(track.stream_index)


class PerTrackMeasurementPlanner:
    """Build individual measurement plans from observed tracks."""

    def plan(
        self,
        *,
        inventory: ObservedMediaInventory,
        capabilities: tuple[MeasurementCapability, ...],
    ) -> PerTrackMeasurementPlanningResult:

        if not isinstance(
            inventory,
            ObservedMediaInventory,
        ):
            raise TypeError(
                "inventory must be ObservedMediaInventory"
            )

        if not isinstance(capabilities, tuple):
            raise TypeError(
                "capabilities must be a tuple"
            )

        seen_dimensions: set[str] = set()

        for capability in capabilities:
            if not isinstance(
                capability,
                MeasurementCapability,
            ):
                raise TypeError(
                    "invalid measurement capability"
                )

            if capability.dimension in seen_dimensions:
                raise ValueError(
                    "duplicate measurement capability: "
                    f"{capability.dimension}"
                )

            seen_dimensions.add(capability.dimension)

        track_plans: list[
            PerTrackMeasurementPlan
        ] = []

        for track in inventory.tracks:

            component_type = (
                track.component_type.strip().lower()
            )

            codec = (
                track.codec.strip().lower()
                if track.codec is not None
                else None
            )

            selected: list[str] = []

            for capability in capabilities:

                if not capability.enabled:
                    continue

                type_matches = (
                    not capability.component_types
                    or component_type
                    in capability.component_types
                )

                codec_matches = (
                    not capability.codecs
                    or codec in capability.codecs
                )

                if type_matches and codec_matches:
                    selected.append(
                        capability.dimension
                    )

            track_plans.append(
                PerTrackMeasurementPlan(
                    stream_index=track.stream_index,
                    component_type=track.component_type,
                    codec=track.codec,
                    measurements=tuple(selected),
                )
            )

        return PerTrackMeasurementPlanningResult(
            service_id=inventory.service_id,
            path_name=inventory.path_name,
            tracks=tuple(track_plans),
        )
