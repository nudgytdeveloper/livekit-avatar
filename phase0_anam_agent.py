"""Phase 0 -- one Anam avatar, wired directly. No abstraction layer.

This is deliberately the "wrong" architecture: `livekit.plugins.anam` is imported
right here in application code, which Phase 1 exists to eliminate. The point is
to validate the framework before adding indirection, and to produce the latency
baseline that the whole migration is judged against (plan, Thu 6 Aug).

Nothing here imports `nudgyt_avatar`.

Run:

    uv run python phase0_anam_agent.py dev   # works, but deprecated in 1.6
    lk agent dev                             # the supported path (LiveKit CLI)

`AgentServer.run()` is a coroutine, not a launcher -- calling it from `__main__`
silently does nothing. `cli.run_app(server)` is the entry point.

Required environment:

    LIVEKIT_URL=wss://<project>.livekit.cloud
    LIVEKIT_API_KEY=...
    LIVEKIT_API_SECRET=...
    ANAM_API_KEY=...
    ANAM_AVATAR_ID=...

Optional:

    ANAM_AVATAR_MODEL=cara-4        # default; needed for director notes
    STT_MODEL / LLM_MODEL / TTS_MODEL
    AVATAR_JOIN_TIMEOUT_S=20
    ENVIRONMENT=develop
"""

from __future__ import annotations

import logging
import os

from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, RoomOutputOptions, cli
from livekit.plugins import anam  # Phase 1 deletes this import.

from constants import (
    AVATAR_PARTICIPANT_NAME,
    DEFAULT_ANAM_AVATAR_MODEL,
    DEFAULT_JOIN_TIMEOUT_S,
    DEFAULT_LLM_MODEL,
    DEFAULT_STT_MODEL,
    DEFAULT_TTS_MODEL,
    AgentName,
    EnvVar,
    SessionEvent,
)
from utils import avatar_metrics_fields

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("phase0")

server = AgentServer()

INSTRUCTIONS = (
    "You are a role-play partner in a workplace training simulation. "
    "Stay in character, speak in short conversational turns, and let the "
    "learner lead. Never break character to explain that you are an AI."
)


@server.rtc_session(agent_name=AgentName.SIMULATION)
async def simulation_agent(ctx: agents.JobContext) -> None:
    session = AgentSession(
        stt=os.environ.get(EnvVar.STT_MODEL, DEFAULT_STT_MODEL),
        llm=os.environ.get(EnvVar.LLM_MODEL, DEFAULT_LLM_MODEL),
        tts=os.environ.get(EnvVar.TTS_MODEL, DEFAULT_TTS_MODEL),
    )

    avatar = anam.AvatarSession(
        persona_config=anam.PersonaConfig(
            name="Simulation Coach",
            avatarId=os.environ[EnvVar.ANAM_AVATAR_ID],
            avatarModel=os.environ.get(
                EnvVar.ANAM_AVATAR_MODEL, DEFAULT_ANAM_AVATAR_MODEL
            ),
        ),
        avatar_participant_name=AVATAR_PARTICIPANT_NAME,
    )

    # Attach before start(): the join metric fires as soon as the worker's
    # video track is published.
    _log_avatar_metrics(avatar, ctx)

    # Publishes the avatar worker into the room as its own participant.
    await avatar.start(session, room=ctx.room)
    await avatar.wait_for_join(timeout=_join_timeout())

    await session.start(
        Agent(instructions=INSTRUCTIONS),
        room=ctx.room,
        # Passthrough: agent audio is routed to the avatar worker, which
        # republishes it in sync with the video. Publishing it to the room as
        # well would double the voice.
        room_output_options=RoomOutputOptions(audio_enabled=False),
    )


def _join_timeout() -> float:
    raw = os.environ.get(EnvVar.AVATAR_JOIN_TIMEOUT_S)
    return float(raw) if raw else DEFAULT_JOIN_TIMEOUT_S


def _log_avatar_metrics(avatar: anam.AvatarSession, ctx: agents.JobContext) -> None:
    """Baseline capture (plan, Thu 6 Aug) -- do not cut this.

    Emits one record on avatar join (`join_latency_ms`) and one per assistant
    turn (`playback_latency_ms`). These are the numbers to put side by side with
    the current production Anam integration.

    Subscribed on the *avatar* session, not the agent session. Both emit
    `metrics_collected` with the same data, but `AgentSession.on` logs a
    deprecation warning in 1.6 and wraps the payload in a MetricsCollectedEvent.
    """

    @avatar.on(SessionEvent.METRICS_COLLECTED)
    def _on_metrics(event: object) -> None:
        fields = avatar_metrics_fields(event)
        if fields is None:
            return  # not an avatar metric
        logger.info(
            "avatar_metrics %s",
            fields,
            extra={
                "scenario": ctx.room.name,
                "env": os.environ.get(EnvVar.ENVIRONMENT, "develop"),
                **fields,
            },
        )


if __name__ == "__main__":
    cli.run_app(server)
