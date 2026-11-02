"""Contract tests for Media Observation freshness."""

from datetime import datetime, timedelta, timezone

import pytest

from app.noc.current_state.media_observation_freshness import (
    MediaObservationFreshnessPolicy,
)


NOW = datetime(
    2026, 10, 30, 12, 0,
    tzinfo=timezone.utc,
)


def test_fresh_observation():
    policy = MediaObservationFreshnessPolicy(
        max_age_seconds=16.0,
    )

    result = policy.evaluate(
        observed_at=NOW - timedelta(seconds=5),
        now=NOW,
    )

    assert result.status == "fresh"
    assert result.age_seconds == 5.0


def test_stale_observation():
    policy = MediaObservationFreshnessPolicy(
        max_age_seconds=16.0,
    )

    result = policy.evaluate(
        observed_at=NOW - timedelta(seconds=25),
        now=NOW,
    )

    assert result.status == "stale"
    assert result.age_seconds == 25.0


def test_boundary_is_fresh():
    policy = MediaObservationFreshnessPolicy(
        max_age_seconds=16.0,
    )

    result = policy.evaluate(
        observed_at=NOW - timedelta(seconds=16),
        now=NOW,
    )

    assert result.status == "fresh"


def test_future_observation():
    policy = MediaObservationFreshnessPolicy(
        max_age_seconds=16.0,
    )

    result = policy.evaluate(
        observed_at=NOW + timedelta(seconds=2),
        now=NOW,
    )

    assert result.status == "future"


@pytest.mark.parametrize(
    "value",
    [0, -1],
)
def test_invalid_threshold(value):
    with pytest.raises(ValueError):
        MediaObservationFreshnessPolicy(
            max_age_seconds=value,
        )
