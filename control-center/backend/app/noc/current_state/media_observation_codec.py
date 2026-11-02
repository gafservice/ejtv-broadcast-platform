"""Versioned JSON codec for normalized media observations.

ENG-013C — Media Observation Current State

Serialization only. No media acquisition, health evaluation,
database access or dashboard dependencies.
"""

from __future__ import annotations

import json
import types

from dataclasses import fields, is_dataclass
from datetime import datetime
from enum import Enum
from typing import (
    Any,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)

from app.domain.streaming.media_observation import (
    InputMediaObservation,
)


class MediaObservationCodec:
    """Encode and reconstruct normalized audiovisual evidence."""

    VERSION = 1

    @staticmethod
    def encode(observation: InputMediaObservation) -> str:
        if not isinstance(observation, InputMediaObservation):
            raise TypeError(
                "observation must be an InputMediaObservation"
            )

        payload = {
            "version": MediaObservationCodec.VERSION,
            "observation": MediaObservationCodec._encode_value(
                observation
            ),
        }

        return json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )

    @staticmethod
    def decode(payload: str) -> InputMediaObservation:
        if not isinstance(payload, str):
            raise TypeError("payload must be a string")

        raw = json.loads(payload)

        if not isinstance(raw, dict):
            raise ValueError(
                "Media observation payload must be an object"
            )

        if set(raw) != {"version", "observation"}:
            raise ValueError(
                "Invalid media observation payload structure"
            )

        version = raw["version"]

        if (
            type(version) is not int
            or version != MediaObservationCodec.VERSION
        ):
            raise ValueError(
                "Unsupported media observation codec version"
            )

        observation = MediaObservationCodec._decode_value(
            raw["observation"],
            InputMediaObservation,
        )

        if not isinstance(
            observation,
            InputMediaObservation,
        ):
            raise ValueError(
                "Decoded value is not an InputMediaObservation"
            )

        return observation

    @staticmethod
    def _encode_value(value: Any) -> Any:
        if is_dataclass(value) and not isinstance(value, type):
            return {
                field.name: MediaObservationCodec._encode_value(
                    getattr(value, field.name)
                )
                for field in fields(value)
            }

        if isinstance(value, Enum):
            return value.value

        if isinstance(value, datetime):
            return value.isoformat(timespec="microseconds")

        if isinstance(value, tuple):
            return [
                MediaObservationCodec._encode_value(item)
                for item in value
            ]

        if value is None or type(value) in (
            str,
            int,
            float,
            bool,
        ):
            return value

        raise TypeError(
            f"Unsupported media observation value: {type(value)}"
        )

    @staticmethod
    def _decode_value(raw: Any, expected_type: Any) -> Any:
        origin = get_origin(expected_type)
        arguments = get_args(expected_type)

        if origin in (Union, types.UnionType):
            if raw is None and type(None) in arguments:
                return None

            non_null = [
                item
                for item in arguments
                if item is not type(None)
            ]

            if len(non_null) != 1:
                raise ValueError(
                    "Unsupported union in media observation contract"
                )

            return MediaObservationCodec._decode_value(
                raw,
                non_null[0],
            )

        if origin is tuple:
            if not isinstance(raw, list):
                raise ValueError(
                    "Expected JSON array for tuple field"
                )

            if len(arguments) != 2 or arguments[1] is not Ellipsis:
                raise ValueError(
                    "Unsupported tuple declaration"
                )

            return tuple(
                MediaObservationCodec._decode_value(
                    item,
                    arguments[0],
                )
                for item in raw
            )

        if expected_type is datetime:
            if not isinstance(raw, str):
                raise ValueError(
                    "Expected ISO datetime string"
                )

            return datetime.fromisoformat(raw)

        if (
            isinstance(expected_type, type)
            and issubclass(expected_type, Enum)
        ):
            return expected_type(raw)

        if (
            isinstance(expected_type, type)
            and is_dataclass(expected_type)
        ):
            if not isinstance(raw, dict):
                raise ValueError(
                    f"Expected object for {expected_type.__name__}"
                )

            declared_fields = fields(expected_type)
            allowed = {field.name for field in declared_fields}

            if not set(raw).issubset(allowed):
                raise ValueError(
                    f"Unknown fields in {expected_type.__name__}"
                )

            hints = get_type_hints(expected_type)

            values = {
                field.name: MediaObservationCodec._decode_value(
                    raw[field.name],
                    hints[field.name],
                )
                for field in declared_fields
                if field.name in raw
            }

            return expected_type(**values)

        if expected_type in (str, int, float, bool):
            if expected_type is float:
                valid = (
                    type(raw) in (int, float)
                )
            else:
                valid = type(raw) is expected_type

            if not valid:
                raise ValueError(
                    f"Expected {expected_type.__name__}"
                )

            return expected_type(raw)

        raise ValueError(
            f"Unsupported media observation type: {expected_type}"
        )
