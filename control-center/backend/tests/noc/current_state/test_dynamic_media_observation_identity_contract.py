"""RED-010: observation identity must survive dynamic state persistence.

Synthetic evidence only. SQLite databases are isolated by tmp_path.
"""

import json
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
)
from app.noc.runtime.dynamic_media_state_builder import (
    DynamicMediaStateBuilder,
)


OBSERVED_AT = datetime(
    2026, 11, 21, 0, 0, tzinfo=timezone.utc
)


def make_inventory():
    return ObservedMediaInventory(
        service_id="ejtv",
        path_name="ejtv",
        observation_complete=True,
        tracks=(
            ObservedMediaTrack(
                stream_index=0,
                component_type="video",
                codec="h264",
                availability=EvidenceAvailability.AVAILABLE,
            ),
            ObservedMediaTrack(
                stream_index=1,
                component_type="audio",
                codec="aac",
                availability=EvidenceAvailability.AVAILABLE,
            ),
        ),
    )


def make_state():
    return DynamicMediaStateBuilder().build(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        observed_at=OBSERVED_AT,
        inventory=make_inventory(),
    )


def test_red010_current_state_accepts_and_normalizes_identity():
    state = replace(
        make_state(),
        observation_id="  synthetic-capture-001  ",
    )

    assert state.observation_id == "synthetic-capture-001"


def test_red010_builder_propagates_identity():
    state = DynamicMediaStateBuilder().build(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        observed_at=OBSERVED_AT,
        inventory=make_inventory(),
        observation_id="synthetic-capture-002",
    )

    assert state.observation_id == "synthetic-capture-002"


def test_red010_identity_survives_sqlite_reopen(tmp_path):
    state = replace(
        make_state(),
        observation_id="synthetic-capture-003",
    )

    database_path = tmp_path / "red010-identity.db"

    first = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )
    first.save(state=state)

    reopened = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    restored = reopened.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert restored is not None
    assert restored.observation_id == state.observation_id
    assert restored == state


def test_red010_legacy_json_has_optional_identity():
    state = make_state()

    payload = json.loads(
        SQLiteDynamicMediaCurrentStateRepository._encode(state)
    )

    payload.pop("observation_id", None)

    restored = SQLiteDynamicMediaCurrentStateRepository._decode(
        json.dumps(payload)
    )

    assert restored.observation_id is None
    assert restored.inventory == state.inventory
    assert restored.availability_health == state.availability_health


@pytest.mark.parametrize(
    "invalid,exception",
    [
        ("", ValueError),
        ("   ", ValueError),
        (123, TypeError),
    ],
)
def test_red010_invalid_identity_is_rejected(
    invalid,
    exception,
):
    with pytest.raises(exception):
        replace(
            make_state(),
            observation_id=invalid,
        )
