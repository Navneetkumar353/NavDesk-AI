"""Browser voice component for NavDesk AI."""

from pathlib import Path

import streamlit as st


COMPONENT_DIR = Path(__file__).resolve().parent


LIVEKIT_SDK = (
    COMPONENT_DIR
    / "vendor"
    / "livekit-client.umd.js"
)


VOICE_SCRIPT = COMPONENT_DIR / "voice.js"


VOICE_CSS = """
.voice-panel {
    display: flex;
    flex-direction: column;
    gap: 12px;
    width: 100%;
    font-family: inherit;
}

.voice-status {
    font-size: 17px;
    font-weight: 600;
    color: #E2E8F0;
}

.voice-button {
    width: 100%;
    min-height: 48px;
    padding: 12px;
    border: 1px solid #60A5FA;
    border-radius: 12px;
    background-color: #2563EB;
    color: #FFFFFF;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
}

.voice-button:hover {
    background-color: #1D4ED8;
}

.voice-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

.voice-details {
    color: #C5D4EA;
    font-size: 15px;
    line-height: 1.5;
}

.voice-button.end-button {
    background-color: #B91C1C;
    border-color: #EF4444;
}

.voice-button.end-button:hover {
    background-color: #991B1B;
}

.voice-button.mute-button {
    background-color: #1D3355;
    border-color: #60A5FA;
}

.voice-timer {
    font-size: 26px;
    font-weight: 700;
    color: #FFFFFF;
    text-align: center;
    font-variant-numeric: tabular-nums;
}

.voice-status.connected {
    color: #5EEAD4;
}

.voice-status.error {
    color: #FCA5A5;
}

.voice-panel [hidden] {
    display: none;
}
"""


def load_voice_script() -> str:
    """Load the local LiveKit SDK and browser component."""

    sdk = LIVEKIT_SDK.read_text(encoding="utf-8")

    component = VOICE_SCRIPT.read_text(encoding="utf-8")

    return f"{sdk}\n;\n{component}"


def voice_component(
    *,
    key: str,
    connection: dict[str, str],
    max_seconds: int,
    on_ended,
):
    """Render the active LiveKit browser voice session."""

    component = st.components.v2.component(
        "navdesk_voice",
        html='<div id="navdesk-voice-root"></div>',
        css=VOICE_CSS,
        js=load_voice_script(),
    )

    return component(
        key=key,
        data={
            "url": connection["url"],
            "token": connection["token"],
            "room_name": connection["room_name"],
            "max_seconds": max_seconds,
        },
        on_ended_change=on_ended,
    )