"""Phase 1 target: the whole application, provider-agnostic.

This file is the AC-1 proof. There is no `anam` or `tavus` anywhere in it.
Switching providers is `AVATAR_PROVIDER=tavus` in the environment.

    uv add "livekit-agents[anam,tavus]~=1.5"

    AVATAR_PROVIDER=anam  ANAM_AVATAR_ID=...   python agent_example.py
    AVATAR_PROVIDER=tavus TAVUS_REPLICA_ID=... python agent_example.py
    AVATAR_PROVIDER=mock                       python agent_example.py
"""

from __future__ import annotations

import logging
import os

from livekit import agents
from livekit.agents import AgentServer, AgentSession

from nudgyt_avatar import AvatarSessionConfig, attach_metrics, start_avatar

logging.basicConfig(level=logging.INFO)

server = AgentServer()


@server.rtc_session(agent_name="nudgyt-simulation")
async def simulation_agent(ctx: agents.JobContext) -> None:
    session = AgentSession(
        # stt / llm / tts unchanged -- the avatar layer does not touch these.
        # Whatever the ASR bake-off settles on plugs in here.
    )

    config = AvatarSessionConfig(
        avatar_id=os.environ["AVATAR_ID"],
        display_name="Simulation Coach",
        join_timeout_s=20.0,
        provider_options={
            # Only read when that provider is selected, so one config can serve
            # a whole fallback chain.
            "tavus": {"persona_id": os.environ.get("TAVUS_PERSONA_ID", "")},
            "anam": {"avatarModel": "cara-4"},
        },
        labels={
            "scenario": ctx.room.name,
            "env": os.environ.get("ENVIRONMENT", "develop"),
        },
    )

    started = await start_avatar(
        config,
        session,
        ctx.room,
        # tenant_id=..., session_override=... for per-tenant or A/B routing
    )
    attach_metrics(started, config)

    if started.degraded:
        logging.warning("no avatar available; running voice-only")

    await session.start(
        room=ctx.room,
        # Audio goes to the avatar worker, not straight to the room.
        room_output_options=agents.RoomOutputOptions(
            audio_enabled=started.degraded,
        ),
    )


if __name__ == "__main__":
    server.run()
