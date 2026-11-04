"""Single FFprobe invocation producing legacy and multitrack views."""

from datetime import datetime, timezone

import pytest

from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId

from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    InputMediaObservation,
)

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)


def identities():
    now = datetime.now(timezone.utc)

    return (
        NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=now,
        ),
        NodeInstanceId("ejtv-01-runtime"),
        now,
    )


def test_one_probe_produces_both_observation_views():
    calls = []

    def probe(source):
        calls.append(source)

        return {
            "streams": [
                {
                    "index": 0,
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1920,
                    "height": 1080,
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
            ]
        }

    node_id, instance_id, now = identities()

    result = FFprobeDualObservation(probe=probe).observe(
        node_id=node_id,
        instance_id=instance_id,
        service_id="ejtv",
        source="synthetic://ejtv",
        observed_at=now,
        path_name="ejtv",
    )

    assert calls == ["synthetic://ejtv"]

    assert isinstance(
        result.observation,
        InputMediaObservation,
    )

    assert result.observation.service_id == "ejtv"
    assert result.observation.video.codec == "h264"
    assert result.observation.audio.codec == "aac"

    assert len(result.inventory.tracks) == 3

    assert [
        item.stream_index
        for item in result.inventory.tracks
    ] == [0, 1, 2]

    assert [
        item.codec
        for item in result.inventory.tracks
    ] == ["h264", "aac", "ac3"]


def test_audio_only_preserves_legacy_and_inventory_views():
    calls = []

    def probe(source):
        calls.append(source)

        return {
            "streams": [
                {
                    "index": 4,
                    "codec_type": "audio",
                    "codec_name": "aac",
                },
                {
                    "index": 8,
                    "codec_type": "audio",
                    "codec_name": "ac3",
                },
            ]
        }

    node_id, instance_id, now = identities()

    result = FFprobeDualObservation(probe=probe).observe(
        node_id=node_id,
        instance_id=instance_id,
        service_id="radio",
        source="synthetic://radio",
        observed_at=now,
        path_name="radio",
    )

    assert len(calls) == 1

    assert (
        result.observation.video.availability
        is EvidenceAvailability.UNAVAILABLE
    )

    assert result.observation.audio.codec == "aac"

    assert len(result.inventory.tracks) == 2

    assert [
        item.stream_index
        for item in result.inventory.tracks
    ] == [4, 8]


def test_probe_failure_is_not_converted_to_absence():
    calls = []

    def probe(source):
        calls.append(source)
        raise TimeoutError("synthetic timeout")

    node_id, instance_id, now = identities()

    with pytest.raises(TimeoutError):
        FFprobeDualObservation(probe=probe).observe(
            node_id=node_id,
            instance_id=instance_id,
            service_id="ejtv",
            source="synthetic://ejtv",
            observed_at=now,
            path_name="ejtv",
        )

    assert len(calls) == 1


def test_invalid_payload_is_not_converted_to_absence():
    calls = []

    def probe(source):
        calls.append(source)
        return {}

    node_id, instance_id, now = identities()

    with pytest.raises(ValueError):
        FFprobeDualObservation(probe=probe).observe(
            node_id=node_id,
            instance_id=instance_id,
            service_id="ejtv",
            source="synthetic://ejtv",
            observed_at=now,
            path_name="ejtv",
        )

    assert len(calls) == 1


def test_empty_valid_payload_preserves_both_views():
    calls = []

    def probe(source):
        calls.append(source)
        return {"streams": []}

    node_id, instance_id, now = identities()

    result = FFprobeDualObservation(probe=probe).observe(
        node_id=node_id,
        instance_id=instance_id,
        service_id="empty",
        source="synthetic://empty",
        observed_at=now,
        path_name="empty",
    )

    assert len(calls) == 1

    assert result.inventory.tracks == ()
    assert result.inventory.observation_complete is True

    assert (
        result.observation.video.availability
        is EvidenceAvailability.UNAVAILABLE
    )

    assert (
        result.observation.audio.availability
        is EvidenceAvailability.UNAVAILABLE
    )
