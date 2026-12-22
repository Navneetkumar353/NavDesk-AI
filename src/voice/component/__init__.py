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

/* =========================================================
   NavDesk AI voice conversation panel
   ========================================================= */

.voice-panel {
    box-sizing: border-box;
    width: 100%;
    min-height: 520px;

    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;

    gap: 18px;

    padding: 36px 24px;

    background:
        radial-gradient(
            ellipse at 50% 45%,
            rgba(37, 99, 235, 0.20),
            transparent 62%
        ),
        linear-gradient(
            145deg,
            #0B1730,
            #10294B
        );

    border: 1px solid #27466A;
    border-radius: 28px;

    color: #FFFFFF;
    font-family: inherit;

    overflow: hidden;
}


/* Connection indicator */

.voice-connection {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 9px;

    color: #C5D4EA;

    font-size: 16px;
    font-weight: 500;
}

.connection-dot {
    width: 9px;
    height: 9px;

    border-radius: 50%;

    background: #94A3B8;
}

.voice-panel[data-state="listening"] .connection-dot,
.voice-panel[data-state="user-speaking"] .connection-dot,
.voice-panel[data-state="thinking"] .connection-dot,
.voice-panel[data-state="speaking"] .connection-dot {
    background: #2DD4BF;
    box-shadow: 0 0 12px #2DD4BF;
}


/* Countdown */

.voice-timer {
    color: #FFFFFF;

    font-size: 30px;
    font-weight: 650;

    letter-spacing: 2px;
    font-variant-numeric: tabular-nums;
}


/* =========================================================
   Animated voice orb
   ========================================================= */

.orb-stage {
    display: grid;
    place-items: center;

    position: relative;

    width: min(270px, 75vw);
    aspect-ratio: 1;

    margin: 8px 0;
}

.orb-ring {
    position: absolute;
    inset: 6%;

    border: 1px solid rgba(94, 234, 212, 0.32);
    border-radius: 50%;

    animation: ring-pulse 3.6s ease-out infinite;
}

.orb-ring.second {
    animation-delay: 1.8s;
}

.voice-orb {
    width: 72%;
    aspect-ratio: 1;

    display: grid;
    place-items: center;

    position: relative;

    border-radius: 50%;

    background:
        radial-gradient(
            circle at 32% 25%,
            #A5F3FC 0%,
            #2DD4BF 18%,
            #0891B2 43%,
            #2563EB 73%,
            #1E3A8A 100%
        );

    box-shadow:
        0 0 35px rgba(45, 212, 191, 0.32),
        0 0 90px rgba(37, 99, 235, 0.40),
        inset -18px -20px 38px rgba(15, 23, 42, 0.30);

    animation: orb-breathe 3.5s ease-in-out infinite;

    transition:
        filter 0.3s ease,
        box-shadow 0.3s ease;
}

.voice-orb::before {
    content: "";

    position: absolute;
    inset: 4%;

    border-radius: 50%;

    background:
        radial-gradient(
            ellipse at 35% 15%,
            rgba(255, 255, 255, 0.30),
            transparent 48%
        );

    pointer-events: none;
}


/* Audio waveform */

.voice-wave {
    display: flex;
    align-items: center;
    justify-content: center;

    gap: 6px;

    height: 70px;

    z-index: 1;
}

.voice-wave span {
    width: 5px;
    height: 9px;

    border-radius: 20px;

    background: rgba(255, 255, 255, 0.94);

    box-shadow: 0 0 8px rgba(255, 255, 255, 0.35);

    transition: height 0.12s ease-out;
}


/* User speaking */

.voice-panel[data-state="user-speaking"] .voice-orb {
    box-shadow:
        0 0 45px rgba(45, 212, 191, 0.60),
        0 0 90px rgba(6, 182, 212, 0.40);
}


/* Assistant speaking */

.voice-panel[data-state="speaking"] .voice-orb {
    background:
        radial-gradient(
            circle at 35% 25%,
            #BAE6FD,
            #38BDF8 25%,
            #2563EB 60%,
            #4338CA 100%
        );

    box-shadow:
        0 0 45px rgba(96, 165, 250, 0.60),
        0 0 100px rgba(99, 102, 241, 0.50);

    animation-duration: 1.8s;
}


/* Processing */

.voice-panel[data-state="thinking"] .voice-orb {
    background:
        radial-gradient(
            circle at 35% 25%,
            #C4B5FD,
            #818CF8 35%,
            #4F46E5 72%,
            #312E81
        );
}

.voice-panel[data-state="thinking"] .orb-ring {
    border-color: #818CF8;
    animation-duration: 1.5s;
}


/* Muted */

.voice-panel[data-state="muted"] .voice-orb {
    filter: grayscale(1);
    animation: none;

    box-shadow: 0 0 30px rgba(148, 163, 184, 0.30);
}

.voice-panel[data-state="muted"] .orb-ring {
    animation: none;
    border-color: rgba(148, 163, 184, 0.25);
}


/* Text */

.voice-status {
    font-size: 27px;
    font-weight: 650;
    color: #FFFFFF;
    text-align: center;
}

.voice-details {
    color: #C5D4EA;
    font-size: 17px;
    line-height: 1.5;
    text-align: center;
}


/* Controls */

.voice-actions {
    display: flex;
    justify-content: center;
    gap: 14px;

    flex-wrap: wrap;

    margin-top: 12px;
}

.voice-button {
    min-width: 145px;
    min-height: 52px;

    padding: 12px 22px;

    border: 1px solid #54749C;
    border-radius: 16px;

    background: #223D61;
    color: #FFFFFF;

    font-size: 17px;
    font-weight: 600;

    cursor: pointer;

    transition:
        background-color 0.2s ease,
        transform 0.2s ease;
}

.voice-button:hover {
    background-color: #31527A;
    transform: translateY(-2px);
}

.voice-button:focus-visible {
    outline: 3px solid #67E8F9;
    outline-offset: 4px;
}

.voice-button.end-button {
    background: #DC2626;
    border-color: #EF4444;
}

.voice-button.end-button:hover {
    background: #B91C1C;
}

.voice-button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
}

.voice-panel [hidden] {
    display: none;
}


/* Animations */

@keyframes orb-breathe {

    0%, 100% {
        transform: scale(0.97);
    }

    50% {
        transform: scale(1.04);
    }
}

@keyframes ring-pulse {

    0% {
        transform: scale(0.85);
        opacity: 0.75;
    }

    100% {
        transform: scale(1.15);
        opacity: 0;
    }
}


/* Smaller screens */

@media (max-width: 600px) {

    .voice-panel {
        padding: 24px 12px;
        min-height: 440px;
        gap: 14px;
        border-radius: 20px;
    }

    .orb-stage {
        width: min(220px, 65vw);
    }

    .voice-status {
        font-size: 23px;
    }

    .voice-button {
        min-width: 115px;
        font-size: 15px;
        padding: 10px 15px;
    }

    .voice-wave {
        gap: 4px;
    }

    .voice-wave span {
        width: 4px;
    }
}


/* Accessibility */

@media (prefers-reduced-motion: reduce) {

    .voice-orb,
    .orb-ring,
    .voice-button {
        animation: none !important;
        transition: none !important;
    }

    .voice-wave span {
        transition: none;
    }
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