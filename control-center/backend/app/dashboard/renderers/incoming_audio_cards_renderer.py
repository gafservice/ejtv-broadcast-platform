"""Render normalized audio evidence for the selected incoming path."""

from __future__ import annotations

from collections.abc import Sequence

from app.noc.current_state.dynamic_media_current_state import DynamicMediaCurrentState

from rich.panel import Panel
from rich.table import Table

from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)


class IncomingAudioCardsRenderer:
    """Present audio metadata without inferring acoustic health."""

    def render(
        self,
        states: Sequence[MediaObservationCurrentState],
        *,
        selected_path_name: str | None,
        dynamic_states: Sequence[DynamicMediaCurrentState] = (),
    ) -> Panel:
        if selected_path_name is None:
            return Panel(
                "No incoming signal selected.",
                title="AUDIO DETAIL",
            )

        matching = tuple(
            state
            for state in states
            if state.path_name == selected_path_name
        )

        matching_dynamic = tuple(
            dynamic_state
            for dynamic_state in dynamic_states
            if (
                dynamic_state.path_name == selected_path_name
                and (
                    not matching
                    or (
                        dynamic_state.profile_id == matching[0].profile_id
                        and dynamic_state.service_id == matching[0].service_id
                    )
                )
            )
        )

        if len(matching) > 1:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Audio evidence: AMBIGUOUS PROFILE",
                title="AUDIO DETAIL",
            )

        if len(matching_dynamic) > 1:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Audio inventory: AMBIGUOUS PROFILE",
                title="AUDIO DETAIL",
            )

        state = matching[0] if matching else None
        dynamic_state = (
            matching_dynamic[0]
            if matching_dynamic
            else None
        )

        if (
            state is not None
            and dynamic_state is not None
            and (
                state.profile_id != dynamic_state.profile_id
                or state.service_id != dynamic_state.service_id
            )
        ):
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Audio evidence: IDENTITY MISMATCH",
                title="AUDIO DETAIL",
            )

        audio = (
            state.observation.audio
            if state is not None
            else None
        )

        if audio is None and dynamic_state is None:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Metrics: N/A",
                title="AUDIO DETAIL",
            )

        table = Table(
            show_header=False,
            box=None,
            expand=True,
        )

        table.add_column("Field", style="bold")
        table.add_column("Value")

        def display(value):
            return str(value) if value is not None else "N/A"

        identity = (
            state
            if state is not None
            else dynamic_state
        )

        table.add_row("Signal", identity.path_name)
        table.add_row("Profile", identity.profile_id)
        table.add_row("Service", identity.service_id)

        if audio is not None:
            table.add_row(
                "Evidence",
                audio.availability.value.upper(),
            )

            table.add_row("Codec", display(audio.codec))
            table.add_row("Codec profile", display(audio.profile))
            table.add_row("Sample rate (Hz)", display(audio.sample_rate))
            table.add_row("Channels", display(audio.channels))
            table.add_row("Channel layout", display(audio.channel_layout))
            table.add_row("Observed at", state.observed_at.isoformat())
        else:
            table.add_row("Legacy audio evidence", "N/A")

        # Optional inventory: independent from the legacy audio observation.
        # An absent inventory must never be presented as zero tracks.
        table.add_row("Audio track inventory", "")

        if dynamic_state is None:
            table.add_row("Inventory", "N/A")
        else:
            inventory = dynamic_state.inventory

            audio_tracks = sorted(
                (
                    track
                    for track in inventory.tracks
                    if track.component_type.lower() == "audio"
                ),
                key=lambda track: track.stream_index,
            )

            table.add_row(
                "Inventory completeness",
                (
                    "COMPLETE"
                    if inventory.observation_complete
                    else "INCOMPLETE"
                ),
            )

            table.add_row(
                "Inventory observed at",
                dynamic_state.observed_at.isoformat(),
            )

            if not audio_tracks:
                table.add_row(
                    "Audio tracks",
                    (
                        "0"
                        if inventory.observation_complete
                        else "UNKNOWN"
                    ),
                )
            else:
                table.add_row(
                    "Audio tracks",
                    str(len(audio_tracks)),
                )

                for track in audio_tracks:
                    codec = (
                        track.codec
                        if track.codec is not None
                        else "N/A"
                    )

                    table.add_row(
                        f"Track {track.stream_index}",
                        (
                            f"Codec: {codec} | "
                            f"Evidence: "
                            f"{track.availability.value.upper()}"
                        ),
                    )

        return Panel(
            table,
            title="AUDIO DETAIL",
        )
