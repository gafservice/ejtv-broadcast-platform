"""Conservative publication continuity evaluation.

This component compares two MediaMTX path observations.

It does not:
- connect to streaming services;
- execute FFprobe;
- persist data;
- modify transport bitrate calculations;
- generate operational alarms;
- prove continuity across unobserved reconnects.

UNKNOWN must never be interpreted as SAME.
"""

from __future__ import annotations

from enum import StrEnum

from app.domain.streaming.models import MediaPath


class PublicationContinuity(StrEnum):
    """Continuity classification between two path observations."""

    SAME = "SAME"
    CHANGED = "CHANGED"
    UNKNOWN = "UNKNOWN"


class PublicationContinuityEvaluator:
    """Evaluate publication continuity conservatively."""

    def evaluate(
        self,
        *,
        previous: MediaPath | None,
        current: MediaPath | None,
    ) -> PublicationContinuity:

        if previous is not None and not isinstance(
            previous, MediaPath
        ):
            raise TypeError(
                "previous must be MediaPath or None"
            )

        if current is not None and not isinstance(
            current, MediaPath
        ):
            raise TypeError(
                "current must be MediaPath or None"
            )

        if previous is None or current is None:
            return PublicationContinuity.UNKNOWN

        # Different paths cannot represent the same
        # publication identity.
        if previous.name != current.name:
            return PublicationContinuity.CHANGED

        # A previously identified source that disappears
        # represents an observed publication transition.
        if previous.source is not None and current.source is None:
            return PublicationContinuity.CHANGED

        # A newly appearing source also establishes
        # a different publication state.
        if previous.source is None and current.source is not None:
            return PublicationContinuity.CHANGED

        # Compare source type and source ID whenever
        # both source objects are available.
        if previous.source is not None and current.source is not None:

            if (
                previous.source.source_type
                != current.source.source_type
            ):
                return PublicationContinuity.CHANGED

            previous_id = previous.source.source_id
            current_id = current.source.source_id

            if (
                previous_id is not None
                and current_id is not None
                and previous_id != current_id
            ):
                return PublicationContinuity.CHANGED

        # A changed ready_time is positive evidence
        # of a new publication availability period.
        if (
            previous.ready_time is not None
            and current.ready_time is not None
            and previous.ready_time != current.ready_time
        ):
            return PublicationContinuity.CHANGED

        # A non-ready path cannot establish
        # confirmed active publication continuity.
        if not previous.ready or not current.ready:
            return PublicationContinuity.UNKNOWN

        if previous.source is None or current.source is None:
            return PublicationContinuity.UNKNOWN

        # Without source identity, continuity is unknown.
        if (
            previous.source.source_id is None
            or current.source.source_id is None
        ):
            return PublicationContinuity.UNKNOWN

        # Without availability timestamps, continuity
        # cannot be confirmed under this strict policy.
        if (
            previous.ready_time is None
            or current.ready_time is None
        ):
            return PublicationContinuity.UNKNOWN

        return PublicationContinuity.SAME
