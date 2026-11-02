"""Read-only HTTP API for persisted audiovisual observations.

ENG-013C — ENC-017C

No physical observation, streaming connections or health evaluation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.dependencies import (
    get_media_observation_current_state_repository,
)
from app.core.config import Settings, get_settings
from app.core.responses import success_response
from app.noc.current_state.media_observation_freshness import (
    MediaObservationFreshnessPolicy,
)
from app.noc.current_state.media_observation_codec import (
    MediaObservationCodec,
)
from app.noc.current_state.sqlite_media_observation_current_state_repository import (
    SQLiteMediaObservationCurrentStateRepository,
)


router = APIRouter()


@router.get(
    "/media/observations/{profile_id}",
    status_code=status.HTTP_200_OK,
    summary="Consulta la última observación audiovisual",
)
def get_media_observation(
    profile_id: str,
    service_id: str,
    path_name: str,
    request: Request,
    repository: SQLiteMediaObservationCurrentStateRepository = Depends(
        get_media_observation_current_state_repository
    ),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Return the latest persisted observation for one media identity."""

    state = repository.latest(
        profile_id=profile_id,
        service_id=service_id,
        path_name=path_name,
    )

    if state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe una observación audiovisual para esta identidad.",
        )

    encoded = MediaObservationCodec.encode(state.observation)
    payload = json.loads(encoded)

    freshness = MediaObservationFreshnessPolicy(
        max_age_seconds=(
            settings.media_observation_freshness_max_age_seconds
        )
    ).evaluate(
        observed_at=state.observed_at,
        now=datetime.now(timezone.utc),
    )

    return success_response(
        data={
            "profile_id": state.profile_id,
            "service_id": state.service_id,
            "path_name": state.path_name,
            "observed_at": state.observed_at.isoformat(),
            "freshness": {
                "status": freshness.status,
                "age_seconds": freshness.age_seconds,
                "max_age_seconds": freshness.max_age_seconds,
            },
            "observation": payload["observation"],
        },
        message="Observación audiovisual obtenida correctamente.",
        request_id=request.state.request_id,
    )
