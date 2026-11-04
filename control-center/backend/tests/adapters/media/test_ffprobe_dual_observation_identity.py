"""Identity contract for completed FFprobe dual observations.

All probes are synthetic and operate exclusively in memory.
"""

from datetime import datetime, timezone

from app.adapters.media.ffprobe_dual_observation import (
    FFprobeDualObservation,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId


def identities():
    now = datetime(
        2026, 11, 4, 14, 0,
        tzinfo=timezone.utc,
    )

    return (
        NodeId(
            id="ejtv-01",
            name="ejtv-01",
            display_name="EJTV 01",
            created_at=now,
        ),
        NodeInstanceId("ejtv-01-runtime"),
        now,
    )


def make_observer(calls):
    def probe(source):
        calls.append(source)

        return {
            "streams": [
                {
                    "index": 0,
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1920,
                    "height": 1080,
                },
                {
                    "index": 1,
                    "codec_type": "audio",
                    "codec_name": "aac",
                },
            ],
        }

    return FFprobeDualObservation(probe=probe)


def capture(observer, service_id="ejtv"):
    node_id, instance_id, now = identities()

    return observer.observe(
        node_id=node_id,
        instance_id=instance_id,
        service_id=service_id,
        source=f"synthetic://{service_id}",
        observed_at=now,
        path_name=service_id,
    )


def test_completed_capture_has_nonempty_identity():
    calls = []
    result = capture(make_observer(calls))

    assert isinstance(result.observation_id, str)
    assert result.observation_id.strip()
    assert len(calls) == 1


def test_repeated_captures_have_distinct_identities():
    calls = []
    observer = make_observer(calls)

    first = capture(observer)
    second = capture(observer)

    assert first.observation_id != second.observation_id
    assert len(calls) == 2


def test_identity_is_not_derived_from_service_or_timestamp():
    calls = []
    observer = make_observer(calls)

    results = [
        capture(observer, service_id="enlace")
        for _ in range(3)
    ]

    identities = {
        result.observation_id
        for result in results
    }

    assert len(identities) == 3
    assert len(calls) == 3


def test_identity_preserves_both_existing_views():
    calls = []
    result = capture(make_observer(calls))

    assert result.observation_id
    assert result.observation.service_id == "ejtv"
    assert result.inventory.service_id == "ejtv"

    assert [
        track.stream_index
        for track in result.inventory.tracks
    ] == [0, 1]

    assert len(calls) == 1
