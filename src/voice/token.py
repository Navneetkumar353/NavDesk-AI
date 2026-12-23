"""Generate temporary LiveKit access tokens for NavDesk AI."""

import json
from datetime import timedelta
from uuid import uuid4

from livekit import api

from src.config import (
    AGENT_NAME,
    EMPLOYEE_IDS,
    LIVEKIT_API_KEY,
    LIVEKIT_API_SECRET,
    LIVEKIT_URL,
    VOICE_TOKEN_TTL_SECONDS,
)


def create_voice_token(employee_id: str) -> dict[str, str]:
    """Create a restricted room token for a demo employee."""

    if employee_id not in EMPLOYEE_IDS:
        raise ValueError("Unknown employee ID.")

    if not all([
        LIVEKIT_URL,
        LIVEKIT_API_KEY,
        LIVEKIT_API_SECRET,
    ]):
        raise ValueError(
            "LiveKit credentials are not configured."
        )

    # Generate a unique room and participant for each conversation.
    room_name = f"navdesk-{uuid4().hex}"

    participant_identity = f"employee-{uuid4().hex}"

    # Restrict browser permissions to microphone communication.
    permissions = api.VideoGrants(
        room_join=True,
        room=room_name,
        can_publish=True,
        can_publish_sources=["microphone"],
        can_subscribe=True,
        can_publish_data=False,
        can_update_own_metadata=False,
    )

    # Provide employee context to the named voice worker.
    room_config = api.RoomConfiguration(
        agents=[
            api.RoomAgentDispatch(
                agent_name=AGENT_NAME,
                metadata=json.dumps({
                    "employee_id": employee_id,
                    "participant_identity": participant_identity,
                }),
            )
        ]
    )

    # Sign the token using server-side credentials.
    token = (
        api.AccessToken(
            LIVEKIT_API_KEY,
            LIVEKIT_API_SECRET,
        )
        .with_identity(participant_identity)
        .with_ttl(
            timedelta(seconds=VOICE_TOKEN_TTL_SECONDS)
        )
        .with_grants(permissions)
        .with_room_config(room_config)
        .to_jwt()
    )

    return {
        "url": LIVEKIT_URL,
        "token": token,
        "room_name": room_name,
        "participant_identity": participant_identity,
    }