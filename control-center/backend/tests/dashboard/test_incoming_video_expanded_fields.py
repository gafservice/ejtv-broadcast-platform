"""Regression tests for expanded INCOMING VIDEO fields."""

from datetime import datetime, timezone

from rich.console import Console

from app.dashboard.renderers.incoming_video_cards_renderer import (
    IncomingVideoCardsRenderer,
)
from app.domain.streaming.media_observation import (
    EvidenceAvailability,
    FrameRateObservation,
    InputMediaObservation,
    VideoTrackObservation,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


OBSERVED_AT = datetime(
    2026, 11, 4, 15, 0, tzinfo=timezone.utc
)


def build_state(video):
    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=OBSERVED_AT,
        ),
        instance_id=NodeInstanceId("test-instance"),
        service_id="impact",
        observed_at=OBSERVED_AT,
        path_name="impact",
        video=video,
    )

    return MediaObservationCurrentState(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=OBSERVED_AT,
        observation=observation,
    )


def render_video(video):
    panel = IncomingVideoCardsRenderer().render(
        (build_state(video),),
        selected_path_name="impact",
    )

    console = Console(
        width=120,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(panel)

    return console.export_text()


def test_video_expanded_fields_render_real_values():
    video = VideoTrackObservation(
        availability=EvidenceAvailability.AVAILABLE,
        codec="h264",
        profile="Main",
        level="4.0",
        width=1920,
        height=1080,
        frame_rate=FrameRateObservation(
            numerator=30000,
            denominator=1001,
        ),
        gop=None,
    )

    rendered = render_video(video)

    assert "Codec profile" in rendered
    assert "Main" in rendered
    assert "Codec level" in rendered
    assert "4.0" in rendered
    assert "Resolution" in rendered
    assert "1920 x 1080" in rendered
    assert "Frame rate" in rendered
    assert "29.97 fps" in rendered
    assert "GOP average" in rendered
    assert "N/A" in rendered


def test_video_expanded_fields_preserve_missing_values():
    video = VideoTrackObservation(
        availability=EvidenceAvailability.AVAILABLE,
        codec="h264",
    )

    rendered = render_video(video)

    for field in (
        "Codec profile",
        "Codec level",
        "Resolution",
        "Frame rate",
        "GOP average",
    ):
        assert field in rendered

    assert rendered.count("N/A") >= 5


def test_video_expanded_fields_preserve_observation_identity():
    video = VideoTrackObservation(
        availability=EvidenceAvailability.AVAILABLE,
        codec="h264",
        profile="Main",
        width=1920,
        height=1080,
    )

    rendered = render_video(video)

    assert "impact-main" in rendered
    assert "impact" in rendered
    assert "AVAILABLE" in rendered
    assert "h264" in rendered
    assert OBSERVED_AT.isoformat() in rendered
