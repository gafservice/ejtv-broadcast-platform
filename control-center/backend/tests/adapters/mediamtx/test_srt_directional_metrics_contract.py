"""Directional SRT metrics contract.

Synthetic payloads only. No MediaMTX network connections.
"""

from datetime import UTC, datetime

import pytest

from app.adapters.mediamtx.session_adapter import (
    MediaMTXSessionAdapter,
)
from app.domain.sessions import SessionProtocol, SessionRole


@pytest.mark.parametrize(
    (
        "state",
        "expected_role",
        "expected_loss",
        "expected_retrans",
        "expected_loss_rate",
        "expected_retrans_rate",
    ),
    [
        (
            "publish",
            SessionRole.PUBLISHER,
            5,
            3,
            100 * 5 / 1005,
            100 * 3 / 1000,
        ),
        (
            "read",
            SessionRole.READER,
            100,
            20,
            100 * 100 / 2000,
            100 * 20 / 2000,
        ),
    ],
)
def test_srt_metrics_follow_connection_direction(
    state,
    expected_role,
    expected_loss,
    expected_retrans,
    expected_loss_rate,
    expected_retrans_rate,
):
    payload = {
        "id": "synthetic-srt-session",
        "remoteAddr": "192.0.2.10:9000",
        "created": datetime.now(UTC).isoformat(),
        "state": state,
        "path": "synthetic-service",
        "packetsReceived": 1000,
        "packetsSent": 2000,
        "packetsSendLoss": 100,
        "packetsReceivedLoss": 5,
        "packetsRetrans": 20,
        "packetsReceivedRetrans": 3,
        "msRTT": 12.5,
    }

    adapter = MediaMTXSessionAdapter.__new__(
        MediaMTXSessionAdapter
    )
    adapter._geoip = None

    session = adapter._parse_session(
        item=payload,
        protocol=SessionProtocol.SRT,
    )

    assert session.role is expected_role
    assert session.packets_lost == expected_loss
    assert session.packets_retransmitted == expected_retrans
    assert session.packet_loss_rate == pytest.approx(
        expected_loss_rate
    )
    assert session.retransmission_rate == pytest.approx(
        expected_retrans_rate
    )
