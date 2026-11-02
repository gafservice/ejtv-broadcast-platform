"""HTTP contract tests for persisted media observations."""

from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.router import api_router
from app.api.dependencies import (
    get_authorization_service,
    get_media_observation_current_state_repository,
    get_token_provider,
)
from app.core.config import Settings, get_settings
from app.noc.current_state.media_observation_current_state import (
    MediaObservationCurrentState,
)
from app.noc.domain.node_id import NodeId
from app.noc.domain.node_instance import NodeInstanceId
from app.domain.streaming.media_observation import InputMediaObservation


NOW = datetime(2026, 10, 30, 12, 0, tzinfo=timezone.utc)
URL = "/api/v1/noc/media/observations/impact-main"


def make_state(observed_at):
    node = NodeId(
        id="ejtv-01",
        name="ejtv-01",
        display_name="EJTV 01",
        created_at=NOW,
    )

    observation = InputMediaObservation(
        node_id=node,
        instance_id=NodeInstanceId("instance-01"),
        service_id="impact",
        path_name="impact",
        observed_at=observed_at,
    )

    return MediaObservationCurrentState(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
        observed_at=observed_at,
        observation=observation,
    )


@pytest.fixture
def api():
    application = FastAPI()

    @application.middleware("http")
    async def request_context(request, call_next):
        request.state.request_id = "media-observation-test"
        return await call_next(request)

    application.include_router(api_router)

    repository = Mock()
    authorization = Mock()
    token_provider = Mock()

    application.dependency_overrides[
        get_media_observation_current_state_repository
    ] = lambda: repository

    application.dependency_overrides[
        get_authorization_service
    ] = lambda: authorization

    application.dependency_overrides[
        get_token_provider
    ] = lambda: token_provider

    application.dependency_overrides[
        get_settings
    ] = lambda: Settings(
        media_observation_freshness_max_age_seconds=16.0
    )

    with TestClient(application) as client:
        yield client, repository, authorization, token_provider

    application.dependency_overrides.clear()


def get_observation(client, *, authenticated=True):
    headers = (
        {"Authorization": "Bearer synthetic-test-token"}
        if authenticated
        else {}
    )

    return client.get(
        URL,
        params={
            "service_id": "impact",
            "path_name": "impact",
        },
        headers=headers,
    )


def test_missing_token_returns_401(api):
    client, repository, _, _ = api

    response = get_observation(
        client,
        authenticated=False,
    )

    assert response.status_code == 401
    repository.latest.assert_not_called()


def test_missing_permission_returns_403(api):
    client, repository, authorization, _ = api

    authorization.authorize.side_effect = HTTPException(
        status_code=403,
        detail="Permission denied",
    )

    response = get_observation(client)

    assert response.status_code == 403
    repository.latest.assert_not_called()


def test_missing_observation_returns_404(api):
    client, repository, _, _ = api

    repository.latest.return_value = None

    response = get_observation(client)

    assert response.status_code == 404

    repository.latest.assert_called_once_with(
        profile_id="impact-main",
        service_id="impact",
        path_name="impact",
    )


@pytest.mark.parametrize(
    ("age_seconds", "expected"),
    [
        (5, "fresh"),
        (16, "fresh"),
        (25, "stale"),
        (-2, "future"),
    ],
)
def test_observation_freshness(api, age_seconds, expected):
    client, repository, _, _ = api

    repository.latest.return_value = make_state(
        NOW - timedelta(seconds=age_seconds)
    )

    class FixedDatetime:
        @staticmethod
        def now(tz=None):
            return NOW

    with patch(
        "app.noc.api.media_observations.datetime",
        FixedDatetime,
    ):
        response = get_observation(client)

    assert response.status_code == 200, response.text

    payload = response.json()

    assert payload["success"] is True

    data = payload["data"]
    freshness = data["freshness"]

    assert data["profile_id"] == "impact-main"
    assert data["service_id"] == "impact"
    assert data["path_name"] == "impact"

    assert freshness["status"] == expected
    assert freshness["age_seconds"] == age_seconds
    assert freshness["max_age_seconds"] == 16.0

    assert payload["request_id"] == "media-observation-test"
