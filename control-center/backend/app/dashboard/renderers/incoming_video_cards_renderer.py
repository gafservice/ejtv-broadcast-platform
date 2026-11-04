"""Render normalized video evidence for the selected incoming path."""

from __future__ import annotations

from collections.abc import Sequence

from rich.panel import Panel
from rich.table import Table

from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)


class IncomingVideoCardsRenderer:
    """Present video evidence without inferring Media Health."""

    def render(
        self,
        states: Sequence[MediaObservationCurrentState],
        *,
        selected_path_name: str | None,
    ) -> Panel:
        if selected_path_name is None:
            return Panel(
                "No incoming signal selected.",
                title="VIDEO DETAIL",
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
                title="VIDEO DETAIL",
            )

        if len(matching) != 1:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Video evidence: AMBIGUOUS PROFILE",
                title="VIDEO DETAIL",
            )

        state = matching[0]
        video = state.observation.video

        if video is None:
            return Panel(
                f"Signal: {selected_path_name}\n"
                "Metrics: N/A",
                title="VIDEO DETAIL",
            )

        table = Table(
            show_header=False,
            box=None,
            expand=True,
        )

        table.add_column("Field", style="bold")
        table.add_column("Value")

        table.add_row("Signal", state.path_name)
        table.add_row("Profile", state.profile_id)
        table.add_row("Service", state.service_id)
        table.add_row(
            "Evidence",
            video.availability.value.upper(),
        )
        table.add_row(
            "Codec",
            str(video.codec) if video.codec is not None else "N/A",
        )
        table.add_row(
            "Codec profile",
            str(video.profile) if video.profile is not None else "N/A",
        )
        table.add_row(
            "Codec level",
            str(video.level) if video.level is not None else "N/A",
        )

        resolution = "N/A"
        if video.width is not None and video.height is not None:
            resolution = f"{video.width} x {video.height}"

        table.add_row("Resolution", resolution)

        frame_rate = "N/A"
        if (
            video.frame_rate is not None
            and video.frame_rate.denominator > 0
        ):
            fps = (
                video.frame_rate.numerator
                / video.frame_rate.denominator
            )
            frame_rate = f"{fps:.2f} fps"

        table.add_row("Frame rate", frame_rate)

        gop_average = "N/A"
        if (
            video.gop is not None
            and video.gop.average_interval is not None
        ):
            gop_average = f"{video.gop.average_interval:.2f}"

        table.add_row("GOP average", gop_average)

        table.add_row(
            "Observed at",
            state.observed_at.isoformat(),
        )

        return Panel(
            table,
            title="VIDEO DETAIL",
        )
