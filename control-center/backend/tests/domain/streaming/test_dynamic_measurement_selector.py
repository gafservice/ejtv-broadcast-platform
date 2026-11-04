"""Dynamic measurement selection from observed media inventory."""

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
    DynamicMeasurementSelector,
)


def inventory(*tracks, complete=True):
    return ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=complete,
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


def capability(
    dimension,
    *,
    component_types=(),
    codecs=(),
    enabled=True,
):
    return MeasurementCapability(
        dimension=dimension,
        component_types=component_types,
        codecs=codecs,
        enabled=enabled,
    )


def select(media, capabilities, required):
    return DynamicMeasurementSelector().select(
        inventory=media,
        capabilities=capabilities,
        required_dimensions=required,
    )


def test_video_measurement_selected_from_observed_video():
    result = select(
        inventory((0, "video", "h264")),
        (
            capability(
                "freeze_detection",
                component_types=("video",),
            ),
        ),
        ("freeze_detection",),
    )

    assert len(result.requirements) == 1
    requirement = result.requirements[0]
    assert requirement.applicable is True
    assert requirement.supported is True
    assert requirement.required is True


def test_audio_measurement_not_applicable_to_video_only():
    result = select(
        inventory((0, "video", "h264")),
        (
            capability(
                "silence_detection",
                component_types=("audio",),
            ),
        ),
        ("silence_detection",),
    )

    assert result.requirements[0].applicable is False


def test_required_measurement_without_observer_is_unsupported():
    result = select(
        inventory((0, "video", "h264")),
        (),
        ("freeze_detection",),
    )

    requirement = result.requirements[0]

    assert requirement.required is True
    assert requirement.supported is False

    # Without capability metadata, applicability is unknown.
    # It must not be silently classified as NOT_APPLICABLE.
    assert requirement.applicable is True


def test_codec_specific_capability():
    result = select(
        inventory((0, "video", "hevc")),
        (
            capability(
                "h264_structure",
                component_types=("video",),
                codecs=("h264",),
            ),
        ),
        ("h264_structure",),
    )

    assert result.requirements[0].applicable is False


def test_disabled_observer_does_not_claim_support():
    result = select(
        inventory((0, "video", "h264")),
        (
            capability(
                "freeze_detection",
                component_types=("video",),
                enabled=False,
            ),
        ),
        ("freeze_detection",),
    )

    assert result.requirements[0].applicable is True
    assert result.requirements[0].supported is False


def test_multitrack_inventory_is_supported():
    result = select(
        inventory(
            (0, "video", "h264"),
            (1, "audio", "aac"),
            (2, "audio", "ac3"),
            (3, "subtitle", "dvb_subtitle"),
        ),
        (
            capability(
                "audio_presence",
                component_types=("audio",),
            ),
            capability(
                "subtitle_presence",
                component_types=("subtitle",),
            ),
        ),
        ("audio_presence", "subtitle_presence"),
    )

    assert len(result.requirements) == 2
    assert all(
        item.applicable and item.supported
        for item in result.requirements
    )


def test_incomplete_inventory_cannot_prove_non_applicability():
    result = select(
        inventory(
            (0, "video", "h264"),
            complete=False,
        ),
        (
            capability(
                "silence_detection",
                component_types=("audio",),
            ),
        ),
        ("silence_detection",),
    )

    assert result.requirements[0].applicable is True
    assert result.requirements[0].supported is False


def test_duplicate_capabilities_rejected():
    with pytest.raises(ValueError):
        select(
            inventory((0, "video", "h264")),
            (
                capability("freeze_detection"),
                capability("freeze_detection"),
            ),
            ("freeze_detection",),
        )


def test_duplicate_required_dimensions_rejected():
    with pytest.raises(ValueError):
        select(
            inventory((0, "video", "h264")),
            (),
            ("freeze_detection", "freeze_detection"),
        )


def test_result_preserves_service_identity():
    result = select(
        inventory((0, "video", "h264")),
        (),
        ("freeze_detection",),
    )

    assert result.service_id == "impact"
    assert result.path_name == "impact"
