from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from app.noc.history.memory_repository import (
    InMemoryAlarmHistoryRepository,
)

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
from app.noc.services.history_query_service import (
    HistoryQueryService,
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


def make_record(number):
    timestamp = T0 + timedelta(minutes=number)

    event = EventRecord(
        event_id=f"event-{number:03d}",
        event_type="SESSION_CONNECTED",
        severity=EventSeverity.INFO,
        timestamp=timestamp,
        source=INSTANCE,
        title="Session connected",
        description="Pagination test",
        correlation_id="corr-001",
        attributes={"protocol": "SRT"},
    )

    return EventHistoryRecord(
        event=event,
        node_id=NODE,
        instance_id=INSTANCE,
        recorded_at=timestamp,
    )


def test_recent_events_page_returns_bounded_history():
    with TemporaryDirectory(
        prefix="ebp-res-015k-"
    ) as directory:

        repository = SQLiteEventHistoryRepository(
            SQLiteHistoryDatabase(
                Path(directory) / "history.sqlite3"
            )
        )

        for number in range(20):
            repository.append(
                make_record(number)
            )

        alarm_repository = InMemoryAlarmHistoryRepository()

        service = HistoryQueryService(
            event_repository=repository,
            alarm_repository=alarm_repository,
        )

        result = service.recent_events_page(
            now=T0 + timedelta(hours=1),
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
