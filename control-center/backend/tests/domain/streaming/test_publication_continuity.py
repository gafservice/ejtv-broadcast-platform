"""RED contract: conservative publication continuity.

This contract must not alter the existing transport bitrate
continuity behavior.

SAME means sufficient identity evidence exists.
UNKNOWN must never be interpreted as confirmed continuity.
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.streaming.models import (
    MediaPath,
    MediaPathStatus,
    MediaSource,
)

from app.domain.streaming.publication_continuity import (
    PublicationContinuity,
    PublicationContinuityEvaluator,
)


T0 = datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)


def path(
    *,
    name="enlace",
    source_type="srtConn",
    source_id="publisher-A",
    ready_time=T0,
    ready=True,
    has_source=True,
):
    return MediaPath(
        name=name,
        configuration_name=name,
        status=(
            MediaPathStatus.ACTIVE
            if ready
            else MediaPathStatus.NO_SOURCE
        ),
        ready=ready,
        available=ready,
        online=ready,
        ready_time=ready_time,
        source=(
            MediaSource(
                source_type=source_type,
                source_id=source_id,
            )
            if has_source
            else None
        ),
    )


def evaluate(previous, current):
    return PublicationContinuityEvaluator().evaluate(
        previous=previous,
        current=current,
    )


def test_same_source_and_ready_time():
    assert evaluate(path(), path()) is PublicationContinuity.SAME


def test_changed_source_id():
    assert evaluate(
        path(source_id="publisher-A"),
        path(source_id="publisher-B"),
    ) is PublicationContinuity.CHANGED


def test_changed_ready_time():
    assert evaluate(
        path(ready_time=T0),
        path(ready_time=T0 + timedelta(seconds=1)),
    ) is PublicationContinuity.CHANGED


def test_changed_source_type():
    assert evaluate(
        path(source_type="srtConn"),
        path(source_type="rtmpConn"),
    ) is PublicationContinuity.CHANGED


def test_missing_source_id_is_unknown():
    assert evaluate(
        path(source_id=None),
        path(source_id=None),
    ) is PublicationContinuity.UNKNOWN


def test_udp_source_without_id_is_unknown():
    assert evaluate(
        path(source_type="udpSource", source_id=None),
        path(source_type="udpSource", source_id=None),
    ) is PublicationContinuity.UNKNOWN


def test_missing_ready_time_is_unknown():
    assert evaluate(
        path(ready_time=None),
        path(ready_time=None),
    ) is PublicationContinuity.UNKNOWN


def test_ready_time_missing_on_one_side_is_unknown():
    assert evaluate(
        path(ready_time=T0),
        path(ready_time=None),
    ) is PublicationContinuity.UNKNOWN


def test_source_disappeared_is_changed():
    assert evaluate(
        path(),
        path(ready=False, has_source=False),
    ) is PublicationContinuity.CHANGED


def test_path_changed_is_not_same_publication():
    assert evaluate(
        path(name="enlace"),
        path(name="ejtv"),
    ) is PublicationContinuity.CHANGED


def test_missing_previous_is_unknown():
    assert evaluate(
        None,
        path(),
    ) is PublicationContinuity.UNKNOWN


def test_missing_current_is_unknown():
    assert evaluate(
        path(),
        None,
    ) is PublicationContinuity.UNKNOWN


def test_invalid_previous_type_is_rejected():
    with pytest.raises(TypeError):
        evaluate("enlace", path())


def test_invalid_current_type_is_rejected():
    with pytest.raises(TypeError):
        evaluate(path(), "enlace")


def test_same_identity_but_not_ready_is_not_confirmed():
    assert evaluate(
        path(ready=False),
        path(ready=False),
    ) is PublicationContinuity.UNKNOWN


def test_changed_ready_time_with_missing_source_id():
    assert evaluate(
        path(source_type="udpSource", source_id=None, ready_time=T0),
        path(
            source_type="udpSource",
            source_id=None,
            ready_time=T0 + timedelta(seconds=1),
        ),
    ) is PublicationContinuity.CHANGED
