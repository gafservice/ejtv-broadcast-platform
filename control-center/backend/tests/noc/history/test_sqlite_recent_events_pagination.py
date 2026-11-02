from datetime import datetime, timedelta, timezone

from app.noc.domain.node_event import (
    EventRecord,
    EventSeverity,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.noc.history.event_history_record import (
    EventHistoryRecord,
)
from app.noc.history.sqlite_database import (
    SQLiteHistoryDatabase,
)
from app.noc.history.sqlite_event_repository import (
    SQLiteEventHistoryRepository,
)


T0 = datetime(
    2026, 9, 1, 12, 0, tzinfo=timezone.utc
)

NODE = NodeId(
    id="node-001",
    name="node-001",
    display_name="Node 001",
    created_at=T0,
)

INSTANCE = NodeInstanceId("instance-001")


def make_record(number: int) -> EventHistoryRecord:
    timestamp = T0 + timedelta(minutes=number)

    event = EventRecord(
        event_id=f"event-{number:03d}",
        event_type="SESSION_CONNECTED",
        severity=EventSeverity.INFO,
        timestamp=timestamp,
        source=INSTANCE,
        title="Session connected",
        description="SRT reader connected",
        correlation_id="corr-001",
        attributes={
            "path": "ejtv",
            "protocol": "SRT",
            "role": "READER",
        },
    )

    return EventHistoryRecord(
        event=event,
        node_id=NODE,
        instance_id=INSTANCE,
        recorded_at=timestamp,
    )


def test_recent_page_returns_only_visible_events_and_total(
    tmp_path,
) -> None:
    database = SQLiteHistoryDatabase(
        tmp_path / "history.sqlite3"
    )

    repository = SQLiteEventHistoryRepository(
        database
    )

    for number in range(20):
        repository.append(
            make_record(number)
        )

    result = repository.list_recent_page(
        T0,
        T0 + timedelta(hours=1),
        offset=5,
        page_size=5,
        node_id=NODE,
        instance_id=INSTANCE,
    )

    assert result.total_items == 20

    assert len(result.events) == 5

    assert [
        record.event.event_id
        for record in result.events
    ] == [
        "event-014",
        "event-013",
        "event-012",
        "event-011",
        "event-010",
    ]


def test_recent_page_empty_window(
    tmp_path,
) -> None:
    database = SQLiteHistoryDatabase(
        tmp_path / "history.sqlite3"
    )

    repository = SQLiteEventHistoryRepository(
        database
    )

    result = repository.list_recent_page(
        T0,
        T0 + timedelta(hours=1),
        offset=0,
        page_size=5,
        node_id=NODE,
        instance_id=INSTANCE,
    )

    assert result.total_items == 0
    assert result.events == ()


def test_recent_page_last_partial_page(
    tmp_path,
) -> None:
    database = SQLiteHistoryDatabase(
        tmp_path / "history.sqlite3"
    )

    repository = SQLiteEventHistoryRepository(
        database
    )

    for number in range(12):
        repository.append(
            make_record(number)
        )

    result = repository.list_recent_page(
        T0,
        T0 + timedelta(hours=1),
        offset=10,
        page_size=5,
        node_id=NODE,
        instance_id=INSTANCE,
    )

    assert result.total_items == 12

    assert [
        record.event.event_id
        for record in result.events
    ] == [
        "event-004",
        "event-003",
        "event-002",
        "event-001",
        "event-000",
    ]
