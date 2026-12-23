"""LiveKit worker for the NavDesk AI voice assistant."""

import json
import logging
import re

from livekit.agents import AgentServer, JobContext, cli

from src.config import (
    AGENT_NAME,
    EMPLOYEE_IDS,
    LIVEKIT_API_KEY,
    LIVEKIT_API_SECRET,
    LIVEKIT_URL,
)

from src.voice.agent import (
    NavDeskAgent,
    create_voice_session,
)


logger = logging.getLogger(__name__)


server = AgentServer(
    ws_url=LIVEKIT_URL,
    api_key=LIVEKIT_API_KEY,
    api_secret=LIVEKIT_API_SECRET,
    num_idle_processes=1,
)


def get_employee_id(metadata: str) -> str:
    """Extract and validate the employee ID from job metadata."""

    if not metadata:
        raise ValueError("Missing voice session metadata.")

    try:
        data = json.loads(metadata)

    except json.JSONDecodeError as error:
        raise ValueError(
            "Invalid voice session metadata."
        ) from error

    if not isinstance(data, dict):
        raise ValueError("Invalid voice session metadata.")

    employee_id = data.get("employee_id")

    if not isinstance(employee_id, str):
        raise ValueError("Missing employee ID.")

    if not re.fullmatch(r"E[0-9]{3}", employee_id):
        raise ValueError("Invalid employee ID format.")

    if employee_id not in EMPLOYEE_IDS:
        raise ValueError("Unknown employee ID.")

    return employee_id


@server.rtc_session(agent_name=AGENT_NAME)
async def entrypoint(ctx: JobContext) -> None:
    """Start a voice session for an explicitly dispatched job."""

    try:
        employee_id = get_employee_id(ctx.job.metadata)

        metadata = json.loads(ctx.job.metadata)

        participant_identity = metadata.get(
            "participant_identity"
        )

        if (
            not isinstance(participant_identity, str)
            or not participant_identity.strip()
        ):
            raise ValueError(
                "Missing voice participant identity."
            )

    except ValueError:
        logger.warning(
            "Rejected voice session with invalid employee metadata."
        )

        ctx.shutdown(
            reason="Invalid employee context."
        )

        return

    logger.info("Starting NavDesk AI voice session.")

    session = create_voice_session()

    agent = NavDeskAgent(
        employee_id=employee_id,
        room=ctx.room,
        participant_identity=participant_identity,
    )

    await session.start(
        room=ctx.room,
        agent=agent,
        record=False,
    )

    logger.info("NavDesk AI voice session started.")


if __name__ == "__main__":

    if not all([
        LIVEKIT_URL,
        LIVEKIT_API_KEY,
        LIVEKIT_API_SECRET,
    ]):
        raise SystemExit(
            "LiveKit credentials are missing. "
            "Check your environment configuration."
        )

    cli.run_app(server)