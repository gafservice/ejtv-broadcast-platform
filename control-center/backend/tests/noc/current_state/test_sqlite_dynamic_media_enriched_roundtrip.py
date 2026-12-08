"""RED-009: SQLite must preserve enriched per-track metadata.

Synthetic observations only. No production database access.
"""

from datetime import datetime, timezone

from app.adapters.media.ffprobe_track_inventory_adapter import (
    FFprobeTrackInventoryAdapter,
)
from app.domain.streaming.operational_media_health import (
    OperationalMediaComponent,
    OperationalMediaHealthEvaluator,
)
from app.noc.current_state.dynamic_media_current_state import (
    DynamicMediaCurrentState,
)
from app.noc.current_state.sqlite_dynamic_media_current_state_repository import (
    SQLiteDynamicMediaCurrentStateRepository,
)


def make_enriched_state():
    payload = {
        "streams": [
            {
                "index": 0,
                "codec_type": "video",
                "codec_name": "h264",
                "profile": "Main",
                "level": 40,
                "width": 1920,
                "height": 1080,
                "avg_frame_rate": "30000/1001",
                "bit_rate": "6000000",
                "pix_fmt": "yuv420p",
            },
            {
                "index": 3,
                "codec_type": "video",
                "codec_name": "hevc",
                "profile": "Main 10",
                "level": 120,
                "width": 1280,
                "height": 720,
                "avg_frame_rate": "25/1",
                "bit_rate": "3500000",
                "pix_fmt": "yuv420p10le",
            },
            {
                "index": 5,
                "codec_type": "audio",
                "codec_name": "aac",
                "profile": "LC",
                "sample_rate": "48000",
                "channels": 2,
                "channel_layout": "stereo",
                "bit_rate": "192000",
            },
            {
                "index": 8,
                "codec_type": "audio",
                "codec_name": "opus",
                "sample_rate": "48000",
                "channels": 6,
                "channel_layout": "5.1",
            },
        ]
    }

    inventory = FFprobeTrackInventoryAdapter().convert(
        payload,
        service_id="ejtv",
        path_name="ejtv",
    )

    components = tuple(
        OperationalMediaComponent(
            component_id=f"stream-{track.stream_index}",
            component_type=track.component_type,
            availability=track.availability,
        )
        for track in inventory.tracks
    )

    health = OperationalMediaHealthEvaluator().evaluate_components(
        service_id="ejtv",
        path_name="ejtv",
        components=components,
    )

    return DynamicMediaCurrentState(
        profile_id="ejtv-main",
        service_id="ejtv",
        path_name="ejtv",
        observed_at=datetime.now(timezone.utc),
        inventory=inventory,
        availability_health=health,
    )


def test_red009_enriched_metadata_survives_sqlite_roundtrip(tmp_path):
    state = make_enriched_state()

    repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=tmp_path / "red009.db",
    )

    repository.save(state=state)

    restored = repository.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert restored is not None
    assert restored.inventory == state.inventory
    assert restored.availability_health == state.availability_health
    assert restored == state


def test_red009_enriched_metadata_survives_reopen(tmp_path):
    database_path = tmp_path / "red009-reopen.db"

    state = make_enriched_state()

    first_repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    first_repository.save(state=state)

    reopened_repository = SQLiteDynamicMediaCurrentStateRepository(
        database_path=database_path,
    )

    restored = reopened_repository.latest(
        profile_id=state.profile_id,
        service_id=state.service_id,
        path_name=state.path_name,
    )

    assert restored is not None

    original_tracks = state.inventory.tracks
    restored_tracks = restored.inventory.tracks

    assert len(restored_tracks) == len(original_tracks)

    for original, recovered in zip(
        original_tracks,
        restored_tracks,
    ):
        assert recovered == original
