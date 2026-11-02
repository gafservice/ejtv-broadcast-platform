"""Regression test for per-profile media observation failure isolation."""

from datetime import datetime, timezone
from unittest.mock import Mock

from app.domain.streaming.expected_media_profile import (
    ExpectedMediaProfile,
)
from app.domain.streaming.media_observation import (
    InputMediaObservation,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntime,
)
from app.noc.services.media_observation_source_resolver import (
    MediaObservationSourceResolver,
)
from app.services.media_health_stabilizer import (
    MediaHealthStabilizer,
)


def test_one_failed_profile_does_not_discard_other_observations():
    observed_at = datetime(
        2026, 10, 30, 16, 30, tzinfo=timezone.utc
    )

    node_id = NodeId(
        id="node-a",
        name="node-a",
        display_name="Node A",
        created_at=observed_at,
    )

    instance_id = NodeInstanceId("instance-a")

    profiles = tuple(
        ExpectedMediaProfile(
            profile_id=f"{service}-main",
            service_id=service,
            path_name=service,
            video=None,
            audio=None,
            container=None,
        )
        for service in ("impact", "ejtv", "enlace")
    )

    observed_services = []

    class StubObserver:
        def observe(
            self,
            *,
            node_id,
            instance_id,
            service_id,
            source,
            observed_at,
            path_name=None,
        ):
            observed_services.append(service_id)

            if service_id == "ejtv":
                raise TimeoutError(
                    "simulated ffprobe timeout"
                )

            return InputMediaObservation(
                node_id=node_id,
                instance_id=instance_id,
                service_id=service_id,
                path_name=path_name,
                observed_at=observed_at,
                container=None,
                video=None,
                audio=None,
            )

    operational_cycle_runtime = Mock()

    runtime = MediaObservationRuntime(
        profiles=profiles,
        source_resolver=MediaObservationSourceResolver(
            rtsp_base_url="rtsp://example.invalid:8554",
        ),
        observer=StubObserver(),
        stabilizer=MediaHealthStabilizer(
            degradation_seconds=10.0,
            recovery_seconds=5.0,
        ),
        operational_cycle_runtime=operational_cycle_runtime,
    )

    result = runtime.run_once(
        node_id=node_id,
        instance_id=instance_id,
        observed_at=observed_at,
    )

    assert observed_services == [
        "impact",
        "ejtv",
        "enlace",
    ]

    assert [
        item.profile.service_id
        for item in result.profiles
    ] == [
        "impact",
        "enlace",
    ]

    operational_cycle_runtime.process_cycle.assert_called_once_with(
        node_id=node_id,
        instance_id=instance_id,
        observation_result=result,
    )
