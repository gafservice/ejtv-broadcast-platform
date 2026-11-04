"""Contract for per-track operational measurement planning."""

import pytest

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)

from app.domain.streaming.dynamic_measurement_selector import (
    MeasurementCapability,
)

from app.domain.streaming.per_track_measurement_planner import (
    PerTrackMeasurementPlanner,
)


def make_inventory(*tracks):
    return ObservedMediaInventory(
        service_id="enlace",
        path_name="enlace",
        observation_complete=True,
        tracks=tuple(
            ObservedMediaTrack(
                stream_index=index,
                component_type=kind,
                codec=codec,
                availability=EvidenceAvailability.AVAILABLE,
            )
            for index, kind, codec in tracks
        ),
    )


def make_capability(dimension, component_type):
    return MeasurementCapability(
        dimension=dimension,
        component_types=(component_type,),
    )


def plan(inventory, capabilities):
    return PerTrackMeasurementPlanner().plan(
        inventory=inventory,
        capabilities=capabilities,
    )


def test_each_audio_track_has_independent_measurement():
    result = plan(
        make_inventory(
            (0, "video", "h264"),
            (1, "audio", "aac"),
            (2, "audio", "ac3"),
        ),
        (
            make_capability("silence_detection", "audio"),
        ),
    )

    audio_plans = [
        item
        for item in result.tracks
        if item.component_type == "audio"
    ]

    assert len(audio_plans) == 2
    assert {item.stream_index for item in audio_plans} == {1, 2}

    for item in audio_plans:
        assert "silence_detection" in item.measurements


def test_video_measurement_not_assigned_to_audio():
    result = plan(
        make_inventory(
            (0, "video", "h264"),
            (1, "audio", "aac"),
        ),
        (
            make_capability("freeze_detection", "video"),
        ),
    )

    by_index = {
        item.stream_index: item
        for item in result.tracks
    }

    assert "freeze_detection" in by_index[0].measurements
    assert "freeze_detection" not in by_index[1].measurements


def test_subtitle_track_is_preserved():
    result = plan(
        make_inventory(
            (0, "video", "h264"),
            (3, "subtitle", "dvb_subtitle"),
        ),
        (
            make_capability("subtitle_presence", "subtitle"),
        ),
    )

    subtitle = next(
        item
        for item in result.tracks
        if item.stream_index == 3
    )

    assert subtitle.component_type == "subtitle"
    assert subtitle.codec == "dvb_subtitle"
    assert "subtitle_presence" in subtitle.measurements


def test_disabled_capability_not_scheduled():
    result = plan(
        make_inventory(
            (0, "video", "h264"),
        ),
        (
            MeasurementCapability(
                dimension="freeze_detection",
                component_types=("video",),
                enabled=False,
            ),
        ),
    )

    assert result.tracks[0].measurements == ()


def test_codec_specific_capability():
    result = plan(
        make_inventory(
            (0, "video", "hevc"),
        ),
        (
            MeasurementCapability(
                dimension="h264_structure",
                component_types=("video",),
                codecs=("h264",),
            ),
        ),
    )

    assert result.tracks[0].measurements == ()


def test_service_identity_preserved():
    result = plan(
        make_inventory(
            (0, "video", "h264"),
        ),
        (),
    )

    assert result.service_id == "enlace"
    assert result.path_name == "enlace"


def test_empty_inventory_produces_no_track_plans():
    result = plan(
        make_inventory(),
        (),
    )

    assert result.tracks == ()


def test_duplicate_capabilities_rejected():
    with pytest.raises(ValueError):
        plan(
            make_inventory(
                (0, "video", "h264"),
            ),
            (
                make_capability("freeze_detection", "video"),
                make_capability("freeze_detection", "video"),
            ),
        )
