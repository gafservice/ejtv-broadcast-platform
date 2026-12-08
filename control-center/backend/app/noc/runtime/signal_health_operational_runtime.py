"""Operational composition for one Signal Health conclusion.

ENG-013C — Signal Health Operational Runtime v1

This runtime combines already-available operational evidence:

- one expected media profile for logical identity;
- one stabilized MediaHealth conclusion;
- one MediaMTXSnapshot for current source evidence;
- one already-derived StreamingMeasurement.

It does not capture MediaMTX, observe media, calculate transport
measurements, stabilize Health, persist events, or own a background loop.
"""

from __future__ import annotations

from app.domain.streaming.expected_media_profile import (
    ExpectedMediaProfile,
)
from app.domain.streaming.media_health import MediaHealth
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentState,
)
from app.noc.current_state.media_health_current_state_resolver import (
    MediaHealthCurrentStateResolver,
)
from app.domain.streaming.metrics import StreamingMeasurement
from app.domain.streaming.models import MediaMTXSnapshot
from app.domain.streaming.signal_health import (
    SignalHealth,
    SignalHealthEvaluator,
)
from app.services.source_transport_health_evaluator import (
    SourceTransportHealthEvaluator,
)


class SignalHealthOperationalRuntime:
    """Compose Source Transport Health and Media Health."""

    def __init__(
        self,
        *,
        source_transport_health_evaluator: (
            SourceTransportHealthEvaluator
        ),
        signal_health_evaluator: SignalHealthEvaluator,
        media_health_current_state_resolver: (
            MediaHealthCurrentStateResolver | None
        ) = None,
    ) -> None:
        self._source_transport_health_evaluator = (
            source_transport_health_evaluator
        )
        self._signal_health_evaluator = signal_health_evaluator
        self._media_health_current_state_resolver = (
            media_health_current_state_resolver
        )


    def process_current_state(
        self,
        *,
        profile: ExpectedMediaProfile,
        media_current_state: MediaHealthCurrentState | None,
        media_snapshot: MediaMTXSnapshot,
        measurement: StreamingMeasurement,
    ) -> SignalHealth:
        """Return Signal Health using effective current Media status."""

        resolver = self._media_health_current_state_resolver

        if resolver is None:
            raise RuntimeError(
                "media_health_current_state_resolver is required "
                "for process_current_state"
            )

        if media_snapshot.captured_at != measurement.captured_at:
            raise ValueError(
                "media_snapshot and measurement must belong "
                "to the same capture instant"
            )

        media_path = media_snapshot.get_path(
            profile.path_name
        )

        if media_path is None:
            raise ValueError(
                "media snapshot does not contain "
                f"path {profile.path_name!r}"
            )

        if media_path.source is None:
            raise ValueError(
                "media snapshot path does not contain "
                f"a source for {profile.path_name!r}"
            )

        path_measurement = measurement.get_path(
            profile.path_name
        )

        if path_measurement is None:
            raise ValueError(
                "streaming measurement does not contain "
                f"path {profile.path_name!r}"
            )

        source_transport_health = (
            self._source_transport_health_evaluator.evaluate(
                service_id=profile.service_id,
                source_type=media_path.source.source_type,
                measurement=path_measurement,
            )
        )

        effective_media_status = resolver.resolve(
            state=media_current_state,
            now=media_snapshot.captured_at,
        )

        return self._signal_health_evaluator.evaluate(
            profile_id=profile.profile_id,
            service_id=profile.service_id,
            path_name=profile.path_name,
            media_status=effective_media_status,
            transport_health=source_transport_health,
        )

    def process_operational_current_state(
        self,
        *,
        profile,
        dynamic_media_current_state,
        quality_status,
        media_snapshot,
        measurement,
        max_age_seconds,
    ):
        """Compose Signal Health from validated operational evidence.

        Dynamic availability is independent of profile conformance.
        UNKNOWN quality cannot certify complete Media HEALTHY.
        """
        from datetime import datetime
        from math import isfinite

        from app.domain.streaming.health import HealthStatus
        from app.domain.streaming.operational_media_health import (
            OperationalMediaHealthEvaluator,
        )
        from app.noc.current_state.dynamic_media_current_state import (
            DynamicMediaCurrentState,
        )

        if not isinstance(profile, ExpectedMediaProfile):
            raise TypeError(
                "profile must be ExpectedMediaProfile"
            )

        if not isinstance(quality_status, HealthStatus):
            raise TypeError(
                "quality_status must be HealthStatus"
            )

        if quality_status is not HealthStatus.UNKNOWN:
            raise ValueError(
                "quality_status must be UNKNOWN until "
                "observation-bound quality evidence is supported"
            )

        if (
            isinstance(max_age_seconds, bool)
            or not isinstance(max_age_seconds, (int, float))
        ):
            raise TypeError(
                "max_age_seconds must be a finite number"
            )

        max_age_seconds = float(max_age_seconds)

        if not isfinite(max_age_seconds):
            raise ValueError(
                "max_age_seconds must be finite"
            )

        if max_age_seconds < 0:
            raise ValueError(
                "max_age_seconds must be non-negative"
            )

        if dynamic_media_current_state is not None:
            if not isinstance(
                dynamic_media_current_state,
                DynamicMediaCurrentState,
            ):
                raise TypeError(
                    "dynamic_media_current_state must be "
                    "DynamicMediaCurrentState or None"
                )

            state = dynamic_media_current_state

            if (
                state.profile_id != profile.profile_id
                or state.service_id != profile.service_id
                or state.path_name != profile.path_name
            ):
                raise ValueError(
                    "dynamic media current-state identity mismatch"
                )

        if media_snapshot.captured_at != measurement.captured_at:
            raise ValueError(
                "media_snapshot and measurement must belong "
                "to the same capture instant"
            )

        now = media_snapshot.captured_at

        if not isinstance(now, datetime):
            raise TypeError(
                "snapshot captured_at must be datetime"
            )

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError(
                "snapshot captured_at must be timezone-aware"
            )

        media_path = media_snapshot.get_path(
            profile.path_name
        )

        if media_path is None:
            raise ValueError(
                "media snapshot does not contain "
                f"path {profile.path_name!r}"
            )

        if media_path.source is None:
            raise ValueError(
                "media snapshot path does not contain "
                f"a source for {profile.path_name!r}"
            )

        path_measurement = measurement.get_path(
            profile.path_name
        )

        if path_measurement is None:
            raise ValueError(
                "streaming measurement does not contain "
                f"path {profile.path_name!r}"
            )

        availability_status = HealthStatus.UNKNOWN

        if dynamic_media_current_state is not None:
            age_seconds = (
                now - dynamic_media_current_state.observed_at
            ).total_seconds()

            if age_seconds < 0:
                raise ValueError(
                    "dynamic media observation cannot be in the future"
                )

            if age_seconds <= max_age_seconds:
                availability_status = (
                    dynamic_media_current_state
                    .availability_health.status
                )

        # Quality is an explicit conclusion supplied by the caller.
        # This method does not claim to produce quality evidence.
        # Until an observation-bound quality contract is integrated,
        # callers must supply UNKNOWN when quality is unverified.
        effective_media_status = (
            OperationalMediaHealthEvaluator
            .evaluate_operational_status(
                availability_status=availability_status,
                quality_status=quality_status,
            )
        )

        source_transport_health = (
            self._source_transport_health_evaluator.evaluate(
                service_id=profile.service_id,
                source_type=media_path.source.source_type,
                measurement=path_measurement,
            )
        )

        return self._signal_health_evaluator.evaluate(
            profile_id=profile.profile_id,
            service_id=profile.service_id,
            path_name=profile.path_name,
            media_status=effective_media_status,
            transport_health=source_transport_health,
        )

    def process(
        self,
        *,
        profile: ExpectedMediaProfile,
        media_health: MediaHealth,
        media_snapshot: MediaMTXSnapshot,
        measurement: StreamingMeasurement,
    ) -> SignalHealth:
        """Return one Signal Health conclusion from coherent evidence."""

        if media_snapshot.captured_at != measurement.captured_at:
            raise ValueError(
                "media_snapshot and measurement must belong "
                "to the same capture instant"
            )

        media_path = media_snapshot.get_path(
            profile.path_name
        )

        if media_path is None:
            raise ValueError(
                "media snapshot does not contain "
                f"path {profile.path_name!r}"
            )

        if media_path.source is None:
            raise ValueError(
                "media snapshot path does not contain "
                f"a source for {profile.path_name!r}"
            )

        path_measurement = measurement.get_path(
            profile.path_name
        )

        if path_measurement is None:
            raise ValueError(
                "streaming measurement does not contain "
                f"path {profile.path_name!r}"
            )

        source_transport_health = (
            self._source_transport_health_evaluator.evaluate(
                service_id=profile.service_id,
                source_type=media_path.source.source_type,
                measurement=path_measurement,
            )
        )

        return self._signal_health_evaluator.evaluate(
            media_health=media_health,
            transport_health=source_transport_health,
        )
