"""Synthetic integration of dual media observation into runtime."""

from datetime import datetime, timezone
from unittest.mock import Mock

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)
from app.noc.runtime.media_observation_runtime import (
    MediaObservationRuntime,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


def test_dual_runtime_preserves_multiservice_inventories():
    observed_at = datetime.now(timezone.utc)

    from app.noc.infrastructure.node_media_profile_loader import (
        NodeMediaProfileLoader,
    )

    profiles = NodeMediaProfileLoader().load(
        "../config/nodes/ejtv-01.yaml"
    )

    profiles = tuple(
        profile
        for profile in profiles
        if profile.service_id in {
            "impact",
            "ejtv",
            "enlace",
        }
    )

    assert len(profiles) == 3

    calls = []

    def probe(source):
        calls.append(source)

        codec = (
            "hevc"
            if source.endswith("/enlace")
            else "h264"
        )

        return {
            "streams": [
                {
                    "index": 0,
                    "codec_type": "video",
                    "codec_name": codec,
                    "profile": "Main",
                    "level": 40,
                    "width": 1920,
                    "height": 1080,
                    "r_frame_rate": "30/1",
                },
                {
                    "index": 1,
                    "codec_type": "audio",
                    "codec_name": "aac",
                    "profile": "LC",
                    "sample_rate": "48000",
                    "channels": 2,
                    "channel_layout": "stereo",
                },
            ]
        }

    dual_observer = FFprobeDualObservation(
        probe=probe,
    )

    resolver = Mock()
    resolver.resolve.side_effect = (
        lambda *, path_name:
        f"synthetic:///{path_name}"
    )

    stabilizer = Mock()
    stabilizer.stabilize.side_effect = (
        lambda *, health, observed_at: health
    )

    cycle = Mock()

    runtime = MediaObservationRuntime(
        profiles=profiles,
        source_resolver=resolver,
        observer=Mock(),
        dual_observer=dual_observer,
        stabilizer=stabilizer,
        operational_cycle_runtime=cycle,
    )

    node_id = NodeId(
        id="synthetic-node",
        name="synthetic-node",
        display_name="Synthetic Node",
        created_at=observed_at,
    )

    instance_id = NodeInstanceId(
        "synthetic-runtime"
    )

    result = runtime.run_once(
        node_id=node_id,
        instance_id=instance_id,
        observed_at=observed_at,
    )

    assert len(result.profiles) == 3
    assert len(calls) == 3

    inventories = {
        item.profile.service_id: item.dynamic_inventory
        for item in result.profiles
    }

    assert set(inventories) == {
        "impact",
        "ejtv",
        "enlace",
    }

    for service_id, inventory in inventories.items():
        assert inventory is not None
        assert inventory.service_id == service_id
        assert inventory.path_name == service_id
        assert len(inventory.tracks) == 2

    assert inventories["impact"].tracks[0].codec == "h264"
    assert inventories["ejtv"].tracks[0].codec == "h264"
    assert inventories["enlace"].tracks[0].codec == "hevc"

    cycle.process_cycle.assert_called_once()

    print()
    print("SERVICES=3")
    print("PROBE_CALLS=3")
    print("ONE_PROBE_PER_SERVICE=GREEN")
    print("INVENTORY_ISOLATION=GREEN")
    print("CODEC_DISCOVERY=GREEN")
    print("DUAL_RUNTIME_INTEGRATION=GREEN")
