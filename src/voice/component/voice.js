export default function (component) {

    const {
        parentElement,
        data,
        setTriggerValue
    } = component;

    const root = parentElement.querySelector(
        "#navdesk-voice-root"
    );

    if (!root) {
        return;
    }

    // Preserve an existing connection during ordinary rerenders.
    if (root.navdeskSession?.roomName === data.room_name) {
        return root.navdeskSession.cleanup;
    }

    // Clean up any previous session.
    root.navdeskSession?.cleanup();


    // -------------------------------------------------------
    // Voice interface
    // -------------------------------------------------------

    root.innerHTML = `
        <div
            class="voice-panel"
            data-state="connecting"
        >

            <div class="voice-connection">

                <span class="connection-dot"></span>

                <span id="connection-label">
                    Connecting
                </span>

            </div>


            <div
                id="voice-timer"
                class="voice-timer"
            >
                --:--
            </div>


            <div class="orb-stage" aria-hidden="true">

                <div class="orb-ring"></div>

                <div class="orb-ring second"></div>

                <div class="voice-orb">

                    <div class="voice-wave">

                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>
                        <span></span>

                    </div>

                </div>

            </div>


            <div
                id="voice-status"
                class="voice-status"
                role="status"
                aria-live="polite"
            >
                Connecting...
            </div>


            <div
                id="voice-details"
                class="voice-details"
            >
                Preparing your voice assistant.
            </div>


            <button
                id="enable-audio"
                class="voice-button"
                type="button"
                hidden
            >
                Enable audio
            </button>


            <div class="voice-actions">

                <button
                    id="mute-voice"
                    class="voice-button mute-button"
                    type="button"
                    disabled
                >
                    Mute
                </button>

                <button
                    id="end-voice"
                    class="voice-button end-button"
                    type="button"
                >
                    End session
                </button>

            </div>


            <div id="remote-audio"></div>

        </div>
    `;


    const status = root.querySelector("#voice-status");

    const details = root.querySelector("#voice-details");

    const timer = root.querySelector("#voice-timer");

    const muteButton = root.querySelector("#mute-voice");

    const endButton = root.querySelector("#end-voice");

    const audioButton = root.querySelector("#enable-audio");

    const audioContainer = root.querySelector("#remote-audio");

    const panel = root.querySelector(".voice-panel");

    const connectionLabel = root.querySelector(
        "#connection-label"
    );

    const waveBars = root.querySelectorAll(
        ".voice-wave span"
    );

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );


    // -------------------------------------------------------
    // LiveKit room
    // -------------------------------------------------------

    const {
        Room,
        RoomEvent,
        Track,
        ParticipantKind
    } = LivekitClient;


    const room = new Room();


    // -------------------------------------------------------
    // Voice conversation transcript
    // -------------------------------------------------------

    const transcript = new Map();

    let ticketDraft = null;


    let ended = false;
    let muted = false;
    let timerId = null;

    const maxSeconds = data.max_seconds;

    let animationTimer = null;

    let currentVisualState = "connecting";

    let microphoneReady = false;


    // -------------------------------------------------------
    // Voice assistant visual state
    // -------------------------------------------------------

    function setVisualState(state) {

        if (ended || currentVisualState === state) {
            return;
        }

        currentVisualState = state;

        panel.dataset.state = state;


        const labels = {

            "connecting": "Connecting...",

            "listening": "Listening...",

            "user-speaking": "I'm listening",

            "thinking": "Thinking...",

            "speaking": "NavDesk AI is speaking",

            "muted": "Microphone muted",

            "reconnecting": "Reconnecting..."
        };


        status.textContent = labels[state] || "Connected";


        if (state === "reconnecting") {

            connectionLabel.textContent = "Reconnecting";

        } else if (state === "connecting") {

            connectionLabel.textContent = "Connecting";

        } else {

            connectionLabel.textContent = "Connected";
        }
    }


    // -------------------------------------------------------
    // Audio activity and waveform
    // -------------------------------------------------------

    function updateVoiceAnimation() {

        if (ended || !microphoneReady) {
            return;
        }

        if (room.state !== "connected") {
            return;
        }


        const assistant = Array.from(
            room.remoteParticipants.values()
        ).find(
            participant =>
                participant.kind === ParticipantKind.AGENT
        );


        const userLevel = muted
            ? 0
            : room.localParticipant.audioLevel || 0;

        const assistantLevel =
            assistant?.audioLevel || 0;


        const userSpeaking =
            !muted && room.localParticipant.isSpeaking;

        const assistantSpeaking =
            assistant?.isSpeaking || false;


        const agentState =
            assistant?.attributes?.["lk.agent.state"];


        let level = 0;


        if (!assistant) {

            setVisualState("connecting");

        } else if (userSpeaking) {

            setVisualState("user-speaking");

            level = userLevel;

        } else if (assistantSpeaking) {

            setVisualState("speaking");

            level = assistantLevel;

        } else if (muted) {

            setVisualState("muted");

        } else if (agentState === "thinking") {

            setVisualState("thinking");

        } else {

            setVisualState("listening");
        }


        const barWeights = [
            0.30,
            0.50,
            0.75,
            0.90,
            1.00,
            0.90,
            0.75,
            0.50,
            0.30,
        ];


        const intensity = Math.min(
            1,
            level * 4
        );


        waveBars.forEach((bar, index) => {

            const phase = Date.now() / 130 + index;

            let height = 9;


            if (
                currentVisualState === "speaking" ||
                currentVisualState === "user-speaking"
            ) {

                const variation =
                    0.65 + 0.35 * Math.abs(Math.sin(phase));

                height =
                    10 +
                    52 *
                    intensity *
                    barWeights[index] *
                    variation;

            } else if (
                currentVisualState === "thinking"
            ) {

                height = 12 + 10 * Math.abs(
                    Math.sin(phase)
                );

            } else if (
                currentVisualState === "listening"
            ) {

                height = 9 + 3 * Math.abs(
                    Math.sin(phase / 3)
                );
            }


            bar.style.height = reducedMotion.matches
                ? "10px"
                : `${height}px`;
        });
    }


    // -------------------------------------------------------
    // Session cleanup
    // -------------------------------------------------------

    function finishSession(reason, notifyPython = true) {

        if (ended) {
            return;
        }

        ended = true;

        clearInterval(timerId);

        clearInterval(animationTimer);

        microphoneReady = false;

        muteButton.disabled = true;
        endButton.disabled = true;

        status.textContent = "Disconnected";
        status.className = "voice-status";

        details.textContent = reason;

        window.removeEventListener(
            "pagehide",
            handlePageHide
        );

        room.removeAllListeners();

        for (const publication of
            room.localParticipant.trackPublications.values()) {

            publication.track?.stop();
        }

        audioContainer.querySelectorAll("audio").forEach(
            audio => {
                audio.pause();
                audio.srcObject = null;
                audio.remove();
            }
        );

        room.disconnect().catch(() => {
            console.warn("Voice disconnection failed.");
        });

        if (notifyPython) {

            const messages = Array.from(
                transcript.values()
            ).filter(message => message !== null);


            setTriggerValue("ended", {
                room_name: data.room_name,
                reason: reason,
                messages: messages,
                ticket_draft: ticketDraft,
            });
        }


        transcript.clear();
        ticketDraft = null;
    }


    function handlePageHide() {
        finishSession("Page closed.", false);
    }


    function cleanup() {

        finishSession("Voice component closed.", false);

        if (root.navdeskSession?.roomName === data.room_name) {
            delete root.navdeskSession;
        }
    }


    root.navdeskSession = {
        roomName: data.room_name,
        cleanup: cleanup,
    };


    // -------------------------------------------------------
    // Session countdown
    // -------------------------------------------------------

    function startTimer() {

        const deadline = Date.now() + maxSeconds * 1000;

        function updateTimer() {

            const remaining = Math.max(
                0,
                Math.ceil((deadline - Date.now()) / 1000)
            );

            const minutes = Math.floor(remaining / 60);

            const seconds = remaining % 60;

            timer.textContent =
                String(minutes).padStart(2, "0") +
                ":" +
                String(seconds).padStart(2, "0");

            if (remaining <= 15) {
                timer.style.color = "#FBBF24";
            }

            if (remaining === 0) {
                finishSession("Session time limit reached.");
            }
        }

        updateTimer();

        timerId = window.setInterval(
            updateTimer,
            1000
        );
    }


    // -------------------------------------------------------
    // Receive assistant audio
    // -------------------------------------------------------

    room.on(
        RoomEvent.TrackSubscribed,
        (track, publication, participant) => {

            if (ended || track.kind !== Track.Kind.Audio) {
                return;
            }

            if (participant.kind !== ParticipantKind.AGENT) {
                return;
            }

            const audio = track.attach();

            audio.autoplay = true;

            audioContainer.appendChild(audio);

            audio.play().catch(() => {

                audioButton.hidden = false;

                details.textContent =
                    "Click Enable audio to hear the assistant.";
            });
        }
    );


    room.on(
        RoomEvent.TrackUnsubscribed,
        track => {

            track.detach().forEach(
                element => element.remove()
            );
        }
    );


    // -------------------------------------------------------
    // Receive support ticket drafts from the voice agent
    // -------------------------------------------------------


    room.registerTextStreamHandler(
        "navdesk.ticket_draft",
        async (reader, participantInfo) => {

            try {

                const participant =
                    room.remoteParticipants.get(
                        participantInfo.identity
                    );


                if (
                    ended ||
                    participant?.kind !== ParticipantKind.AGENT
                ) {
                    return;
                }


                const text = (await reader.readAll()).trim();


                if (ended || !text) {
                    return;
                }


                const draft = JSON.parse(text);


                if (
                    !draft ||
                    typeof draft !== "object" ||
                    Array.isArray(draft)
                ) {
                    return;
                }


                ticketDraft = draft;


                console.info(
                    "[NavDesk] Support ticket draft received."
                );

            } catch {

                console.warn(
                    "[NavDesk] Unable to receive ticket draft."
                );
            }
        }
    );



    // -------------------------------------------------------
    // Receive voice transcriptions
    // -------------------------------------------------------

    room.registerTextStreamHandler(
        "lk.transcription",
        async (reader, participantInfo) => {

            try {

                const attributes =
                    reader.info.attributes || {};

                const segmentId =
                    attributes["lk.segment_id"] ||
                    reader.info.id;

                const identity = participantInfo.identity;

                let role;


                if (
                    identity === room.localParticipant.identity
                ) {

                    role = "user";

                } else {

                    const participant =
                        room.remoteParticipants.get(identity);

                    if (
                        participant?.kind === ParticipantKind.AGENT
                    ) {

                        role = "assistant";
                    }
                }


                // Consume the stream without storing interim text.
                if (ended || !role || !segmentId) {

                    await reader.readAll();

                    return;
                }


                const messageId = `${identity}:${segmentId}`;


                // Reserve the message position before reading.
                if (!transcript.has(messageId)) {

                    transcript.set(messageId, null);
                }


                const text = (await reader.readAll()).trim();


                // Read updated attributes after stream completion.
                const finalAttributes =
                    reader.info.attributes || {};


                const isInterim =
                    finalAttributes["lk.transcription_final"]
                    === "false";


                if (ended || !text || isInterim) {
                    return;
                }


                transcript.set(messageId, {
                    role: role,
                    content: text,
                });


            } catch {

                console.warn(
                    "[NavDesk] Unable to receive transcription."
                );
            }
        }
    );


    // -------------------------------------------------------
    // Browser audio permission
    // -------------------------------------------------------

    room.on(
        RoomEvent.AudioPlaybackStatusChanged,
        () => {

            audioButton.hidden = room.canPlaybackAudio;
        }
    );


    audioButton.addEventListener("click", async () => {

        try {

            await room.startAudio();

            const audioElements =
                audioContainer.querySelectorAll("audio");

            await Promise.all(
                Array.from(audioElements, audio => audio.play())
            );

            audioButton.hidden = true;

            details.textContent = "Audio enabled.";

        } catch {

            details.textContent =
                "Check your browser audio permissions.";
        }
    });


    // -------------------------------------------------------
    // Mute and unmute microphone
    // -------------------------------------------------------

    muteButton.addEventListener("click", async () => {

        if (ended) {
            return;
        }

        muteButton.disabled = true;

        try {

            await room.localParticipant.setMicrophoneEnabled(
                muted
            );

            if (ended) {

                await room.localParticipant.setMicrophoneEnabled(
                    false
                );

                return;
            }

            muted = !muted;

            muteButton.textContent =
                muted ? "Unmute" : "Mute";

            setVisualState(
                muted ? "muted" : "listening"
            );

            details.textContent =
                muted
                    ? "Your microphone is muted."
                    : "Speak naturally. You can interrupt at any time.";

        } catch {

            details.textContent =
                "Unable to change microphone status.";

        } finally {

            muteButton.disabled = ended;
        }
    });


    // -------------------------------------------------------
    // End conversation
    // -------------------------------------------------------

    endButton.addEventListener("click", () => {

        finishSession("Conversation ended.");
    });


    // -------------------------------------------------------
    // Handle unexpected disconnections
    // -------------------------------------------------------

    room.on(RoomEvent.Disconnected, () => {

        finishSession("Voice connection closed.");
    });


    room.on(RoomEvent.Reconnecting, () => {

        if (!ended) {

            setVisualState("reconnecting");

            details.textContent =
                "Restoring your voice connection.";
        }
    });


    room.on(RoomEvent.Reconnected, () => {

        if (!ended) {

            setVisualState(
                muted ? "muted" : "listening"
            );

            details.textContent =
                muted
                    ? "Your microphone is muted."
                    : "Voice connection restored.";
        }
    });


    room.on(
        RoomEvent.ParticipantDisconnected,
        participant => {

            if (participant.kind === ParticipantKind.AGENT) {
                finishSession("Assistant disconnected.");
            }
        }
    );


    // -------------------------------------------------------
    // Connect to LiveKit Cloud
    // -------------------------------------------------------

    async function connect() {

        try {

            if (!window.isSecureContext) {
                throw new Error("Insecure browser context.");
            }

            await room.connect(
                data.url,
                data.token
            );

            if (ended) {
                await room.disconnect();
                return;
            }

            await room.localParticipant.setMicrophoneEnabled(
                true
            );

            if (ended) {

                await room.localParticipant
                    .setMicrophoneEnabled(false);

                await room.disconnect();

                return;
            }

            microphoneReady = true;

            status.className = "voice-status";

            details.textContent =
                "Speak naturally. You can interrupt at any time.";

            muteButton.disabled = false;

            startTimer();

            animationTimer = window.setInterval(
                updateVoiceAnimation,
                120
            );

            updateVoiceAnimation();

            if (!room.canPlaybackAudio) {
                audioButton.hidden = false;
            }

        } catch (error) {

            if (ended) {
                return;
            }

            console.error(
                "NavDesk voice connection failed:",
                error.name
            );

            status.className = "voice-status error";

            if (error.name === "NotAllowedError") {

                finishSession(
                    "Microphone permission denied."
                );

            } else {

                finishSession(
                    "Unable to connect to the voice assistant."
                );
            }
        }
    }


    window.addEventListener(
        "pagehide",
        handlePageHide
    );


    connect();


    // Release resources when Streamlit removes this component.
    return cleanup;
}