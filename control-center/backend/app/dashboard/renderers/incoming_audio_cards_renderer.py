"""Render normalized audio evidence for the selected incoming path."""

from __future__ import annotations

from collections.abc import Sequence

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

        if not matching:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Metrics: N/A",
                title="AUDIO DETAIL",
            )

        if len(matching) != 1:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Audio evidence: AMBIGUOUS PROFILE",
                title="AUDIO DETAIL",
            )

        state = matching[0]
        audio = state.observation.audio

        if audio is None:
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

        table.add_row("Signal", state.path_name)
        table.add_row("Profile", state.profile_id)
        table.add_row("Service", state.service_id)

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

        return Panel(
            table,
            title="AUDIO DETAIL",
        )
