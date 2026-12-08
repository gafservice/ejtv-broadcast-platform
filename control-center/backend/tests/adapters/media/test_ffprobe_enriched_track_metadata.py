"""RED-008: enriched metadata from an existing FFprobe payload.

Synthetic tests only. No media connections or persistence.
"""

from dataclasses import fields

from app.adapters.media.ffprobe_track_inventory_adapter import (
    FFprobeTrackInventoryAdapter,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaTrack,
)


def convert(streams):
    return FFprobeTrackInventoryAdapter().convert(
        {"streams": streams},
        service_id="impact",
        path_name="impact",
    )


def test_red008_contract_exposes_enriched_fields():
    names = {
        field.name
        for field in fields(ObservedMediaTrack)
    }

    required = {
        "profile",
        "level",
        "width",
        "height",
        "frame_rate",
        "sample_rate",
        "channels",
        "channel_layout",
        "bit_rate",
        "pixel_format",
    }

    assert required <= names


def test_red008_preserves_video_metadata_per_track():
    inventory = convert([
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
    ])

    first, second = inventory.tracks

    assert first.stream_index == 0
    assert first.profile == "Main"
    assert first.level == "40"
    assert first.width == 1920
    assert first.height == 1080
    assert first.frame_rate.numerator == 30000
    assert first.frame_rate.denominator == 1001
    assert first.bit_rate == 6000000
    assert first.pixel_format == "yuv420p"

    assert second.stream_index == 3
    assert second.codec == "hevc"
    assert second.profile == "Main 10"
    assert second.width == 1280
    assert second.height == 720
    assert second.frame_rate.numerator == 25
    assert second.frame_rate.denominator == 1
    assert second.bit_rate == 3500000
    assert second.pixel_format == "yuv420p10le"


def test_red008_preserves_audio_metadata_per_track():
    inventory = convert([
        {
            "index": 2,
            "codec_type": "audio",
            "codec_name": "aac",
            "profile": "LC",
            "sample_rate": "48000",
            "channels": 2,
            "channel_layout": "stereo",
            "bit_rate": "192000",
        },
        {
            "index": 5,
            "codec_type": "audio",
            "codec_name": "opus",
            "sample_rate": "48000",
            "channels": 6,
            "channel_layout": "5.1",
        },
    ])

    first, second = inventory.tracks

    assert first.stream_index == 2
    assert first.profile == "LC"
    assert first.sample_rate == 48000
    assert first.channels == 2
    assert first.channel_layout == "stereo"
    assert first.bit_rate == 192000

    assert second.stream_index == 5
    assert second.codec == "opus"
    assert second.sample_rate == 48000
    assert second.channels == 6
    assert second.channel_layout == "5.1"
    assert second.bit_rate is None


def test_red008_missing_metadata_remains_optional():
    inventory = convert([
        {
            "index": 7,
            "codec_type": "video",
            "codec_name": "av1",
        },
    ])

    track = inventory.tracks[0]

    assert track.stream_index == 7
    assert track.codec == "av1"
    assert track.profile is None
    assert track.width is None
    assert track.height is None
    assert track.frame_rate is None
    assert track.bit_rate is None
    assert track.pixel_format is None


def test_red008_invalid_optional_values_do_not_invent_data():
    inventory = convert([
        {
            "index": 9,
            "codec_type": "video",
            "codec_name": "h264",
            "width": -1,
            "height": 0,
            "avg_frame_rate": "0/0",
            "bit_rate": "N/A",
            "pix_fmt": "",
        },
    ])

    track = inventory.tracks[0]

    assert track.width is None
    assert track.height is None
    assert track.frame_rate is None
    assert track.bit_rate is None
    assert track.pixel_format is None


def test_red008_no_operational_health_field():
    names = {
        field.name
        for field in fields(ObservedMediaTrack)
    }

    assert "status" not in names
    assert "health_status" not in names
