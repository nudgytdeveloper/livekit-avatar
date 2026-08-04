"""Env var names, event names, and defaults for the avatar integration.

Phase 0 (direct vendor use) and the Phase 1 adapter layer read the same keys
from here, so migrating one to the other cannot drift on a typo'd env name.
"""

from __future__ import annotations

from enum import StrEnum


class EnvVar(StrEnum):
    """Every environment variable this project reads."""

    # LiveKit server + Inference gateway
    LIVEKIT_URL = "LIVEKIT_URL"
    LIVEKIT_API_KEY = "LIVEKIT_API_KEY"
    LIVEKIT_API_SECRET = "LIVEKIT_API_SECRET"

    # Anam
    ANAM_API_KEY = "ANAM_API_KEY"
    ANAM_AVATAR_ID = "ANAM_AVATAR_ID"
    ANAM_AVATAR_MODEL = "ANAM_AVATAR_MODEL"

    # Pipeline model overrides (see DEFAULT_* below)
    STT_MODEL = "STT_MODEL"
    LLM_MODEL = "LLM_MODEL"
    TTS_MODEL = "TTS_MODEL"

    # Operational
    ENVIRONMENT = "ENVIRONMENT"
    AVATAR_JOIN_TIMEOUT_S = "AVATAR_JOIN_TIMEOUT_S"


class SessionEvent(StrEnum):
    """LiveKit event names we subscribe to."""

    METRICS_COLLECTED = "metrics_collected"


class AgentName(StrEnum):
    """Values passed to `@server.rtc_session(agent_name=...)`."""

    SIMULATION = "nudgyt-simulation"


# --- pipeline defaults ------------------------------------------------------
#
# Routed through LiveKit Inference (the "provider/model" string form), so Phase 0
# needs no per-vendor plugin installs or per-vendor API keys -- only the LiveKit
# credentials. These are PLACEHOLDERS: replace with the production STT/LLM/TTS
# choices once the ASR bake-off settles. Overridable via EnvVar.{STT,LLM,TTS}_MODEL.

DEFAULT_STT_MODEL = "deepgram/nova-3"
DEFAULT_LLM_MODEL = "openai/gpt-5.4-mini"
DEFAULT_TTS_MODEL = "cartesia/sonic-3"


# --- avatar defaults --------------------------------------------------------

#: Anam's expressive model. Required for director notes / style control.
DEFAULT_ANAM_AVATAR_MODEL = "cara-4"

#: How long to wait for the avatar worker to join and publish its video track.
DEFAULT_JOIN_TIMEOUT_S = 20.0

#: Room participant name for the avatar worker. Set explicitly from the start so
#: identity is already unique if multi-avatar rooms ever land (addendum §3 Q5).
AVATAR_PARTICIPANT_NAME = "anam-avatar"
