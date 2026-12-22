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
        <div class="voice-panel">

            <div
                id="voice-status"
                class="voice-status"
                role="status"
                aria-live="polite"
            >
                Connecting...
            </div>

            <div
                id="voice-timer"
                class="voice-timer"
            ></div>

            <button
                id="enable-audio"
                class="voice-button"
                type="button"
                hidden
            >
                Enable audio
            </button>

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

            <div
                id="voice-details"
                class="voice-details"
            >
                Preparing microphone...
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


    let ended = false;
    let muted = false;
    let timerId = null;

    const maxSeconds = data.max_seconds;


    // -------------------------------------------------------
    // Session cleanup
    // -------------------------------------------------------

    function finishSession(reason, notifyPython = true) {

        if (ended) {
            return;
        }

        ended = true;

        clearInterval(timerId);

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
            setTriggerValue("ended", reason);
        }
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

            muted = !muted;

            muteButton.textContent =
                muted ? "Unmute" : "Mute";

            status.textContent =
                muted ? "Muted" : "Connected";

            details.textContent =
                muted
                    ? "Your microphone is muted."
                    : "Microphone enabled.";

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
            status.textContent = "Reconnecting...";
        }
    });


    room.on(RoomEvent.Reconnected, () => {

        if (!ended) {

            status.textContent =
                muted ? "Muted" : "Connected";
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

            status.textContent = "Connected";

            status.className = "voice-status connected";

            details.textContent =
                "Microphone enabled. Speak naturally.";

            muteButton.disabled = false;

            startTimer();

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