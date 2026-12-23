"""LiveKit voice interface for the NavDesk AI helpdesk agent."""

from livekit import rtc
from livekit.agents import (
    Agent,
    AgentSession,
    TurnHandlingOptions,
    inference,
    llm,
)

from livekit.plugins import deepgram, silero

from src.agent.graph import run_agent

from src.config import (
    DEEPGRAM_API_KEY,
    DEEPGRAM_STT_MODEL,
    DEEPGRAM_TTS_MODEL,
)


class NavDeskAgent(Agent):
    """Connect completed voice transcripts to the LangGraph agent."""

    def __init__(
        self,
        employee_id: str,
        room: rtc.Room,
        participant_identity: str,
    ) -> None:
        """Initialize the voice agent for the selected employee."""

        super().__init__(
            instructions=(
                "Assist employees with HR and IT questions "
                "using NavDesk AI."
            )
        )

        self.employee_id = employee_id
        self.room = room
        self.participant_identity = participant_identity

    async def on_user_turn_completed(
        self,
        turn_ctx: llm.ChatContext,
        new_message: llm.ChatMessage,
    ) -> None:
        """Process a completed voice question and speak the answer."""

        question = (new_message.text_content or "").strip()

        # Ignore empty transcripts.
        if not question:
            return

        try:
            result = await run_agent(
                question=question,
                employee_id=self.employee_id,
            )

            answer = result["answer"]

            ticket_draft = result.get("ticket_draft")

            if ticket_draft is not None:

                try:
                    await self.room.local_participant.send_text(
                        ticket_draft.model_dump_json(),
                        topic="navdesk.ticket_draft",
                        destination_identities=[
                            self.participant_identity
                        ],
                    )

                    answer = (
                        "I've prepared a support ticket "
                        "for your review. Please end the "
                        "voice session to review and "
                        "submit it."
                    )

                except Exception:
                    answer = (
                        "I couldn't transfer your ticket "
                        "draft. Please use the support "
                        "ticket form instead. "
                        "No ticket has been submitted."
                    )

        except ValueError:
            answer = (
                "Please ask a shorter, valid question "
                "about your HR or IT needs."
            )

        except Exception:
            answer = (
                "I'm unable to process your request right now. "
                "Please try again shortly."
            )

        # Speak only the final filtered answer.
        self.session.say(
            answer,
            allow_interruptions=True,
        )


# Domain-specific vocabulary for Deepgram Nova-3.
# Keep this list focused on common HR and IT terminology.

VOICE_KEYTERMS = [
    "leave balance",
    "annual leave",
    "sick leave",
    "work from home",
    "VPN access",
    "password reset",
    "IT support",
    "employee benefits",
    "reimbursement",
    "NavDesk",
]


def create_voice_session() -> AgentSession:
    """Create a LiveKit voice session for NavDesk AI."""

    if not DEEPGRAM_API_KEY:
        raise ValueError(
            "DEEPGRAM_API_KEY is required for voice functionality."
        )

    return AgentSession(
        stt=deepgram.STT(
            model=DEEPGRAM_STT_MODEL,
            language="en-US",
            api_key=DEEPGRAM_API_KEY,
            keyterm=VOICE_KEYTERMS,
        ),

        tts=deepgram.TTS(
            model=DEEPGRAM_TTS_MODEL,
            api_key=DEEPGRAM_API_KEY,
        ),

        vad=silero.VAD.load(),

        turn_handling=TurnHandlingOptions(
            turn_detection=inference.TurnDetector(),

            interruption={
                "mode": "adaptive",
                "enabled": True,
            },

            preemptive_generation={
                "enabled": False,
            },
        ),
    )