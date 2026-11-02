"""RED contract for INCOMING Transport Health Duration."""

from datetime import datetime, timedelta, timezone

from app.dashboard.renderers.incoming_transport_cards_renderer import (
    IncomingTransportCardsRenderer,
)


REFERENCE = datetime(2026, 11, 1, 20, 0, tzinfo=timezone.utc)


def test_transport_health_duration_uses_health_since():
    since = REFERENCE - timedelta(
        days=1,
        hours=2,
        minutes=3,
        seconds=4,
    )

    result = (
        IncomingTransportCardsRenderer
        ._format_transport_health_duration(
            health_since=since,
            reference_at=REFERENCE,
        )
    )

    assert result == "1d 2h 3m 4s"


def test_transport_health_duration_missing_since():
    result = (
        IncomingTransportCardsRenderer
        ._format_transport_health_duration(
            health_since=None,
            reference_at=REFERENCE,
        )
    )

    assert result == "N/A"


def test_transport_health_duration_rejects_future_since():
    result = (
        IncomingTransportCardsRenderer
        ._format_transport_health_duration(
            health_since=REFERENCE + timedelta(seconds=1),
            reference_at=REFERENCE,
        )
    )

    assert result == "N/A"


def test_transport_health_duration_rejects_missing_reference():
    result = (
        IncomingTransportCardsRenderer
        ._format_transport_health_duration(
            health_since=REFERENCE,
            reference_at=None,
        )
    )

    assert result == "N/A"
