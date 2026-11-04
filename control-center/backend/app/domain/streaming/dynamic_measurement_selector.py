"""Select operational measurements from observed media inventory.

The selector does not:
- connect to streams;
- execute measurements;
- infer static codec expectations;
- certify audiovisual quality;
- access databases;
- generate alarms.

Unknown applicability must not be silently treated as
confirmed non-applicability.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)

from app.domain.streaming.operational_media_coverage import (
    OperationalMediaCoverageRequirement,
)


@dataclass(frozen=True)
class MeasurementCapability:
    """Compatibility declared by one measurement implementation."""

    dimension: str
    component_types: tuple[str, ...] = ()
    codecs: tuple[str, ...] = ()
    enabled: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.dimension, str):
            raise TypeError("dimension must be a string")

        dimension = self.dimension.strip()

        if not dimension:
            raise ValueError("dimension must not be blank")

        object.__setattr__(
            self,
            "dimension",
            dimension,
        )

        for field_name in (
            "component_types",
            "codecs",
        ):
            values = getattr(self, field_name)

            if not isinstance(values, tuple):
                raise TypeError(
                    f"{field_name} must be a tuple"
                )

            normalized: list[str] = []

            for value in values:
                if not isinstance(value, str):
                    raise TypeError(
                        f"{field_name} entries must be strings"
                    )

                item = value.strip().lower()

                if not item:
                    raise ValueError(
                        f"{field_name} contains an empty value"
                    )

                if item in normalized:
                    raise ValueError(
                        f"duplicate {field_name}: {item}"
                    )

                normalized.append(item)

            object.__setattr__(
                self,
                field_name,
                tuple(normalized),
            )

        if not isinstance(self.enabled, bool):
            raise TypeError("enabled must be bool")


@dataclass(frozen=True)
class DynamicMeasurementSelection:
    """Selected coverage requirements for one observed service."""

    service_id: str
    path_name: str | None
    requirements: tuple[
        OperationalMediaCoverageRequirement,
        ...
    ]


class DynamicMeasurementSelector:
    """Match declared measurement capabilities to observed tracks."""

    def select(
        self,
        *,
        inventory: ObservedMediaInventory,
        capabilities: tuple[MeasurementCapability, ...],
        required_dimensions: tuple[str, ...],
    ) -> DynamicMeasurementSelection:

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

        if not isinstance(required_dimensions, tuple):
            raise TypeError(
                "required_dimensions must be a tuple"
            )

        capability_map: dict[
            str,
            MeasurementCapability,
        ] = {}

        for capability in capabilities:
            if not isinstance(
                capability,
                MeasurementCapability,
            ):
                raise TypeError(
                    "invalid measurement capability"
                )

            if capability.dimension in capability_map:
                raise ValueError(
                    "duplicate measurement capability: "
                    f"{capability.dimension}"
                )

            capability_map[
                capability.dimension
            ] = capability

        seen_required: set[str] = set()
        requirements: list[
            OperationalMediaCoverageRequirement
        ] = []

        for dimension in required_dimensions:
            if not isinstance(dimension, str):
                raise TypeError(
                    "required dimension must be a string"
                )

            normalized = dimension.strip()

            if not normalized:
                raise ValueError(
                    "required dimension must not be blank"
                )

            if normalized in seen_required:
                raise ValueError(
                    "duplicate required dimension: "
                    f"{normalized}"
                )

            seen_required.add(normalized)

            capability = capability_map.get(normalized)

            if capability is None:
                # Unknown applicability is represented
                # conservatively as potentially applicable.
                requirements.append(
                    OperationalMediaCoverageRequirement(
                        dimension=normalized,
                        required=True,
                        applicable=True,
                        supported=False,
                    )
                )
                continue

            compatible_track_found = False

            for track in inventory.tracks:
                track_type = (
                    track.component_type.strip().lower()
                )

                track_codec = (
                    track.codec.strip().lower()
                    if track.codec is not None
                    else None
                )

                type_matches = (
                    not capability.component_types
                    or track_type in capability.component_types
                )

                codec_matches = (
                    not capability.codecs
                    or track_codec in capability.codecs
                )

                if type_matches and codec_matches:
                    compatible_track_found = True
                    break

            if compatible_track_found:
                applicable = True
                supported = capability.enabled

            elif inventory.observation_complete:
                applicable = False
                supported = False

            else:
                # Incomplete inventory cannot establish
                # that a measurement is inapplicable.
                applicable = True
                supported = False

            requirements.append(
                OperationalMediaCoverageRequirement(
                    dimension=normalized,
                    required=True,
                    applicable=applicable,
                    supported=supported,
                )
            )

        return DynamicMeasurementSelection(
            service_id=inventory.service_id,
            path_name=inventory.path_name,
            requirements=tuple(requirements),
        )
