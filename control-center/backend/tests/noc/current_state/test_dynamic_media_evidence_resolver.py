"""Contract for freshness-aware dynamic media availability evidence."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.domain.streaming.health import HealthStatus
from app.noc.current_state.dynamic_media_evidence_resolver import (
    DynamicMediaEvidenceResolver,
)


NOW = datetime(2026, 11, 2, 20, 0, tzinfo=timezone.utc)


def state_at(*, observed_at, status=HealthStatus.HEALTHY):
    """Synthetic state; no database or stream access."""
    return SimpleNamespace(
        observed_at=observed_at,
        availability_health=SimpleNamespace(status=status),
    )


def test_missing_observation_is_unknown():
    resolver = DynamicMediaEvidenceResolver(max_age_seconds=16.0)

    result = resolver.resolve(state=None, now=NOW)

    assert result.status is HealthStatus.UNKNOWN
    assert result.evidence_scope == "TRACK_AVAILABILITY"


def test_fresh_observation_preserves_availability_status():
    resolver = DynamicMediaEvidenceResolver(max_age_seconds=16.0)

    result = resolver.resolve(
        state=state_at(observed_at=NOW - timedelta(seconds=5)),
        now=NOW,
    )

    assert result.status is HealthStatus.HEALTHY
    assert result.evidence_scope == "TRACK_AVAILABILITY"


def test_stale_observation_is_unknown():
    resolver = DynamicMediaEvidenceResolver(max_age_seconds=16.0)

    result = resolver.resolve(
        state=state_at(observed_at=NOW - timedelta(seconds=20)),
        now=NOW,
    )

    assert result.status is HealthStatus.UNKNOWN
    assert result.evidence_scope == "TRACK_AVAILABILITY"


def test_future_observation_is_unknown():
    resolver = DynamicMediaEvidenceResolver(max_age_seconds=16.0)

    result = resolver.resolve(
        state=state_at(observed_at=NOW + timedelta(seconds=1)),
        now=NOW,
    )

    assert result.status is HealthStatus.UNKNOWN
    assert result.evidence_scope == "TRACK_AVAILABILITY"


def test_invalid_freshness_configuration_is_rejected():
    with pytest.raises(ValueError):
        DynamicMediaEvidenceResolver(max_age_seconds=0)
