"""Automatic media observation runtime.

ENG-013C — Media Health

This runtime coordinates the already-defined media contracts:

ExpectedMediaProfile
    -> physical observation source
    -> InputMediaObservation
    -> MediaEvaluation
    -> instantaneous MediaHealth
    -> stabilized MediaHealth

It owns the Media Health scheduling loop, but intentionally does not own
persistence, events, alarms, dashboard rendering or runtime process ownership.
"""

from __future__ import annotations
from app.domain.streaming.media_operational_health_model import evaluate_operational_media_health

import asyncio
import logging

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)

from app.domain.streaming.media_track_inventory import (
    ObservedMediaInventory,
)

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

logger = logging.getLogger(__name__)

from app.domain.streaming.expected_media_profile import (
    ExpectedMediaProfile,
)
from app.domain.streaming.media_evaluation import (
    MediaEvaluation,
    MediaEvaluator,
)
from app.domain.streaming.media_health import (
    MediaHealth,
    MediaHealthEvaluator,
)
from app.domain.streaming.media_observation import (
    InputMediaObservation,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.services.media_observation_source_resolver import (
    MediaObservationSourceResolver,
)
from app.services.media_health_stabilizer import (
    MediaHealthStabilizer,
)


class MediaObserver(Protocol):
    """Boundary required by MediaObservationRuntime."""

    def observe(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        service_id: str,
        source: str,
        observed_at: datetime,
        path_name: str | None = None,
    ) -> InputMediaObservation:
        ...


@dataclass(frozen=True, slots=True)
class MediaObservationRuntimeProfileResult:
    """Result of one complete media-health chain for one profile."""

    profile: ExpectedMediaProfile
    source: str
    observation: InputMediaObservation
    evaluation: MediaEvaluation
    instantaneous_health: MediaHealth
    stabilized_health: MediaHealth
    dynamic_inventory: ObservedMediaInventory | None = None
    dynamic_observation_id: str | None = None


@dataclass(frozen=True, slots=True)
class MediaObservationRuntimeResult:
    """Result of one automatic media observation cycle."""

    observed_at: datetime
    profiles: tuple[
        MediaObservationRuntimeProfileResult,
        ...,
    ]



class MediaOperationalCycleProcessor(Protocol):
    """Operational consumer of one completed media cycle."""

    def process_cycle(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        observation_result: MediaObservationRuntimeResult,
    ) -> None:
        ...


class MediaObservationRuntime:
    """Coordinate one automatic media observation cycle."""

    def __init__(
        self,
        *,
        profiles: tuple[ExpectedMediaProfile, ...],
        source_resolver: MediaObservationSourceResolver,
        observer: MediaObserver,
        stabilizer: MediaHealthStabilizer,
        operational_cycle_runtime: MediaOperationalCycleProcessor,
        dual_observer: FFprobeDualObservation | None = None,
    ) -> None:
        self._profiles = profiles
        self._source_resolver = source_resolver
        self._observer = observer
        self._dual_observer = dual_observer
        self._stabilizer = stabilizer
        self._operational_cycle_runtime = operational_cycle_runtime

        self._media_evaluator = MediaEvaluator()
        self._health_evaluator = MediaHealthEvaluator()

    async def run_forever(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        interval_seconds: float,
    ) -> None:
        """Continuously execute physical Media Health cycles."""

        if interval_seconds <= 0:
            raise ValueError(
                "interval_seconds must be greater than zero"
            )

        while True:
            observed_at = datetime.now(timezone.utc)

            try:
                await asyncio.to_thread(
                    self.run_once,
                    node_id=node_id,
                    instance_id=instance_id,
                    observed_at=observed_at,
                )
            except Exception:
                logger.exception(
                    "Media observation cycle failed; "
                    "retrying in %.1f seconds",
                    interval_seconds,
                )

            await asyncio.sleep(interval_seconds)

    def run_once(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        observed_at: datetime,
    ) -> MediaObservationRuntimeResult:
        """Run one complete media-health cycle."""

        results: list[
            MediaObservationRuntimeProfileResult
        ] = []

        for profile in self._profiles:
            if profile.path_name is None:
                continue

            try:
                source = self._source_resolver.resolve(
                    path_name=profile.path_name,
                )

                dynamic_inventory = None
                dynamic_observation_id = None

                if self._dual_observer is not None:
                    dual_result = self._dual_observer.observe(
                        node_id=node_id,
                        instance_id=instance_id,
                        service_id=profile.service_id,
                        source=source,
                        observed_at=observed_at,
                        path_name=profile.path_name,
                    )
                    observation = dual_result.observation
                    dynamic_inventory = dual_result.inventory
                    dynamic_observation_id = dual_result.observation_id
                else:
                    observation = self._observer.observe(
                        node_id=node_id,
                        instance_id=instance_id,
                        service_id=profile.service_id,
                        source=source,
                        observed_at=observed_at,
                        path_name=profile.path_name,
                    )
            except Exception:
                logger.exception(
                    "Media observation failed for profile=%s "
                    "service=%s path=%s; continuing cycle",
                    profile.profile_id,
                    profile.service_id,
                    profile.path_name,
                )
                continue

            evaluation = self._media_evaluator.evaluate(
                profile=profile,
                observation=observation,
            )


            operational_health = (
                evaluate_operational_media_health(
                    profile_id=evaluation.profile_id,
                    service_id=evaluation.service_id,
                    path_name=evaluation.path_name,
                    container_presence=(
                        profile.container.presence
                        if profile.container is not None
                        else None
                    ),
                    container_availability=(
                        observation.container.availability
                        if observation.container is not None
                        else None
                    ),
                    video_presence=(
                        profile.video.presence
                        if profile.video is not None
                        else None
                    ),
                    video_availability=(
                        observation.video.availability
                        if observation.video is not None
                        else None
                    ),
                    audio_presence=(
                        profile.audio.presence
                        if profile.audio is not None
                        else None
                    ),
                    audio_availability=(
                        observation.audio.availability
                        if observation.audio is not None
                        else None
                    ),
                )
            )

            instantaneous_health = operational_health

            stabilized_health = self._stabilizer.stabilize(
                health=instantaneous_health,
                observed_at=observed_at,
            )

            results.append(
                MediaObservationRuntimeProfileResult(
                    profile=profile,
                    source=source,
                    observation=observation,
                    evaluation=evaluation,
                    instantaneous_health=instantaneous_health,
                    stabilized_health=stabilized_health,
                    dynamic_inventory=dynamic_inventory,
                    dynamic_observation_id=dynamic_observation_id,
                )
            )

        result = MediaObservationRuntimeResult(
            observed_at=observed_at,
            profiles=tuple(results),
        )

        self._operational_cycle_runtime.process_cycle(
            node_id=node_id,
            instance_id=instance_id,
            observation_result=result,
        )

        return result
