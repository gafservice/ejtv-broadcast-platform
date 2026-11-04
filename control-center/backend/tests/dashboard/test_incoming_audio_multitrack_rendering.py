"""Optional multipista rendering without production acquisition."""

from datetime import datetime, timezone
from types import SimpleNamespace

from rich.console import Console

from app.dashboard.renderers.incoming_audio_cards_renderer import (
    IncomingAudioCardsRenderer,
)
from app.domain.streaming.media_observation import (
    AudioTrackObservation,
    EvidenceAvailability,
    InputMediaObservation,
)
from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
    ObservedMediaTrack,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


NOW = datetime(2026, 11, 4, 15, 0, tzinfo=timezone.utc)


def legacy_state():
    observation = InputMediaObservation(
        node_id=NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=NOW,
        ),
        instance_id=NodeInstanceId("test-instance"),
        service_id="impact",
        observed_at=NOW,
        path_name="impact",
        audio=AudioTrackObservation(
            availability=EvidenceAvailability.AVAILABLE,
            codec="aac",
            profile="LC",
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )

    return MediaObservationCurrentState(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=NOW,
        observation=observation,
    )


def dynamic_state(tracks, complete=True):
    inventory = ObservedMediaInventory(
        service_id="impact",
        path_name="impact",
        observation_complete=complete,
        tracks=tuple(tracks),
    )

    return SimpleNamespace(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=NOW,
        inventory=inventory,
    )


def track(index, codec="aac", component_type="audio"):
    return ObservedMediaTrack(
        stream_index=index,
        component_type=component_type,
        codec=codec,
        availability=EvidenceAvailability.AVAILABLE,
    )


def render(dynamic_states=()):
    panel = IncomingAudioCardsRenderer().render(
        (legacy_state(),),
        selected_path_name="impact",
        dynamic_states=dynamic_states,
    )

    console = Console(
        width=140,
        force_terminal=False,
        color_system=None,
        record=True,
    )
    console.print(panel)
    return console.export_text()


def test_absent_inventory_preserves_legacy_audio():
    output = render()

    assert "aac" in output
    assert "48000" in output
    assert "stereo" in output
    assert "Inventory" in output
    assert "N/A" in output


def test_multiple_audio_tracks_are_distinct():
    state = dynamic_state(
        (
            track(0, component_type="video", codec="h264"),
            track(1, codec="aac"),
            track(2, codec="mp2"),
            track(3, codec=None),
        )
    )

    output = render((state,))

    assert "Audio tracks" in output
    assert "Track 1" in output
    assert "Track 2" in output
    assert "Track 3" in output
    assert "mp2" in output
    assert "Track 0" not in output


def test_complete_inventory_without_audio_reports_zero():
    state = dynamic_state(
        (track(0, component_type="video", codec="h264"),),
        complete=True,
    )

    output = render((state,))

    assert "COMPLETE" in output
    assert "Audio tracks" in output
    assert "UNKNOWN" not in output


def test_incomplete_inventory_without_audio_is_unknown():
    state = dynamic_state((), complete=False)

    output = render((state,))

    assert "INCOMPLETE" in output
    assert "UNKNOWN" in output


def test_unrelated_inventory_is_not_assigned_to_selected_service():
    state = dynamic_state((track(1),))
    state.service_id = "another-service"

    output = render((state,))

    assert "Inventory" in output
    assert "Track 1" not in output


def test_dynamic_inventory_without_legacy_observation():
    state = dynamic_state(
        (
            track(0, component_type="video", codec="h264"),
            track(1, codec="aac"),
            track(2, codec="mp2"),
            track(3, codec="aac"),
        )
    )

    panel = IncomingAudioCardsRenderer().render(
        (),
        selected_path_name="impact",
        dynamic_states=(state,),
    )

    console = Console(
        width=140,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(panel)
    output = console.export_text()

    assert "Legacy audio evidence" in output
    assert "Audio tracks" in output
    assert "Track 1" in output
    assert "Track 2" in output
    assert "Track 3" in output
    assert "mp2" in output
    assert "Track 0" not in output


def test_dynamic_inventory_isolated_from_other_paths():
    state = dynamic_state((track(1),))

    for selected_path in ("ejtv", "enlace"):
        panel = IncomingAudioCardsRenderer().render(
            (),
            selected_path_name=selected_path,
            dynamic_states=(state,),
        )

        console = Console(
            width=140,
            force_terminal=False,
            color_system=None,
            record=True,
        )

        console.print(panel)
        output = console.export_text()

        assert "Track 1" not in output
        assert "Metrics: N/A" in output


def test_ambiguous_dynamic_inventory_is_not_selected():
    first = dynamic_state((track(1),))
    second = dynamic_state((track(2),))

    panel = IncomingAudioCardsRenderer().render(
        (),
        selected_path_name="impact",
        dynamic_states=(first, second),
    )

    console = Console(
        width=140,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    console.print(panel)
    output = console.export_text()

    assert "AMBIGUOUS PROFILE" in output
    assert "Track 1" not in output
    assert "Track 2" not in output
