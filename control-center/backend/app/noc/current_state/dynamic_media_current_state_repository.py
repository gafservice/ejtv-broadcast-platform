"""Repository contract for dynamic media current state.

This contract does not perform observation, evaluation,
persistence, or production runtime composition.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.noc.current_state.dynamic_media_current_state import (
    DynamicMediaCurrentState,
)


class DynamicMediaCurrentStateRepository(ABC):
    """Store and retrieve dynamic media state by identity."""

    @abstractmethod
    def save(
        self,
        *,
        state: DynamicMediaCurrentState,
    ) -> None:
        """Persist one validated dynamic media state."""

    @abstractmethod
    def latest(
        self,
        *,
        profile_id: str,
        service_id: str,
        path_name: str,
    ) -> DynamicMediaCurrentState | None:
        """Return the latest state for one identity."""
