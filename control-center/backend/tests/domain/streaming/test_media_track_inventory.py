"""Contract for normalized multitrack media inventories.

A complete ffprobe response describes the tracks returned by
that probe, not necessarily every track present in the source.

An incomplete probe must not be interpreted as confirmed
absence of media components.
"""

import pytest

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaTrack,
    ObservedMediaInventory,
)


def track(index, kind, codec=None):
    return ObservedMediaTrack(
        stream_index=index,
        component_type=kind,
        codec=codec,
        availability=EvidenceAvailability.AVAILABLE,
    )


def test_inventory_preserves_multiple_audio_tracks():
    inventory = ObservedMediaInventory(
        service_id="multiaudio",
        path_name="multiaudio",
        observation_complete=True,
        tracks=(
            track(0, "video", "h264"),
            track(1, "audio", "aac"),
            track(2, "audio", "aac"),
            track(3, "audio", "ac3"),
        ),
    )

    assert len(inventory.tracks) == 4

    assert [
        item.stream_index
        for item in inventory.tracks
    ] == [0, 1, 2, 3]

    assert [
        item.component_type
        for item in inventory.tracks
    ] == [
        "video",
        "audio",
        "audio",
        "audio",
    ]


def test_inventory_accepts_future_component_types():
    inventory = ObservedMediaInventory(
        service_id="future",
        path_name="future",
        observation_complete=True,
        tracks=(
            track(0, "video", "hevc"),
            track(1, "subtitle", "dvb_subtitle"),
            track(2, "data"),
            track(3, "timed_metadata"),
        ),
    )

    assert len(inventory.tracks) == 4

    assert inventory.tracks[3].component_type == (
        "timed_metadata"
    )


def test_empty_complete_inventory_is_not_probe_failure():
    inventory = ObservedMediaInventory(
        service_id="empty",
        path_name="empty",
        observation_complete=True,
        tracks=(),
    )

    assert inventory.observation_complete is True
    assert inventory.tracks == ()


def test_incomplete_inventory_preserves_uncertainty():
    inventory = ObservedMediaInventory(
        service_id="incomplete",
        path_name="incomplete",
        observation_complete=False,
        tracks=(),
    )

    assert inventory.observation_complete is False
    assert inventory.tracks == ()


def test_duplicate_stream_indices_are_rejected():
    with pytest.raises(ValueError):
        ObservedMediaInventory(
            service_id="duplicate",
            path_name="duplicate",
            observation_complete=True,
            tracks=(
                track(1, "audio", "aac"),
                track(1, "audio", "ac3"),
            ),
        )


@pytest.mark.parametrize("index", [-1, True, "1"])
def test_invalid_stream_indices_are_rejected(index):
    with pytest.raises((TypeError, ValueError)):
        track(index, "audio", "aac")


@pytest.mark.parametrize("component_type", ["", " ", None])
def test_invalid_component_types_are_rejected(
    component_type,
):
    with pytest.raises((TypeError, ValueError)):
        track(0, component_type, "aac")


def test_inventory_requires_service_identity():
    with pytest.raises(ValueError):
        ObservedMediaInventory(
            service_id="",
            path_name="test",
            observation_complete=True,
            tracks=(),
        )


def test_inventory_requires_boolean_completeness():
    with pytest.raises(TypeError):
        ObservedMediaInventory(
            service_id="test",
            path_name="test",
            observation_complete="yes",
            tracks=(),
        )
