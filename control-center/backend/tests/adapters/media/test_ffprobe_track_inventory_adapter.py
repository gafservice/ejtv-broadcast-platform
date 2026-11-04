"""FFprobe JSON to normalized multitrack inventory contract."""

import pytest

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
)

from app.adapters.media.ffprobe_track_inventory_adapter import (
    FFprobeTrackInventoryAdapter,
)


def convert(payload):
    return FFprobeTrackInventoryAdapter().convert(
        payload,
        service_id="test-service",
        path_name="test-path",
    )


def test_preserves_all_audio_and_video_tracks():
    result = convert({
        "streams": [
            {
                "index": 0,
                "codec_type": "video",
                "codec_name": "h264",
            },
            {
                "index": 1,
                "codec_type": "audio",
                "codec_name": "aac",
            },
            {
                "index": 2,
                "codec_type": "audio",
                "codec_name": "ac3",
            },
            {
                "index": 3,
                "codec_type": "video",
                "codec_name": "hevc",
            },
        ],
    })

    assert len(result.tracks) == 4
    assert [t.stream_index for t in result.tracks] == [
        0, 1, 2, 3
    ]
    assert [t.codec for t in result.tracks] == [
        "h264", "aac", "ac3", "hevc"
    ]
    assert result.observation_complete is True


def test_preserves_unknown_component_types():
    result = convert({
        "streams": [
            {
                "index": 5,
                "codec_type": "subtitle",
                "codec_name": "dvb_subtitle",
            },
            {
                "index": 7,
                "codec_type": "data",
                "codec_name": "bin_data",
            },
            {
                "index": 9,
                "codec_type": "future_type",
                "codec_name": "future_codec",
            },
        ],
    })

    assert [t.component_type for t in result.tracks] == [
        "subtitle",
        "data",
        "future_type",
    ]


def test_preserves_original_nonsequential_indices():
    result = convert({
        "streams": [
            {
                "index": 3,
                "codec_type": "audio",
                "codec_name": "aac",
            },
            {
                "index": 11,
                "codec_type": "audio",
                "codec_name": "aac",
            },
        ],
    })

    assert [t.stream_index for t in result.tracks] == [
        3, 11
    ]


def test_valid_empty_streams_is_complete_inventory():
    result = convert({"streams": []})

    assert result.tracks == ()
    assert result.observation_complete is True


def test_missing_streams_is_not_confirmed_absence():
    with pytest.raises(ValueError):
        convert({})


def test_invalid_streams_type_is_rejected():
    with pytest.raises(TypeError):
        convert({"streams": "invalid"})


def test_missing_stream_index_is_rejected():
    with pytest.raises(ValueError):
        convert({
            "streams": [
                {
                    "codec_type": "audio",
                    "codec_name": "aac",
                },
            ],
        })


def test_duplicate_stream_indices_are_rejected():
    with pytest.raises(ValueError):
        convert({
            "streams": [
                {"index": 1, "codec_type": "audio"},
                {"index": 1, "codec_type": "video"},
            ],
        })


def test_missing_component_type_is_rejected():
    with pytest.raises(ValueError):
        convert({
            "streams": [
                {
                    "index": 0,
                    "codec_name": "aac",
                },
            ],
        })


def test_missing_codec_does_not_remove_track():
    result = convert({
        "streams": [
            {
                "index": 0,
                "codec_type": "audio",
            },
        ],
    })

    assert len(result.tracks) == 1
    assert result.tracks[0].codec is None
    assert (
        result.tracks[0].availability
        is EvidenceAvailability.AVAILABLE
    )


def test_invalid_stream_entry_is_rejected():
    with pytest.raises(TypeError):
        convert({
            "streams": [
                "invalid",
            ],
        })
