"""RED-007: descriptive evidence from one dual FFprobe acquisition.

This contract must not infer operational media health from metadata.
"""

from dataclasses import fields
from datetime import datetime, timezone

import pytest

from app.adapters.media.ffprobe_dual_observation import (
    DualMediaObservationResult,
)
from app.adapters.media.ffprobe_track_description_producer import (
    FFprobeTrackDescriptionProducer,
    TrackDescriptionBatch,
)
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    InputMediaObservation,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


OBSERVED_AT = datetime(
    2026, 11, 20, 12, 0, tzinfo=timezone.utc
)


def make_capture(
    *,
    observation_id: str,
    tracks: tuple[ObservedMediaTrack, ...],
) -> DualMediaObservationResult:
    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=OBSERVED_AT,
        ),
        instance_id=NodeInstanceId("ejtv-01"),
        service_id="impact",
        observed_at=OBSERVED_AT,
        path_name="impact",
        container=None,
        video=None,
        audio=None,
    )

    inventory = ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=True,
        tracks=tracks,
    )

    return DualMediaObservationResult(
        observation=observation,
        inventory=inventory,
        observation_id=observation_id,
    )


def sample_tracks() -> tuple[ObservedMediaTrack, ...]:
    return (
        ObservedMediaTrack(
            stream_index=0,
            component_type="video",
            codec="h264",
            availability=EvidenceAvailability.AVAILABLE,
        ),
        ObservedMediaTrack(
            stream_index=2,
            component_type="audio",
            codec="aac",
            availability=EvidenceAvailability.AVAILABLE,
        ),
        ObservedMediaTrack(
            stream_index=5,
            component_type="audio",
            codec="opus",
            availability=EvidenceAvailability.AVAILABLE,
        ),
    )


def test_red007_preserves_every_track_and_discontinuous_indices():
    capture = make_capture(
        observation_id="capture-001",
        tracks=sample_tracks(),
    )

    result = FFprobeTrackDescriptionProducer().produce(capture)

    assert isinstance(result, TrackDescriptionBatch)
    assert result.observation_id == "capture-001"
    assert result.service_id == "impact"
    assert result.path_name == "impact"
    assert result.observed_at == OBSERVED_AT

    assert [
        track.stream_index for track in result.tracks
    ] == [0, 2, 5]

    assert [
        track.component_type for track in result.tracks
    ] == ["video", "audio", "audio"]

    assert [
        track.codec for track in result.tracks
    ] == ["h264", "aac", "opus"]


def test_red007_preserves_observed_availability():
    capture = make_capture(
        observation_id="capture-002",
        tracks=(
            ObservedMediaTrack(
                stream_index=7,
                component_type="video",
                codec="hevc",
                availability=EvidenceAvailability.INSUFFICIENT,
            ),
        ),
    )

    result = FFprobeTrackDescriptionProducer().produce(capture)

    assert result.tracks[0].availability is (
        EvidenceAvailability.INSUFFICIENT
    )


def test_red007_empty_inventory_is_not_healthy():
    capture = make_capture(
        observation_id="capture-empty",
        tracks=(),
    )

    result = FFprobeTrackDescriptionProducer().produce(capture)

    assert result.tracks == ()


def test_red007_separate_acquisitions_keep_separate_identity():
    producer = FFprobeTrackDescriptionProducer()

    first = producer.produce(
        make_capture(
            observation_id="capture-first",
            tracks=sample_tracks(),
        )
    )

    second = producer.produce(
        make_capture(
            observation_id="capture-second",
            tracks=sample_tracks(),
        )
    )

    assert first.observation_id == "capture-first"
    assert second.observation_id == "capture-second"
    assert first.observation_id != second.observation_id


def test_red007_description_contract_has_no_health_status():
    capture = make_capture(
        observation_id="capture-descriptive",
        tracks=sample_tracks(),
    )

    result = FFprobeTrackDescriptionProducer().produce(capture)

    assert "status" not in {
        field.name for field in fields(result)
    }

    for track in result.tracks:
        assert "status" not in {
            field.name for field in fields(track)
        }


def test_red007_rejects_mismatched_service_identity():
    capture = make_capture(
        observation_id="capture-invalid",
        tracks=sample_tracks(),
    )

    mismatched_inventory = ObservedMediaInventory(
        service_id="ejtv",
        path_name="impact",
        observation_complete=True,
        tracks=sample_tracks(),
    )

    invalid_capture = DualMediaObservationResult(
        observation=capture.observation,
        inventory=mismatched_inventory,
        observation_id=capture.observation_id,
    )

    with pytest.raises(ValueError):
        FFprobeTrackDescriptionProducer().produce(
            invalid_capture
        )
