"""RED contract for batch JSONL evidence reconciliation."""

from datetime import datetime, timezone

from app.noc.history.jsonl_evidence_writer import (
    JsonlEvidenceWriter,
)
from tests.noc.history.test_jsonl_evidence_writer import (
    make_event_record,
)


def test_batch_append_preserves_idempotency(tmp_path):
    writer = JsonlEvidenceWriter(tmp_path)

    timestamp = datetime(
        2026,
        9,
        1,
        12,
        0,
        tzinfo=timezone.utc,
    )

    records = [
        make_event_record(
            event_id=f"batch-event-{index:03d}",
            timestamp=timestamp,
        )
        for index in range(20)
    ]

    writer.append_events_batch(records)
    writer.append_events_batch(records)

    path = (
        tmp_path
        / "2026"
        / "09"
        / "01"
        / "events.jsonl"
    )

    lines = path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 20


def test_batch_restores_missing_events(tmp_path):
    writer = JsonlEvidenceWriter(tmp_path)

    timestamp = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    first = make_event_record(
        event_id="batch-existing",
        timestamp=timestamp,
    )

    missing = make_event_record(
        event_id="batch-missing",
        timestamp=timestamp,
    )

    writer.append_event(first)

    writer.append_events_batch([first, missing])

    path = (
        tmp_path / "2026" / "09" / "01" / "events.jsonl"
    )

    import json

    payloads = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert {
        payload["event_id"]
        for payload in payloads
    } == {"batch-existing", "batch-missing"}


def test_batch_rejects_conflicting_identity(tmp_path):
    import pytest

    from app.noc.history.jsonl_evidence_writer import (
        EvidenceConflictError,
    )

    writer = JsonlEvidenceWriter(tmp_path)

    timestamp = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    original = make_event_record(
        event_id="batch-conflict",
        timestamp=timestamp,
    )

    conflicting = make_event_record(
        event_id="batch-conflict",
        timestamp=timestamp,
    )

    from dataclasses import replace

    conflicting = replace(
        conflicting,
        event=replace(
            conflicting.event,
            title="Different title",
        ),
    )

    writer.append_event(original)

    with pytest.raises(EvidenceConflictError):
        writer.append_events_batch([conflicting])


def test_batch_rejects_sealed_day(tmp_path):
    import pytest

    from app.noc.history.evidence_day_sealer import (
        EvidenceDaySealer,
    )

    from app.noc.history.jsonl_evidence_writer import (
        EvidenceDaySealedError,
    )

    writer = JsonlEvidenceWriter(tmp_path)

    timestamp = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    record = make_event_record(
        event_id="batch-before-seal",
        timestamp=timestamp,
    )

    writer.append_event(record)

    EvidenceDaySealer(tmp_path).seal_day(
        timestamp.date()
    )

    with pytest.raises(EvidenceDaySealedError):
        writer.append_events_batch([record])


def test_batch_supports_multiple_days(tmp_path):
    from datetime import timedelta

    writer = JsonlEvidenceWriter(tmp_path)

    first_day = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    second_day = first_day + timedelta(days=1)

    records = [
        make_event_record(
            event_id="batch-day-one",
            timestamp=first_day,
        ),
        make_event_record(
            event_id="batch-day-two",
            timestamp=second_day,
        ),
    ]

    writer.append_events_batch(records)

    for day, expected_id in (
        ("01", "batch-day-one"),
        ("02", "batch-day-two"),
    ):
        path = (
            tmp_path
            / "2026"
            / "09"
            / day
            / "events.jsonl"
        )

        import json

        payload = json.loads(
            path.read_text(
                encoding="utf-8"
            ).strip()
        )

        assert payload["event_id"] == expected_id


def _batch_worker(root_path, start_event):
    start_event.wait(timeout=10)

    writer = JsonlEvidenceWriter(root_path)

    timestamp = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    records = [
        make_event_record(
            event_id=f"concurrent-{index:03d}",
            timestamp=timestamp,
        )
        for index in range(30)
    ]

    writer.append_events_batch(records)


def _single_worker(root_path, start_event):
    start_event.wait(timeout=10)

    writer = JsonlEvidenceWriter(root_path)

    timestamp = datetime(
        2026, 9, 1, 12, 0, tzinfo=timezone.utc
    )

    for index in range(15, 45):
        writer.append_event(
            make_event_record(
                event_id=f"concurrent-{index:03d}",
                timestamp=timestamp,
            )
        )


def test_batch_and_single_writer_multiprocess(tmp_path):
    import json
    import multiprocessing

    context = multiprocessing.get_context("spawn")

    start_event = context.Event()

    processes = [
        context.Process(
            target=_batch_worker,
            args=(str(tmp_path), start_event),
        ),
        context.Process(
            target=_single_worker,
            args=(str(tmp_path), start_event),
        ),
    ]

    for process in processes:
        process.start()

    start_event.set()

    for process in processes:
        process.join(timeout=15)

        if process.is_alive():
            process.terminate()
            process.join(timeout=5)

            raise AssertionError(
                "Concurrent evidence writer timed out"
            )

        assert process.exitcode == 0

    path = (
        tmp_path
        / "2026"
        / "09"
        / "01"
        / "events.jsonl"
    )

    payloads = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    identities = [
        payload["event_id"]
        for payload in payloads
    ]

    expected = {
        f"concurrent-{index:03d}"
        for index in range(45)
    }

    assert len(identities) == 45
    assert set(identities) == expected


def test_alarm_batch_preserves_idempotency(tmp_path):
    import json

    from tests.noc.history.test_jsonl_evidence_writer import (
        make_transition,
    )

    writer = JsonlEvidenceWriter(tmp_path)

    timestamp = datetime(
        2026,
        9,
        1,
        12,
        0,
        tzinfo=timezone.utc,
    )

    transitions = [
        make_transition(
            transition_id=f"batch-alarm-{index:03d}",
            timestamp=timestamp,
        )
        for index in range(20)
    ]

    writer.append_alarm_transitions_batch(transitions)
    writer.append_alarm_transitions_batch(transitions)

    path = (
        tmp_path
        / "2026"
        / "09"
        / "01"
        / "alarm_transitions.jsonl"
    )

    payloads = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    identities = [
        payload["transition_id"]
        for payload in payloads
    ]

    assert len(identities) == 20
    assert len(set(identities)) == 20
