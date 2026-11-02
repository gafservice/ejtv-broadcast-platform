"""Contract tests for normalized media observation JSON codec."""

import json
from datetime import datetime, timezone

import pytest

from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    ContainerObservation,
    EvidenceAvailability,
    FrameRateObservation,
    InputMediaObservation,
    MPEGTSObservation,
    MPEGTSProgramObservation,
    MPEGTSStreamObservation,
    VideoTrackObservation,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.current_state.media_observation_codec import (
    MediaObservationCodec,
)


OBSERVED_AT = datetime(
    2026, 10, 30, 12, 0, tzinfo=timezone.utc
)


def make_observation(**overrides):
    values = {
        "node_id": NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=OBSERVED_AT,
        ),
        "instance_id": NodeInstanceId("instance-01"),
        "service_id": "ejtv",
        "path_name": "ejtv",
        "observed_at": OBSERVED_AT,
        "container": None,
        "video": None,
        "audio": None,
    }

    values.update(overrides)

    return InputMediaObservation(**values)


def test_codec_round_trip_preserves_identity():
    observation = make_observation()

    encoded = MediaObservationCodec.encode(observation)
    decoded = MediaObservationCodec.decode(encoded)

    assert decoded == observation


def test_codec_round_trip_preserves_video_and_audio():
    observation = make_observation(
        video=VideoTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="h264",
            profile="Constrained Baseline",
            level="4.0",
            width=1920,
            height=1080,
            frame_rate=FrameRateObservation(
                numerator=30000,
                denominator=1001,
            ),
        ),
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            profile="LC",
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )

    encoded = MediaObservationCodec.encode(observation)
    decoded = MediaObservationCodec.decode(encoded)

    assert decoded == observation
    assert decoded.video.codec == "h264"
    assert decoded.video.frame_rate.numerator == 30000
    assert decoded.audio.sample_rate == 48000


def test_codec_round_trip_preserves_mpegts_topology():
    mpegts = MPEGTSObservation(
        availability=EvidenceAvailability.AVAILABLE,
        transport_packet_count=100,
        sync_error_count=0,
        malformed_packet_count=0,
        transport_error_indicator_count=0,
        continuity_check_count=100,
        continuity_error_count=0,
        discontinuity_indicator_count=0,
        programs=(
            MPEGTSProgramObservation(
                program_number=1,
                pmt_pid=4096,
                pcr_pid=256,
                streams=(
                    MPEGTSStreamObservation(
                        pid=256,
                        stream_type=27,
                    ),
                ),
            ),
        ),
    )

    observation = make_observation(
        container=ContainerObservation(
            availability=EvidenceAvailability.AVAILABLE,
            container_type="mpegts",
            mpegts=mpegts,
        ),
    )

    encoded = MediaObservationCodec.encode(observation)
    decoded = MediaObservationCodec.decode(encoded)

    assert decoded == observation
    assert isinstance(
        decoded.container.mpegts.programs,
        tuple,
    )


def test_codec_encoding_is_deterministic():
    observation = make_observation()

    first = MediaObservationCodec.encode(observation)
    second = MediaObservationCodec.encode(observation)

    assert first == second
    assert isinstance(json.loads(first), dict)


def test_codec_rejects_invalid_encode_input():
    with pytest.raises(TypeError):
        MediaObservationCodec.encode("invalid")


def test_codec_rejects_invalid_decode_input():
    with pytest.raises(TypeError):
        MediaObservationCodec.decode(None)


def test_codec_rejects_non_object_json():
    with pytest.raises(ValueError):
        MediaObservationCodec.decode("[]")
