"""Operational coordination for one complete Media Health cycle.

MediaOperationalCycleRuntime consumes the already observed, evaluated and
stabilized result of one MediaObservationRuntime cycle.

It forwards each stabilized MediaHealth value, in profile order, to the
MediaOperationalRuntime.

The coordinator does not observe media, evaluate expectations, stabilize
health, detect transitions, persist events, own alarms, or implement retry
policy.

Media Observation repository save failures are logged and isolated so that
Media Health processing can continue. Other processing failures remain
fail-fast: exceptions propagate and later profiles are not processed.
"""

from __future__ import annotations

import logging

from app.noc.current_state.dynamic_media_current_state_repository import (
    DynamicMediaCurrentStateRepository,
)
from app.noc.current_state.media_health_current_state import (
    MediaHealthCurrentState,
    MediaHealthCurrentStateRepository,
)
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
    MediaObservationCurrentStateRepository,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.runtime.dynamic_media_state_builder import (
    DynamicMediaStateBuilder,
)
from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntimeResult,
)
from app.noc.runtime.media_operational_runtime import (
    MediaOperationalRuntime,
)


logger = logging.getLogger(__name__)


class MediaOperationalCycleRuntime:
    """Coordinate operational processing for one Media observation cycle."""

    def __init__(
        self,
        *,
        operational_runtime: MediaOperationalRuntime,
        current_state_repository: MediaHealthCurrentStateRepository,
        media_observation_repository: MediaObservationCurrentStateRepository | None = None,
        dynamic_media_repository: DynamicMediaCurrentStateRepository | None = None,
    ) -> None:
        if not isinstance(
            operational_runtime,
            MediaOperationalRuntime,
        ):
            raise TypeError(
                "operational_runtime must be a "
                "MediaOperationalRuntime"
            )

        if not isinstance(
            current_state_repository,
            MediaHealthCurrentStateRepository,
        ):
            raise TypeError(
                "current_state_repository must implement "
                "MediaHealthCurrentStateRepository"
            )

        self._operational_runtime = operational_runtime
        self._current_state_repository = current_state_repository
        self._media_observation_repository = media_observation_repository
        if (
            dynamic_media_repository is not None
            and not isinstance(
                dynamic_media_repository,
                DynamicMediaCurrentStateRepository,
            )
        ):
            raise TypeError(
                "dynamic_media_repository must implement "
                "DynamicMediaCurrentStateRepository"
            )

        self._dynamic_media_repository = dynamic_media_repository
        self._dynamic_media_state_builder = DynamicMediaStateBuilder()

    @property
    def operational_runtime(
        self,
    ) -> MediaOperationalRuntime:
        return self._operational_runtime

    def process_cycle(
        self,
        *,
        node_id: NodeId,
        instance_id: NodeInstanceId,
        observation_result: MediaObservationRuntimeResult,
    ) -> None:
        """Process stabilized Media Health values in profile order."""

        if not isinstance(node_id, NodeId):
            raise TypeError(
                "node_id must be a NodeId"
            )

        if not isinstance(
            instance_id,
            NodeInstanceId,
        ):
            raise TypeError(
                "instance_id must be a NodeInstanceId"
            )

        if not isinstance(
            observation_result,
            MediaObservationRuntimeResult,
        ):
            raise TypeError(
                "observation_result must be a "
                "MediaObservationRuntimeResult"
            )

        for profile_result in observation_result.profiles:
            health = profile_result.stabilized_health

            if (
                self._dynamic_media_repository is not None
                and profile_result.dynamic_inventory is not None
            ):
                try:
                    dynamic_state = (
                        self._dynamic_media_state_builder.build(
                            profile_id=health.profile_id,
                            service_id=health.service_id,
                            path_name=health.path_name,
                            observed_at=observation_result.observed_at,
                            inventory=profile_result.dynamic_inventory,
                            observation_id=profile_result.dynamic_observation_id,
                        )
                    )

                    self._dynamic_media_repository.save(
                        state=dynamic_state
                    )
                except Exception:
                    logger.exception(
                        "Dynamic Media persistence failed "
                        "for profile=%s service=%s path=%s",
                        health.profile_id,
                        health.service_id,
                        health.path_name,
                    )

            if self._media_observation_repository is not None:
                state = MediaObservationCurrentState(
                    profile_id=health.profile_id,
                    service_id=health.service_id,
                    path_name=health.path_name,
                    observed_at=observation_result.observed_at,
                    observation=profile_result.observation,
                )
                try:
                    self._media_observation_repository.save(
                        state=state
                    )
                except Exception:
                    logger.exception(
                        "Media Observation persistence failed "
                        "for profile=%s service=%s path=%s",
                        health.profile_id,
                        health.service_id,
                        health.path_name,
                    )

            self._current_state_repository.save(
                state=MediaHealthCurrentState(
                    profile_id=health.profile_id,
                    service_id=health.service_id,
                    path_name=health.path_name,
                    observed_at=observation_result.observed_at,
                    health=health,
                )
            )

            self._operational_runtime.process_health(
                node_id=node_id,
                instance_id=instance_id,
                health=health,
                observed_at=observation_result.observed_at,
            )
